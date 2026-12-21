#!/bin/sh
# Startet cheetahcoind. Erzeugt beim ersten Start zufaellige RPC-Zugangsdaten.
#  - Klartext-Passwort nur in $SECRETS_DIR/node-rpc.env (Modus 0600)
#  - cheetahcoin.conf enthaelt nur den gesalzenen Hash (rpcauth), nie das Passwort
# CHTA_DRYRUN=1: schreibt Dateien, gibt die Startargumente aus und beendet sich (fuer Tests).
set -eu
umask 077

die() { echo "entrypoint: $*" >&2; exit 1; }

NETWORK="${CHTA_NETWORK:-main}"
DATA_DIR="${DATA_DIR:-/data}"
SECRETS_DIR="${SECRETS_DIR:-/secrets}"
CHTA_BIN="${CHTA_BIN:-cheetahcoind}"
CHTA_CLI="${CHTA_CLI:-cheetahcoin-cli}"
RPC_PORT=8536
RPC_USER=chtapool
# Komma-getrennte Netze, die den RPC erreichen duerfen (private Docker-Netze). Der RPC-Port wird nie veroeffentlicht.
RPC_ALLOW_IP="${RPC_ALLOW_IP:-172.16.0.0/12,192.168.0.0/16,10.0.0.0/8}"
DBCACHE_MB="${DBCACHE_MB:-300}"
MAX_CONNECTIONS="${MAX_CONNECTIONS:-40}"
PRUNE_MB="${PRUNE_MB:-0}"
# Feste Start-Peers. Der Quellcode v2.5.0 hat keine aktiven DNS-Seeds (nur eingebaute Adressen); die Doku des Projekts
# (doc/Linux_install/cheetahcoin.conf) nennt diese Adressen als "live nodes" zum Synchronisieren. Stand dort unbekannt, einzelne koennen
# veraltet sein. Ueberschreiben: ADDNODES="ip,ip" (nur IPv4, ohne Port), leer = keine.
ADDNODES="${ADDNODES-209.145.50.223,79.76.122.25,172.245.84.77,174.82.80.173,192.3.182.75,54.39.49.96,66.24.77.71,68.202.160.101,80.208.100.228,97.83.238.194}"

# Vom Dashboard (Einstellungen) geaenderte Werte: <secrets>/node-tuning.env ueberschreibt die Werte aus dem Compose. Es werden nur
# die drei bekannten Schluessel gelesen, und nur reine Zahlen (sonst gilt der Wert aus dem Compose).
TUNING="${SECRETS_DIR:-/secrets}/node-tuning.env"
if [ -f "$TUNING" ]; then
  while IFS='=' read -r k v; do
    case "$k" in
      DBCACHE_MB|MAX_CONNECTIONS|PRUNE_MB)
        case "$v" in ''|*[!0-9]*) echo "node-tuning.env: ignoriere $k (keine Zahl)" ;; *) eval "$k=\$v" ;; esac ;;
    esac
  done < "$TUNING"
fi

case "$NETWORK" in
  main) NETFLAG="" ;;
  test) NETFLAG="-testnet" ;;
  regtest) NETFLAG="-regtest" ;;
  *) die "CHTA_NETWORK must be main, test or regtest (got: $NETWORK)" ;;
esac
for v in DBCACHE_MB MAX_CONNECTIONS PRUNE_MB; do
  eval "val=\$$v"
  case "$val" in ''|*[!0-9]*) die "$v must be a non-negative integer" ;; esac
done
case "$RPC_ALLOW_IP" in ''|*[!0-9a-fA-F.:/,]*) die "RPC_ALLOW_IP contains invalid characters" ;; esac
case "$ADDNODES" in *[!0-9.,]*) die "ADDNODES may contain only IPv4 addresses separated by commas" ;; esac

mkdir -p "$DATA_DIR" "$SECRETS_DIR"
CREDS="$SECRETS_DIR/node-rpc.env"
CONF="$DATA_DIR/cheetahcoin.conf"

RPC_PASSWORD=""
if [ -f "$CREDS" ]; then
  RPC_PASSWORD="$(sed -n 's/^RPC_PASSWORD=//p' "$CREDS" | head -n 1)"
fi
if [ -z "$RPC_PASSWORD" ]; then
  RPC_PASSWORD="$(openssl rand -hex 32)"
  [ -n "$RPC_PASSWORD" ] || die "could not generate RPC password"
fi
tmp="$CREDS.tmp.$$"
printf 'RPC_USER=%s\nRPC_PASSWORD=%s\nRPC_PORT=%s\n' "$RPC_USER" "$RPC_PASSWORD" "$RPC_PORT" > "$tmp"
chmod 600 "$tmp"
mv "$tmp" "$CREDS"

# rpcauth-Format laut Core (httprpc.cpp): user:salt$HMAC_SHA256(key=salt, msg=password)
SALT="$(openssl rand -hex 16)"
HASH="$(printf '%s' "$RPC_PASSWORD" | openssl dgst -sha256 -hmac "$SALT" -r | cut -d' ' -f1)"
[ -n "$HASH" ] || die "could not compute rpcauth hash"

tmpc="$CONF.tmp.$$"
{
  echo "server=1"
  echo "disablewallet=1"
  echo "listen=1"
  echo "printtoconsole=1"
  echo "rpcauth=$RPC_USER:$SALT\$$HASH"
  OLD_IFS="$IFS"; IFS=","
  for ip in $ADDNODES; do
    [ -n "$ip" ] && echo "addnode=$ip:8537"
  done
  IFS="$OLD_IFS"
} > "$tmpc"
chmod 600 "$tmpc"
mv "$tmpc" "$CONF"

# -rpcthreads/-rpcworkqueue: mehr Luft fuer kurze Lastspitzen (Standard 4 Threads / Warteschlange 16). Long-Poll ist im Pool
# standardmaessig aus (siehe stratum/chtapool/template_manager.py), weil er je einen RPC-Thread bis zum naechsten Block belegt.
set -- "-conf=$CONF" "-datadir=$DATA_DIR" \
  "-rpcbind=0.0.0.0" "-rpcport=$RPC_PORT" \
  "-dbcache=$DBCACHE_MB" "-maxconnections=$MAX_CONNECTIONS" \
  "-rpcthreads=8" "-rpcworkqueue=64"
OLD_IFS="$IFS"; IFS=","
for net in $RPC_ALLOW_IP; do
  [ -n "$net" ] && set -- "$@" "-rpcallowip=$net"
done
IFS="$OLD_IFS"
[ -n "$NETFLAG" ] && set -- "$@" "$NETFLAG"
[ "$PRUNE_MB" != "0" ] && set -- "$@" "-prune=$PRUNE_MB"

if [ "${CHTA_DRYRUN:-0}" = "1" ]; then
  echo "DRYRUN: $CHTA_BIN $*"
  exit 0
fi

# Anschubhilfe fuer die Peer-Suche (bei anderen Pools am echten Raspberry Pi gemessen: die Node blieb nach dem Start bei 0 Verbindungen).
# Dieser Hintergrundprozess versucht per `addnode ... onetry` die Adressen aus ADDNODES, solange keine Verbindung besteht, und beendet
# sich, sobald Verbindungen da sind. Schreibt nichts in die Konfiguration. Bei Cheetahcoin NOCH NICHT gemessen.
if [ "${PEER_KICK:-1}" = "1" ] && [ -n "$ADDNODES" ]; then
  (
    cli() { "$CHTA_CLI" "-datadir=$DATA_DIR" "-conf=$CONF" "-rpcport=$RPC_PORT" $NETFLAG "$@" 2>/dev/null; }
    sleep 90
    tries=0
    while [ "$tries" -lt 60 ]; do
      n="$(cli getconnectioncount || echo err)"
      case "$n" in
        ''|*[!0-9]*) ;;                                   # RPC noch nicht bereit
        0)
          echo "peer-kick: keine Verbindungen, versuche die Adressen aus ADDNODES"
          OLD_IFS="$IFS"; IFS=","
          for ip in $ADDNODES; do
            [ -n "$ip" ] && cli addnode "$ip:8537" onetry >/dev/null
          done
          IFS="$OLD_IFS" ;;
        *) echo "peer-kick: $n Verbindungen, fertig"; exit 0 ;;
      esac
      tries=$((tries + 1))
      sleep 60
    done
  ) &
fi
exec "$CHTA_BIN" "$@"
