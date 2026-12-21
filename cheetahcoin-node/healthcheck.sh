#!/bin/sh
# Healthy, wenn der RPC-Server antwortet. Warmup (Fehler -28) zaehlt als gesund:
# der Container arbeitet dann, der Node laedt nur noch den Blockindex.
# Anmeldung ueber das Cookie im Datenordner (die Node erzeugt es beim Start). Cheetahcoin Core 2.5.0 (Bitcoin-Core-0.13-Familie) kennt
# kein `-stdinrpcpass`; so muss kein Passwort auf die Kommandozeile.
set -u
DATA_DIR="${DATA_DIR:-/data}"
case "${CHTA_NETWORK:-main}" in test) net="-testnet" ;; regtest) net="-regtest" ;; *) net="" ;; esac
out="$("${CHTA_CLI:-cheetahcoin-cli}" "-datadir=$DATA_DIR" -rpcconnect=127.0.0.1 -rpcport=8536 $net getblockchaininfo 2>&1)"
rc=$?
[ "$rc" -eq 0 ] && exit 0
case "$out" in *"error code: -28"*) exit 0 ;; esac
exit 1
