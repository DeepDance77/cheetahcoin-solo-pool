"""getblocktemplate-Antwort fuer Tests. Die Feldmenge entspricht der echten Antwort von Cheetahcoin Core 29.2.0 (im Regtest gemessen);
die Werte (Hoehe, Hashes, Betrag) sind erfunden. Die Target-Werte stehen hier ABSICHTLICH fest
(nicht aus chtapool berechnet), damit der Test nicht zirkulaer ist: 0x1d00ffff ist Diff-1.
"""
KNOWN_TARGETS = {
    "1d00ffff": "00000000ffff" + "0" * 52,
    "20123456": "123456" + "0" * 58,
    "1f00ffff": "0000ffff" + "0" * 56,   # 2^240: im Test mit Python-SHA256d in ca. 65.000 Versuchen zu treffen
    "207fffff": "7fffff" + "0" * 58,   # Regtest-Minimum: knapp die Haelfte aller Hashes erreicht das Target
    "1e01f3ff": "000001f3ff" + "0" * 54,   # Cheetah-Modus: powLimit * 500 (src/pow.cpp v2.5.0)
    "1836f9bf": "0" * 16 + "36f9bf" + "0" * 42,   # Spike-Modus: powLimit / 20 Milliarden
}
PREV_A = "11" * 32
PREV_B = "22" * 32

# Nur fuer Tests der Abwehr: so wuerde eine Vorlage aussehen, die (anders als Cheetahcoin Core 29.2.0) Pflichtausgaben nennt.
MINERFUND_ADDRESS = "cheetahcoin:pppyysjzgfpyysjzgfpyysjzgfpyysjzggcgeuuv9w"
MINERFUND_MIN = 25_000_000


def tx(n: int, fee: int = 100) -> dict:
    return {"data": "0100" * n + "00", "txid": f"{n:02x}" * 32, "hash": f"{n:02x}" * 32,
            "depends": [], "fee": fee, "sigops": 4}


def gbt(height=1000, prev=PREV_A, bits="1d00ffff", coinbasevalue=1_000_000_000_000, txs=(), curtime=1_700_000_000,
        mintime=1_699_999_000, longpollid=None, required=None, **over) -> dict:
    """Felder nach dem Quellcode von getblocktemplate (Cheetahcoin v2.5.0, src/rpc/mining.cpp); NICHT an einer laufenden Node gemessen.
    required="coinbasetxn" simuliert eine Vorlage mit Pflichtausgaben, die der Pool ablehnen muss."""
    d = {
        "capabilities": ["proposal"], "version": 536870912,
        "previousblockhash": prev, "transactions": [tx(n) for n in txs], "coinbaseaux": {"flags": ""},
        "coinbasevalue": coinbasevalue, "longpollid": longpollid or (prev + "0"),
        "target": KNOWN_TARGETS[bits], "mintime": mintime, "mutable": ["time", "transactions", "prevblock"],
        "noncerange": "00000000ffffffff", "sigoplimit": 20000, "sizelimit": 4000000, "weightlimit": 4000000,
        "rules": ["csv"],
        "curtime": curtime, "bits": bits, "height": height,
    }
    if required == "coinbasetxn":
        d["coinbasetxn"] = {"minerfund": {"addresses": [MINERFUND_ADDRESS], "minimumvalue": MINERFUND_MIN}}
    d.update(over)
    return d
