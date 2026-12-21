# RPC und Blockvorlagen (Cheetahcoin)

- `getblocktemplate` wird mit `{}` (plus `longpollid`) aufgerufen, **ohne** `rules`. Im Quellcode ist SegWit (Bit 1) nicht aktiv (Timeout 0). Liefert eine Vorlage trotzdem `default_witness_commitment` oder die Regel `segwit`, baut der Pool **keinen** Block („unsupported-segwit“).
- `coinbasevalue` = Subvention + Gebühren. Cheetahcoin hat keine Pflichtausgaben: der gesamte `coinbasevalue` geht an die Auszahladresse. Nennt eine Vorlage doch welche (`coinbasetxn`), baut der Pool keinen Block („unsupported-coinbase-rule“).
- **`bits` und `curtime` gehören zusammen** (randomSpike, siehe README): Die geforderte Schwierigkeit hängt vom Zeitstempel des neuen Blocks ab. Der Pool übernimmt beide aus derselben Vorlage, rechnet `bits` nie selbst und lässt `ntime` nicht verändern. `bits` darf bis `powLimit × 500` reichen (so prüft es `CheckProofOfWork` im Quellcode). Das Dashboard zeigt die Stufe (normal / Cheetah / Spike).
- Beträge müssen ganze Satoshi sein (1 CHTA = 100.000.000). Dezimalwerte werden abgelehnt, keine Einheiten werden geraten.
- Prüfung: `getblocktemplate` mit `{"mode":"proposal","data":<hex>}`; bei `submitblock` → `rejected` ohne Grund holt der Pool den Grund per Proposal.
- Block: 80-Byte-Header, Anzahl Transaktionen, Coinbase, Transaktionen. Keine Signatur, keine Witness-Daten. `sigoplimit` 20000 und `sizelimit` 4.000.000 stehen laut Quellcode in der Vorlage.
- **Ungeprüft gegen eine echte Node:** Feldnamen und Form der Vorlage. Erster Test: `scripts/gbt_dump.py` (siehe `LIVE-CHECKS.md`).
