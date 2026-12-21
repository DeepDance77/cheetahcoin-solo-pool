"""Target- und Difficulty-Rechnung (Bitcoin-Familie, gilt unveraendert fuer Cheetahcoin).

Port von arith_uint256::SetCompact/GetCompact (arith_uint256.cpp) und der Vorbedingungen
von CheckProofOfWork (pow.cpp). Getestet gegen die Vektoren aus
src/test/arith_uint256_tests.cpp.

Regel: Das Netzwerk-Target kommt IMMER aus `bits` der aktuellen Vorlage, nie aus einer
Float-Difficulty (siehe docs/06-coinbase.md).
"""
from __future__ import annotations

from typing import NamedTuple

MASK256 = (1 << 256) - 1

# powLimit je Netz (src/chainparams.cpp v2.5.0: main/test 00000000ffff...ff, regtest 7fff...ff).
# Cheetahcoin prueft CheckProofOfWork (src/pow.cpp) gegen powLimit * 500 ("Cheetah-Limit", mod 2^256 wie arith_uint256), nicht gegen
# powLimit selbst: im Cheetah-Modus ist das Ziel bis zu 500-mal leichter als das Limit. Die Werte hier sind dieses Cheetah-Limit.
# Nur eine Plausibilitaetsgrenze; die Vorlage der Node bleibt massgeblich.
CHEETAH_FACTOR = 500            # pow.cpp: bnCheetah = powLimit * 500 (Version 2.5.0, Hoehe > 5221830)
SPIKE_DIVISOR = 20_000_000_000  # pow.cpp: bnSpike = powLimit / 20000000000
BASE_POW_LIMIT = {
    "main": (1 << 224) - 1,     # 00000000ffff...ff
    "test": (1 << 224) - 1,     # 00000000ffff...ff
    "regtest": (1 << 255) - 1,  # 7fffffff...ff
}
POW_LIMIT = {net: (lim * CHEETAH_FACTOR) & ((1 << 256) - 1) for net, lim in BASE_POW_LIMIT.items()}

# Referenz von GetDifficulty (nBits 0x1d00ffff), identisch mit Bitcoins Diff-1.
DIFF1_TARGET = 0xFFFF << 208


class Compact(NamedTuple):
    target: int
    negative: bool
    overflow: bool


def compact_to_target(nbits: int) -> Compact:
    """Exakter Port von arith_uint256::SetCompact."""
    if not 0 <= nbits <= 0xFFFFFFFF:
        raise ValueError("nbits must be uint32")
    size = nbits >> 24
    word = nbits & 0x007FFFFF
    if size <= 3:
        word >>= 8 * (3 - size)
        value = word
    else:
        value = (word << (8 * (size - 3))) & MASK256
    negative = word != 0 and (nbits & 0x00800000) != 0
    overflow = word != 0 and (size > 34 or (word > 0xFF and size > 33) or (word > 0xFFFF and size > 32))
    return Compact(value, negative, overflow)


def target_to_compact(target: int, negative: bool = False) -> int:
    """Exakter Port von arith_uint256::GetCompact."""
    if target < 0 or target > MASK256:
        raise ValueError("target out of range")
    size = (target.bit_length() + 7) // 8
    if size <= 3:
        compact = (target << (8 * (3 - size))) & 0xFFFFFFFF
    else:
        compact = (target >> (8 * (size - 3))) & 0xFFFFFFFF
    if compact & 0x00800000:
        compact >>= 8
        size += 1
    assert compact & ~0x007FFFFF == 0
    assert size < 256
    compact |= size << 24
    if negative and compact & 0x007FFFFF:
        compact |= 0x00800000
    return compact


def target_hex(target: int) -> str:
    """64 Hex-Zeichen, Big-Endian (so gibt Core `target` im Template aus)."""
    return f"{target:064x}"


def check_pow_bits(nbits: int, pow_limit: int) -> tuple[bool, str]:
    """Vorbedingungen aus CheckProofOfWork: nicht negativ, nicht 0, kein Overflow, <= powLimit."""
    c = compact_to_target(nbits)
    if c.negative:
        return False, "negative"
    if c.overflow:
        return False, "overflow"
    if c.target == 0:
        return False, "zero"
    if c.target > pow_limit:
        return False, "above-powlimit"
    return True, "ok"


def core_difficulty(nbits: int) -> float:
    """Wie GetDifficulty() in rpc/blockchain.cpp (Anzeigewert, kein Prueftarget)."""
    shift = (nbits >> 24) & 0xFF
    mantissa = nbits & 0x00FFFFFF
    if mantissa == 0:
        return 0.0
    diff = 0x0000FFFF / mantissa
    while shift < 29:
        diff *= 256.0
        shift += 1
    while shift > 29:
        diff /= 256.0
        shift -= 1
    return diff


def difficulty_from_target(target: int) -> float:
    """Exakte Difficulty relativ zu Diff-1 (Anzeige)."""
    if target <= 0:
        raise ValueError("target must be positive")
    return DIFF1_TARGET / target


def difficulty_tier(nbits: int, network: str = "main") -> str:
    """Einstufung der Schwierigkeit einer Vorlage nach den Regeln von Version 2.5.0 (nur zur Anzeige):
    "cheetah" (powLimit * 500, leichtester Modus), "spike" (powLimit / 20 Milliarden, praktisch nicht zu loesen)
    oder "normal" (jeder andere Wert, der regulaere Schwierigkeitswert des Netzes)."""
    base = BASE_POW_LIMIT[network]
    cheetah = compact_to_target(target_to_compact((base * CHEETAH_FACTOR) & MASK256)).target
    spike = compact_to_target(target_to_compact(base // SPIKE_DIVISOR)).target
    target = compact_to_target(nbits).target
    if target == cheetah:
        return "cheetah"
    if target == spike:
        return "spike"
    return "normal"
