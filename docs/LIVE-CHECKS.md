# Live-Prüfungen (nur mit echter Cheetahcoin-Node möglich)

Die Mining-Funktion ist **nicht als produktionsreif freigegeben**. Diese App ist neu (0.1.2). Gegen eine echte Node geprüft ist bisher **nur, was unter „Gemessen im CI“ steht**; alles andere stammt aus dem Quellcode v2.5.0 (ShorelineCrypto/Cheetahcoin, MIT) und ist ungemessen.

## Gemessen im CI (GitHub Actions, 2026-12-21)
- Die Node (v2.5.0, `Cheetahcoin Core Daemon version v2.5.0.0-randomSpike-P14x`) **baut und startet auf amd64 und arm64** (native GitHub-Runner, nicht der Raspberry Pi). Der Genesis-Hash stimmt mit dem Quellcode überein.
- Mit dem echten Entrypoint verband sich die Node mit echten Peers (die `addnode`-Adressen aus der Projektdoku waren erreichbar) und lud im Test schon nach etwa 40 Sekunden einige tausend Blöcke (Höhe ≈ 8600 auf dem arm64-Runner).
- Die Adress-Prüfung des Pools stimmt mit `validateaddress` der echten Node überein (`C…` und `3…` gültig, Adressen anderer Coins und Netze ungültig, gleiche Scripts).
- Regtest: Der Pool fand **drei Blöcke, die die echte Node annahm** (Hash, Höhe, Nonce, nBits, Merkle-Wurzel, Zeit, Hauptkette; Coinbase: eine Ausgabe an die konfigurierte Adresse). **Einschränkung:** Dafür wird ein Test-Image mit leichterer Regtest-Genesis benutzt (`CHTA_REGTEST_EASY=1`, `cheetahcoin-node/regtest-easy-genesis.patch`), weil das Regtest dieses Forks sonst mit Schwierigkeit 1 startet und per CPU nicht minebar ist. Mainnet, Testnet und der Konsens-Code sind im Test-Image unverändert.
- `getblocktemplate` verlangt in dieser Node **immer** Peers und das Ende des Initial Block Download, auch im Regtest.
- `getblock` kennt hier nur `true/false` (kein Verbosity 2), `-stdinrpcpass` gibt es nicht: der Healthcheck nutzt deshalb das Cookie im Datenordner.
- Für den Bau waren zwei kleine Anpassungen nötig (`const-comparators.patch`; Debian 10 statt 11).


## 1. Zuerst auf GitHub (kein Pi nötig)
1. Actions → **Node-Image** (läuft bei Änderungen an `cheetahcoin-node/` automatisch, sonst von Hand): baut die Node nativ auf amd64 und arm64, startet sie, prüft Genesis-Hash und Adress-Kodierung. **Zuletzt grün.**
2. Actions → **Regtest gegen echte Node**: zwei verbundene Regtest-Nodes, der Pool findet drei Blöcke, die die Node annehmen muss. **Zuletzt grün** (mit dem Test-Image, siehe oben).

## 2. Danach auf dem Gerät (Node synchron)
1. `scripts/gbt_dump.py`: zeigt die rohe Blockvorlage und ob der Pool sie versteht. **Ausgabe schicken**, falls etwas nicht passt. Wichtig: Feldnamen, `bits` zusammen mit `curtime` (randomSpike), keine `default_witness_commitment`.
2. `scripts/mainnet_proposal_check.py --address <deine Adresse>`: baut einen Block mit Nonce 0 und lässt die Node prüfen (nichts wird eingereicht). Erwartung „GÜLTIG“; die Gegenproben müssen abgelehnt werden.
3. Miner anschließen; Shares prüfen. Im Dashboard die Stufe der Schwierigkeit (normal / Cheetah / Spike) beobachten und notieren, wie oft sie wechselt.

Aufruf auf dem Pi: `curl -s https://raw.githubusercontent.com/<OWNER>/cheetahcoin-solo-pool/main/scripts/<skript>.py | docker exec -i <web-container> python - [--address <adresse>]`

| Offen | Status |
|---|---|
| Bau der Node aus dem Quellcode (Debian 10, amd64 und arm64) | **im CI gebaut, grün** (Raspberry Pi 5 selbst: nicht geprüft) |
| Start der Node, Genesis-Hash | **im CI geprüft, grün** |
| Optionen des Entrypoints (`-rpcthreads`, `-rpcworkqueue`, `-dbcache`, `-prune`) | Start mit den Standardwerten im CI grün; `-prune` und geänderte Werte ungeprüft |
| Feste Peers (`addnode`, aus der Projektdoku) | im CI erreichbar (Sync begann); Dauerzustand ungeprüft |
| Mainnet-Sync bis zur Spitze, Dauer auf dem Pi 5 | ungemessen |
| Vorlagenform (`getblocktemplate`) im **Regtest**, Coinbase (1 Ausgabe, Tx-Version 1), Blockannahme | **im Regtest-CI gemessen, grün** (3 Blöcke angenommen); im **Mainnet** ungemessen |
| Adress-Kodierung (`C…`, `3…`) gegen `validateaddress` | **im CI gegen die echte Node geprüft, grün** |
| randomSpike: Wie oft liefert die Node welche Stufe? Wie verhält sich `bits` zu `curtime` in der Vorlage? | ungemessen. Der Pool verändert `ntime` nie. Eine Strategie, die Zeit für die leichte Cheetah-Stufe zu wählen, ist **bewusst nicht eingebaut** |
| Reife 100 Blöcke | ungeprüft (Quellcode: `COINBASE_MATURITY` 100) |
| Start auf dem Pi 5, Docker-Compose-Betrieb, umbrelOS, 5tratumOS | ungetestet |
| Echter Blockfund | **3 Blöcke im Mainnet, vom Betreiber gemeldet** (Benachrichtigungen in ControlMyMiner, je 312,5 CHTA): Höhe 5.349.138 (22.12.2026, 20:51), 5.349.392 (23.12.2026, 04:06) und 5.349.487 (23.12.2026, 06:33). Die Auszahlung des ersten Blocks an die eigene Adresse hat laut Betreiber geklappt. Ich habe die Blöcke nicht selbst in der Blockchain nachgeprüft. Die Höhe liegt über 5.221.830, also galt die randomSpike-Regel. |
| Netzwerkaktivität (Blöcke werden gefunden) | vom Betreiber bestätigt („Cheetahcoin lebt“, 2026-12-21), nicht nachgeprüft |
