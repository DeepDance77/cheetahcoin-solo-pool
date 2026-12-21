"""Cheetahcoin-Einheiten.

1 CHTA = 100_000_000 Satoshi (Cheetahcoin Core v2.5.0, src/amount.h: COIN = 100000000). Das sind 8 Dezimalstellen
(wie bei Bitcoin). Alle Betraege im Pool sind ganze Zahlen in Satoshi (kleinste Einheit).
"""
from __future__ import annotations

COIN = 100_000_000
DECIMALS = 8


def format_chta(units: int) -> str:
    """Satoshi -> CHTA-Text ohne Rundungsfehler, z. B. 1_000_000_000_000 -> '10000'."""
    if not isinstance(units, int) or isinstance(units, bool):
        raise TypeError("units must be int")
    sign = "-" if units < 0 else ""
    whole, frac = divmod(abs(units), COIN)
    if frac == 0:
        return f"{sign}{whole}"
    return f"{sign}{whole}.{frac:0{DECIMALS}d}".rstrip("0")


def parse_chta(text: str) -> int:
    """CHTA-Text -> Satoshi. Mehr als 8 Nachkommastellen sind ein Fehler."""
    t = text.strip()
    neg = t.startswith("-")
    if neg:
        t = t[1:]
    if not t or t.count(".") > 1 or not t.replace(".", "").isdigit():
        raise ValueError(f"invalid CHTA amount: {text!r}")
    whole, _, frac = t.partition(".")
    if len(frac) > DECIMALS:
        raise ValueError(f"too many decimal places (max {DECIMALS})")
    value = int(whole or "0") * COIN + int((frac + "0" * DECIMALS)[:DECIMALS])
    return -value if neg else value
