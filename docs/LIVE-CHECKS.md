# Live-Prüfungen (nur mit echter Cheetahcoin-Node möglich)

Die Mining-Funktion ist **nicht als produktionsreif freigegeben**. Diese App ist neu (0.1.0): **Nichts davon wurde bisher gegen eine echte Cheetahcoin-Node geprüft.** Alle Angaben zur Node stammen aus dem Quellcode v2.5.0 (ShorelineCrypto/Cheetahcoin, MIT).

## 1. Zuerst auf GitHub (kein Pi nötig)
1. Actions → **Node-Image** → „Run workflow“: baut die Node aus dem Quellcode (amd64 und arm64, lange Laufzeit), startet sie und prüft den Genesis-Hash (`getblockhash 0` muss `0000000090ae6bab…ee7be` sein). **Ergebnis hier eintragen.**
2. Actions → **Regtest gegen echte Node**: zwei verbundene Regtest-Nodes, der Pool findet drei Blöcke, die die Node annehmen muss; außerdem die Adress-Prüfung (`scripts/node_address_check.py`: `validateaddress` der Node gegen die Kodierung des Pools).

## 2. Danach auf dem Gerät (Node synchron)
1. `scripts/gbt_dump.py`: zeigt die rohe Blockvorlage und ob der Pool sie versteht. **Ausgabe schicken**, falls etwas nicht passt. Wichtig: Feldnamen, `bits` zusammen mit `curtime` (randomSpike), keine `default_witness_commitment`.
2. `scripts/mainnet_proposal_check.py --address <deine Adresse>`: baut einen Block mit Nonce 0 und lässt die Node prüfen (nichts wird eingereicht). Erwartung „GÜLTIG“; die Gegenproben müssen abgelehnt werden.
3. Miner anschließen; Shares prüfen. Im Dashboard die Stufe der Schwierigkeit (normal / Cheetah / Spike) beobachten und notieren, wie oft sie wechselt.

Aufruf auf dem Pi: `curl -s https://raw.githubusercontent.com/<OWNER>/cheetahcoin-solo-pool/main/scripts/<skript>.py | docker exec -i <web-container> python - [--address <adresse>]`

| Offen | Status |
|---|---|
| Bau der Node aus dem Quellcode (Debian 11, amd64 und arm64) | **nicht gebaut** |
| Start der Node, Genesis-Hash, Optionen des Entrypoints (`-rpcthreads`, `-rpcworkqueue`, `-dbcache`, `-prune`) | ungeprüft |
| Feste Peers (`addnode`, aus der Projektdoku) erreichbar | ungeprüft, einzelne können veraltet sein |
| Mainnet-Sync, Dauer auf dem Pi 5 | ungemessen |
| Vorlagenform (`getblocktemplate`), Coinbase (1 Ausgabe, Tx-Version 1), Blockannahme | **nur aus dem Quellcode gelesen**, nicht gemessen |
| Adress-Kodierung (`C…`, `3…`) gegen `validateaddress` | ungeprüft (Selbsttest des Dekoders mit eigenen Testvektoren und der vom Betreiber genannten Adresse, nur offline) |
| randomSpike: Wie oft liefert die Node welche Stufe? Wie verhält sich `bits` zu `curtime` in der Vorlage? | ungemessen. Der Pool verändert `ntime` nie. Eine Strategie, die Zeit für die leichte Cheetah-Stufe zu wählen, ist **bewusst nicht eingebaut** |
| Reife 100 Blöcke | ungeprüft (Quellcode: `COINBASE_MATURITY` 100) |
| Start auf dem Pi 5, Docker, umbrelOS, 5tratumOS | ungetestet |
| Echter Blockfund | nicht erfolgt |
| Netzwerkaktivität (Blöcke werden gefunden) | vom Betreiber bestätigt („Cheetahcoin lebt“, 2026-12-21), nicht nachgeprüft |
