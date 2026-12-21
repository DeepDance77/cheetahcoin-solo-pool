# Coinbase und Auszahladresse (Cheetahcoin)

## Auszahladresse
Base58Check-Adresse: Mainnet beginnt mit `C` (P2PKH, Versionsbyte 28) oder `3` (P2SH, Versionsbyte 5). Test- und Regtest-Netz: Versionsbyte 88 (P2PKH) und 196 (P2SH). Es gibt in Cheetahcoin weder Bech32 noch CashAddr. Adressen anderer Coins und Adressen eines anderen Netzes werden abgelehnt (z. B. Bitcoin-`1…`, `bc1…`, `bitcoincash:…`). Die Prüfsumme wird geprüft und die Kodierung gegen den Quellcode (`src/chainparams.cpp`) geführt; die Node-Gegenprobe (`validateaddress` muss dasselbe Script liefern, `scripts/node_address_check.py`) ist **ungeprüft** und läuft erst, wenn die Node gebaut ist.

Im Miner trägst du als Benutzername `<Adresse>.<Workername>` ein.

## Coinbase-Aufbau
Transaktionsversion 1 (`CURRENT_VERSION` im Quellcode), ein Input (BIP34-Höhe, Pool-Tag `/chta-solo/`, Extranonce), genau ein Output: **dein Anteil = der ganze `coinbasevalue`** (Subvention plus Gebühren).

## Keine Pflicht-Outputs
Cheetahcoin schreibt keine Ausgaben in der Coinbase vor . Das Dashboard zeigt „Dein Anteil bei einem Blockfund“ gleich der gesamten Belohnung. Falls ein künftiges Netz-Upgrade Pflichtausgaben einführt, erkennt der Pool das an `coinbasetxn` in der Vorlage und baut dann **keinen** Block, statt einen ungültigen zu bauen.

## Nicht gemessen
Alles in diesem Dokument stammt aus dem Quellcode v2.5.0 und der Pool-Logik, nicht aus Messungen an einer echten Node. Offen (siehe `LIVE-CHECKS.md`): Annahme von Tx-Version 1 mit einer Ausgabe, Reife 100 Blöcke auf Mainnet (`COINBASE_MATURITY` laut Quellcode), Annahme eines echten Blocks. Ein Block gilt erst als „funktioniert“, wenn `mainnet_proposal_check.py` und danach ein echter Fund bestätigt sind.
