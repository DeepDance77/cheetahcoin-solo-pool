# Änderungen

## 0.1.0
Erste Version des Cheetahcoin Solo Pools (CHTA), abgeleitet vom Bitcoin Cash Solo Pool 0.1.3 (enthält dessen Node-Einstellungen über `node-tuning.env`, die Versionsanzeige und den Prune-Hinweis).
- Node: **Cheetahcoin Core v2.5.0** (ShorelineCrypto/Cheetahcoin, MIT), **aus dem Quellcode gebaut** (fester Commit in `cheetahcoin-node/versions.env`, amd64 und arm64 nativ). Port P2P 8537, RPC 8536 (intern).
- Stratum V1, SHA256d. Pool-Ports: Dashboard 8789, Stratum 9884.
- **8 Nachkommastellen** (1 CHTA = 100.000.000), Blockbelohnung laut Quellcode 10.000 CHTA.
- **Keine Pflichtausgaben** in der Coinbase: die ganze Belohnung geht an die eigene Adresse. Nennt eine Blockvorlage künftig doch welche, baut der Pool keinen Block („unsupported-coinbase-rule“). Coinbase-Transaktionsversion 1.
- Adressen: Base58Check (`C…` und `3…`; Test/Regtest Versionsbyte 88/196). Kein Bech32, kein CashAddr, kein SegWit: Eine Vorlage mit SegWit-Regel wird abgelehnt („unsupported-segwit“).
- **randomSpike-Schwierigkeit (ab Blockhöhe 5221830):** `bits` und `curtime` kommen immer zusammen aus der Blockvorlage; `ntime` wird nicht verändert (kein ntime-Rolling, keine erneute Ausgabe mit frischer Zeit); die Pool-Prüfgrenze für `bits` ist `powLimit × 500` wie im Quellcode (`CheckProofOfWork`). Das Dashboard zeigt die Stufe der aktuellen Vorlage (normal / Cheetah / Spike).
- Dashboard: Kopf „DeepDance Cheetahcoin Solo Node“, SHA-256-Hinweis, Projekt-Reiter, Spendenzeile, zweisprachig (DE/EN), neues Gepard-Icon.
- Geprüft (automatisch, gegen eine **simulierte** Node): Python- und Frontend-Tests; die Genesis-Merkle-Wurzel und beide Genesis-Hashes aus dem Quellcode werden exakt reproduziert. **Nicht geprüft:** Bau der Node, Regtest und Mainnet mit einer echten Node, Docker, Raspberry Pi 5, Umbrel/5tratumOS, echter Blockfund.
