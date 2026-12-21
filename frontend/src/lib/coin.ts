// Muss in JEDER Coin-Variante dieses Projekts stehen: in welcher Form die Auszahladresse eingegeben wird.
// Beim Anlegen eines weiteren Coins diese Datei anpassen (Beispieladresse, Schreibweise, Hinweis fuer den Miner).
export const COIN = {
  name: "Cheetahcoin (CHTA)",
  /** Beispielform, bewusst keine echte Adresse. */
  addressExample: "C…",
  /** Dashboard, Feld „Auszahladresse“. */
  payoutHelp:
    "Form: Cheetahcoin-Adresse, die mit C (Standardadresse) oder 3 (Skript-Adresse) beginnt. Es gibt keine SegWit-Adressen. Adressen anderer Coins und Testnet-Adressen werden abgelehnt.",
  /** Miner, Feld „Benutzername“. */
  minerUserHelp:
    "Im Miner die Adresse als Benutzername eingeben: <Adresse>.<Workername>. Der Pool zahlt immer an die im Dashboard hinterlegte Adresse.",
  algoNote: "SHA-256-basierte Node: Sie arbeitet mit dem SHA-256-Verfahren (doppeltes SHA-256, „SHA256d“). Dein Miner muss dieses Verfahren beherrschen.",
  feeNote: "Das Cheetahcoin-Netzwerk schreibt keine Pflichtausgaben in der Coinbase vor: Die gesamte Blockbelohnung (Subvention plus Gebühren) geht an deine Auszahladresse. Dieses Projekt erhält davon nichts.",
} as const;
