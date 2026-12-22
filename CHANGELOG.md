# Änderungen

## 0.1.2
- Texte korrigiert: Die Blockbelohnung startete bei 10.000 CHTA und halbiert sich alle 1.050.000 Blöcke. Bei Blockhöhe 5.349.138 betrug sie laut Meldung des Betreibers 312,5 CHTA (Umbrel-Beschreibung nannte noch 10.000). Die Anzeige im Dashboard liest den Wert aus der Blockvorlage und war nicht betroffen.
- Erster Mainnet-Block (vom Betreiber gemeldet, siehe `docs/LIVE-CHECKS.md`).

## 0.1.1
- Dashboard-Port von 8789 auf **8791** geändert (8789 und 8790 sind im Media-Store durch Jellyfin und Emby belegt).
- Kommentar in `backend/app/main.py` korrigiert: Die Pi-Messung dort stammt aus einer anderen Solo-Pool-App.

## 0.1.0
Erste Version des Cheetahcoin Solo Pools (CHTA), abgeleitet vom Bitcoin Cash Solo Pool 0.1.3 (enthält dessen Node-Einstellungen über `node-tuning.env`, die Versionsanzeige und den Prune-Hinweis).
- Node: **Cheetahcoin Core v2.5.0** (ShorelineCrypto/Cheetahcoin, MIT), **aus dem Quellcode gebaut** (fester Commit in `cheetahcoin-node/versions.env`, amd64 und arm64 nativ). Port P2P 8537, RPC 8536 (intern).
- Stratum V1, SHA256d. Pool-Ports: Dashboard 8791, Stratum 9884.
- **8 Nachkommastellen** (1 CHTA = 100.000.000), Blockbelohnung laut Quellcode 10.000 CHTA.
- **Keine Pflichtausgaben** in der Coinbase: die ganze Belohnung geht an die eigene Adresse. Nennt eine Blockvorlage künftig doch welche, baut der Pool keinen Block („unsupported-coinbase-rule“). Coinbase-Transaktionsversion 1.
- Adressen: Base58Check (`C…` und `3…`; Test/Regtest Versionsbyte 88/196). Kein Bech32, kein CashAddr, kein SegWit: Eine Vorlage mit SegWit-Regel wird abgelehnt („unsupported-segwit“).
- **randomSpike-Schwierigkeit (ab Blockhöhe 5221830):** `bits` und `curtime` kommen immer zusammen aus der Blockvorlage; `ntime` wird nicht verändert (kein ntime-Rolling, keine erneute Ausgabe mit frischer Zeit); die Pool-Prüfgrenze für `bits` ist `powLimit × 500` wie im Quellcode (`CheckProofOfWork`). Das Dashboard zeigt die Stufe der aktuellen Vorlage (normal / Cheetah / Spike).
- Dashboard: Kopf „DeepDance Cheetahcoin Solo Node“, SHA-256-Hinweis, Projekt-Reiter, Spendenzeile, zweisprachig (DE/EN), neues Gepard-Icon.
- Geprüft (automatisch): Python- und Frontend-Tests mit simulierter Node; die Genesis-Merkle-Wurzel und beide Genesis-Hashes aus dem Quellcode werden exakt reproduziert. **Im CI gegen die echte Node:** Bau und Start auf amd64 und arm64, Genesis-Hash, Adress-Prüfung gegen `validateaddress`, Regtest mit drei vom Pool gefundenen und von der Node angenommenen Blöcken (Test-Image mit leichterer Regtest-Genesis). **Nicht geprüft:** vollständiger Mainnet-Sync, Mainnet-Blockvorlage und randomSpike-Stufen, Raspberry Pi 5, Docker-Compose-/Umbrel-Betrieb, 5tratumOS, echter Blockfund mit einem Miner.
- Node-Bau: kleine `const`-Korrektur an sieben Funktionen und Debian 10 als Basis nötig (siehe `docs/03-node.md`). Healthcheck per Cookie, weil diese Node-Version kein `-stdinrpcpass` kennt.
