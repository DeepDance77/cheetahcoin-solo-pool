"""Cheetahcoin-Adressen -> Auszahlscript.

Cheetahcoin (Bitcoin-Core-Abkoemmling, Quellcode v2.5.0) kennt NUR Base58Check-Adressen (kein Bech32, kein CashAddr):
- Mainnet: P2PKH Versionsbyte 28 (Adressen beginnen mit "C"), P2SH Versionsbyte 5 (beginnen mit "3").
- Testnet und Regtest: P2PKH 88, P2SH 196.
Die Werte stehen in src/chainparams.cpp (base58Prefixes) und werden im Regtest an der echten Node gemessen (siehe docs/14-testumgebung.md).
Zusaetzlich gleicht der Pool die Adresse beim Speichern mit der Node ab (`validateaddress`).
Es werden NIE private Schluessel verarbeitet. Adressen anderer Coins (z. B. Bitcoin, Versionsbyte 0) werden abgelehnt.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from chtacommon.rpc import RpcClient, RpcError

NETWORKS = {
    "main": {"p2pkh": 28, "p2sh": 5},
    "test": {"p2pkh": 88, "p2sh": 196},
    "regtest": {"p2pkh": 88, "p2sh": 196},
}

_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_B58_INDEX = {c: i for i, c in enumerate(_B58)}


class AddressError(Exception):
    pass


@dataclass(frozen=True)
class PayoutTarget:
    address: str
    network: str
    kind: str          # p2pkh | p2sh
    script: bytes      # scriptPubKey

    @property
    def script_hex(self) -> str:
        return self.script.hex()


def script_for(kind: str, hash160: bytes) -> bytes:
    if len(hash160) != 20:
        raise AddressError("hash must be 20 bytes")
    if kind == "p2pkh":
        return b"\x76\xa9\x14" + hash160 + b"\x88\xac"
    if kind == "p2sh":
        return b"\xa9\x14" + hash160 + b"\x87"
    raise AddressError(f"unsupported address kind {kind!r}")


# -- Base58Check (Legacy) -----------------------------------------------------
def base58check_decode(text: str) -> tuple[int, bytes]:
    """-> (Versionsbyte, Nutzdaten). Prueft die Pruefsumme (doppeltes SHA256)."""
    num = 0
    for ch in text:
        if ch not in _B58_INDEX:
            raise AddressError("invalid character in Base58 address")
        num = num * 58 + _B58_INDEX[ch]
    body = num.to_bytes((num.bit_length() + 7) // 8, "big")
    pad = len(text) - len(text.lstrip("1"))
    raw = b"\x00" * pad + body
    if len(raw) < 5:
        raise AddressError("address too short")
    payload, checksum = raw[:-4], raw[-4:]
    if hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4] != checksum:
        raise AddressError("bad Base58 checksum")
    return payload[0], payload[1:]


# -- Oeffentliche API -------------------------------------------------------------
def decode_address(address: str, network: str = "main") -> PayoutTarget:
    if network not in NETWORKS:
        raise AddressError(f"unknown network {network!r}")
    if not isinstance(address, str):
        raise AddressError("address must be text")
    addr = address.strip()
    if not addr or any(c.isspace() for c in addr):
        raise AddressError("address is empty or contains whitespace")
    params = NETWORKS[network]
    version, payload = base58check_decode(addr)
    if len(payload) != 20:
        raise AddressError("Base58 payload must be 20 bytes")
    if version == params["p2pkh"]:
        return PayoutTarget(addr, network, "p2pkh", script_for("p2pkh", payload))
    if version == params["p2sh"]:
        return PayoutTarget(addr, network, "p2sh", script_for("p2sh", payload))
    for net, p in NETWORKS.items():
        if net != network and version in (p["p2pkh"], p["p2sh"]) and version not in (params["p2pkh"], params["p2sh"]):
            raise AddressError(f"address belongs to network '{net}', not '{network}'")
    raise AddressError(f"unknown address version byte {version}")


def encode_address(kind: str, hash160: bytes, network: str = "main") -> str:
    """Base58Check-Adresse aus Art und Hash160 (fuer Anzeige und Tests)."""
    if network not in NETWORKS:
        raise AddressError(f"unknown network {network!r}")
    if kind not in ("p2pkh", "p2sh"):
        raise AddressError(f"unsupported address kind {kind!r}")
    if len(hash160) != 20:
        raise AddressError("hash must be 20 bytes")
    payload = bytes([NETWORKS[network][kind]]) + hash160
    raw = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    num = int.from_bytes(raw, "big")
    out = ""
    while num:
        num, rem = divmod(num, 58)
        out = _B58[rem] + out
    return "1" * (len(raw) - len(raw.lstrip(b"\x00"))) + out


def script_to_address(script: bytes, network: str = "main") -> str | None:
    """Rueckrichtung fuer die Anzeige. None, wenn kein P2PKH/P2SH."""
    if len(script) == 25 and script[:3] == b"\x76\xa9\x14" and script[23:] == b"\x88\xac":
        return encode_address("p2pkh", script[3:23], network)
    if len(script) == 23 and script[:2] == b"\xa9\x14" and script[22:] == b"\x87":
        return encode_address("p2sh", script[2:22], network)
    return None


def verify_with_node(rpc: RpcClient, target: PayoutTarget) -> tuple[bool, str]:
    """Gegenpruefung mit der Node (`validateaddress`). Nur ein exakt gleiches scriptPubKey zaehlt.

    Wichtig, weil die Auszahlung an genau dieses Script geht. Bei jedem Zweifel: nicht bestaetigt.
    """
    try:
        res = rpc.call("validateaddress", [target.address])
    except RpcError as exc:
        return False, f"node error {exc.code}: {exc.message}"
    if not isinstance(res, dict) or res.get("isvalid") is not True:
        return False, "node says the address is invalid"
    spk = res.get("scriptPubKey")
    if not isinstance(spk, str):
        return False, "node response has no scriptPubKey (inconclusive)"
    if spk.lower() != target.script_hex:
        return False, "scriptPubKey from node differs from locally derived script"
    return True, "confirmed by node"
