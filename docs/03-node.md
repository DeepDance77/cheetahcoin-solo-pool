# Node-Container (Cheetahcoin Core)

Stand: Der Container **baut und startet im CI auf amd64 und arm64** (GitHub-Runner, siehe [`LIVE-CHECKS.md`](LIVE-CHECKS.md), Abschnitt „Gemessen im CI“). Auf dem Raspberry Pi 5 selbst und mit Docker Compose / Umbrel wurde er **noch nicht** betrieben. Die Angaben zum Verhalten stammen aus dem Quellcode von Cheetahcoin v2.5.0 (ShorelineCrypto/Cheetahcoin, MIT), soweit sie nicht in LIVE-CHECKS als gemessen stehen.

| Datei | Zweck |
|---|---|
| `cheetahcoin-node/Dockerfile` | Baut `cheetahcoind` und `cheetahcoin-cli` aus dem Quellcode (Debian 10 „buster“, OpenSSL 1.1, Boost 1.67, plus die kleine `const`-Korrektur unten), ohne Wallet, GUI, Tests, UPnP, ZMQ. Holt genau den Commit aus `versions.env` und bricht ab, wenn er nicht stimmt |
| `cheetahcoin-node/const-comparators.patch` | Einziger Eingriff in den Quellcode: sieben Funktionen (Vergleichsfunktionen und ihre Hilfsfunktion) (`miner.h`, `txmempool.h`) bekommen ein `const`, sonst bricht `miner.cpp` mit der Boost-Bibliothek ab (gemessen im CI). Keine Verhaltensänderung |
| `cheetahcoin-node/regtest-easy-genesis.patch` | **Nur Test-Image** (`CHTA_REGTEST_EASY=1`, nie im Produktions-Image): leichtere Regtest-Genesis, weil das Regtest sonst mit Schwierigkeit 1 startet und nicht per CPU minebar ist |
| `cheetahcoin-node/versions.env` | Repository, Tag `v2.5.0`, fester Commit `4433f7f3…fb0`, bekannter Genesis-Hash (Mainnet) |
| `cheetahcoin-node/entrypoint.sh` | Erzeugt RPC-Zugangsdaten, schreibt `cheetahcoin.conf` (nur `rpcauth`-Hash, plus `addnode=`-Zeilen), startet `cheetahcoind` |
| `cheetahcoin-node/healthcheck.sh` | Gesund, wenn RPC antwortet; Warmup gilt als gesund |

## Warum aus dem Quellcode?
Für Cheetahcoin kennen wir keine fertigen Linux-arm64-Binaries mit prüfbaren Prüfsummen. Wir erfinden keine Prüfsummen. Der Quellcode wird deshalb auf einem nativen amd64- und einem nativen arm64-Runner gebaut (kein Emulator). Der Code stammt aus der Bitcoin-Core-0.13-Familie und braucht ältere Bibliotheken; deshalb Debian 10 (auch mit Boost 1.74 aus Debian 11 bricht `miner.cpp` ohne die `const`-Korrektur ab, gemessen). Debian 10 wird nicht mehr gepflegt; die Paketquellen kommen aus `archive.debian.org` (Signaturen werden weiter geprüft, nur die Ablaufprüfung ist aus). Das ist ein bekannter Schwachpunkt für spätere Updates.

## Sicherheit
- Zufälliges RPC-Passwort, nur in `/secrets/node-rpc.env` (0600); `cheetahcoin.conf` enthält nur den gesalzenen Hash.
- Wallet abgeschaltet (`disablewallet=1`, außerdem ohne Wallet gebaut): keine privaten Schlüssel auf der Node.
- RPC-Port 8536 wird nie veröffentlicht. Veröffentlicht wird nur P2P 8537.
- Der Quellcode wurde **nicht** auf Schadcode geprüft. Es gibt keine Release-Signatur, die wir geprüft hätten.

## Peers
Version 2.5.0 hat keine aktiven DNS-Seeds (im Test: „0 addresses found from DNS seeds“), nur eingebaute Adressen. Die Projektdokumentation (`doc/Linux_install/cheetahcoin.conf`) nennt 10 feste Adressen („live nodes“); der Entrypoint trägt sie als `addnode=` ein (überschreibbar mit `ADDNODES="ip,ip"`, leer = keine). Im CI-Lauf kam eine Verbindung zustande und die Node begann sofort zu synchronisieren; einzelne Adressen können trotzdem veraltet sein. Der Anschub-Prozess (`PEER_KICK`, Standard an) versucht sie zusätzlich per `addnode … onetry`, solange keine Verbindung besteht (dieser Teil wurde im CI nicht ausgeübt).

## Einstellungen
`CHTA_NETWORK` (main/test/regtest), `DBCACHE_MB`, `MAX_CONNECTIONS`, `PRUNE_MB` (0 = aus, sonst mindestens 550; im Dashboard änderbar über `node-tuning.env`), `RPC_ALLOW_IP`, `ADDNODES`, `PEER_KICK`.

## Noch zu prüfen
- Läuft die Node auf dem Pi 5 (nicht nur auf dem ARM-Runner)? Wie lange dauert der vollständige Mainnet-Sync, reicht der Speicher?
- `-prune` und vom Dashboard geänderte Werte (`node-tuning.env`) mit dieser Node.
- Peers: Die `addnode`-Adressen waren im CI erreichbar; ob sie dauerhaft laufen, ist offen.
