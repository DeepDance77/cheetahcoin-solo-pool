"""getblocktemplate lesen, pruefen und typisieren.

Verhalten der Cheetahcoin-Node nach dem Quellcode v2.5.0 (src/rpc/mining.cpp, Bitcoin-Core-0.13-Familie): Felder version,
previousblockhash, transactions, coinbaseaux, coinbasevalue, longpollid, target, mintime, mutable, noncerange, sigoplimit,
sizelimit, weightlimit, curtime, bits, height, capabilities. NOCH NICHT an einer laufenden Node gemessen (docs/LIVE-CHECKS.md).
- Aufruf ohne `rules`: SegWit ist im Quellcode vorhanden, aber nicht aktiviert (Deployment mit nTimeout 0). Taucht ein
  `default_witness_commitment` oder die Regel `segwit` auf, baut der Pool KEINEN Block (Fehler "unsupported-segwit"), weil die
  Coinbase dann eine Witness-Verpflichtung braeuchte. Long-Poll ueber `longpollid`.
- `coinbasevalue` = Subvention (Start 10000 CHTA, halbiert alle 1.050.000 Bloecke; Hoehe 5.349.138: 312,5 CHTA) PLUS Gebuehren, in Satoshi (1 CHTA = 100.000.000).
  Die Coinbase hat keine Pflichtausgaben: der gesamte Betrag geht an die Auszahladresse.
- `bits` und `curtime` gehoeren ZUSAMMEN: die geforderte Schwierigkeit haengt von der Blockzeit ab (randomSpike, src/pow.cpp).
  Der Pool nimmt beide unveraendert aus derselben Vorlage und verschiebt die Zeit nie.
- Nennt die Vorlage doch Pflichtausgaben (`coinbasetxn`, `minerfund`, `stakingrewards`), baut der Pool KEINEN Block: ein Block
  ohne sie waere ungueltig. Das ist ein Fehler "unsupported-coinbase-rule".
- Die Node verlangt mindestens einen Peer (Fehler -9). Im Initial Block Download kommt Fehler -10.
"""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field

from chtacommon.rpc import (RPC_CLIENT_IN_INITIAL_DOWNLOAD, RPC_CLIENT_NOT_CONNECTED, RpcClient,
                           RpcError, RpcWarmup)

from .coinbase import RequiredOutput
from .target import check_pow_bits, compact_to_target, target_hex

MIN_BLOCK_VERSION = 4  # BIP65 (Bitcoin-Familie)


class TemplateError(Exception):
    """Vorlage unbrauchbar. `code` ist ein stabiler, maschinenlesbarer Grund."""

    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code


class TemplateNotReady(Exception):
    """Node kann (noch) keine Vorlage liefern: Warmup, keine Peers oder IBD."""


@dataclass(frozen=True)
class TemplateTx:
    data: str   # komplette Transaktion als Hex
    txid: str   # Anzeigeformat (Big-Endian-Hex)
    wtxid: str
    fee: int
    weight: int
    sigops: int


@dataclass(frozen=True)
class BlockTemplate:
    version: int
    prev_hash: str          # Anzeigeformat
    height: int
    bits: int
    bits_hex: str
    target: int
    coinbase_value: int     # Satoshi (1 CHTA = 100.000.000), Subvention plus Gebuehren
    curtime: int
    mintime: int
    longpollid: str
    transactions: tuple[TemplateTx, ...]
    required_outputs: tuple[RequiredOutput, ...]
    template_id: str
    noncerange: str = "00000000ffffffff"
    sigoplimit: int | None = None
    sizelimit: int | None = None
    mutable: tuple[str, ...] = ()
    rules: tuple[str, ...] = ()
    warnings: tuple[str, ...] = field(default_factory=tuple)

    @property
    def target_hex(self) -> str:
        return target_hex(self.target)

    @property
    def total_fees(self) -> int:
        """Nur zur Anzeige (Teil von coinbase_value)."""
        return sum(t.fee for t in self.transactions)

    @property
    def miner_value(self) -> int:
        """Was nach Abzug der Pflichtausgaben an die Auszahladresse geht."""
        return self.coinbase_value - sum(o.min_value for o in self.required_outputs)


def _is_hex(s: object, nbytes: int | None = None) -> bool:
    if not isinstance(s, str) or len(s) % 2:
        return False
    try:
        raw = bytes.fromhex(s)
    except ValueError:
        return False
    return nbytes is None or len(raw) == nbytes


def _int(raw: dict, key: str, *, minimum: int | None = None) -> int:
    v = raw.get(key)
    if isinstance(v, bool) or not isinstance(v, int):
        raise TemplateError("bad-field", f"{key} missing or not an integer")
    if minimum is not None and v < minimum:
        raise TemplateError("bad-field", f"{key} below {minimum}")
    return v


def parse_required_outputs(raw: dict) -> list[RequiredOutput]:
    """Cheetahcoin hat keine Pflichtausgaben. Nennt die Vorlage welche, wird abgebrochen statt einen ungueltigen Block zu bauen."""
    for key in ("coinbasetxn", "minerfund", "stakingrewards"):
        if raw.get(key) not in (None, {}, []):
            raise TemplateError("unsupported-coinbase-rule",
                                f"the template names '{key}' (a coinbase requirement this pool does not know)")
    return []


def parse_template(raw: dict, *, pow_limit: int | None = None) -> BlockTemplate:
    if not isinstance(raw, dict):
        raise TemplateError("bad-template", "not an object")
    warnings: list[str] = []

    version = _int(raw, "version")
    if version < MIN_BLOCK_VERSION:
        raise TemplateError("bad-version", f"version {version} < {MIN_BLOCK_VERSION}; the node would reject the block")
    height = _int(raw, "height", minimum=1)
    coinbase_value = _int(raw, "coinbasevalue", minimum=1)
    curtime = _int(raw, "curtime", minimum=1)
    mintime = _int(raw, "mintime", minimum=1)
    if curtime < mintime:
        raise TemplateError("bad-time", "curtime below mintime")

    prev = raw.get("previousblockhash")
    if not _is_hex(prev, 32):
        raise TemplateError("bad-field", "previousblockhash must be 64 hex chars")

    bits_hex = raw.get("bits")
    if not isinstance(bits_hex, str) or len(bits_hex) != 8 or not _is_hex(bits_hex):
        raise TemplateError("bad-bits", "bits must be 8 hex chars")
    bits = int(bits_hex, 16)
    comp = compact_to_target(bits)
    if pow_limit is not None:
        ok, why = check_pow_bits(bits, pow_limit)
        if not ok:
            raise TemplateError("bad-bits", f"bits fail CheckProofOfWork preconditions ({why})")
    elif comp.negative or comp.overflow or comp.target == 0:
        raise TemplateError("bad-bits", "negative, zero or overflowing target")

    tgt = raw.get("target")
    if tgt is not None:
        if not _is_hex(tgt, 32):
            raise TemplateError("bad-field", "target must be 64 hex chars")
        if int(tgt, 16) != comp.target:
            raise TemplateError("target-bits-mismatch", "target does not equal SetCompact(bits)")

    if raw.get("noncerange", "00000000ffffffff") != "00000000ffffffff":
        raise TemplateError("bad-field", "unexpected noncerange")

    longpollid = raw.get("longpollid", "")
    if not isinstance(longpollid, str):
        raise TemplateError("bad-field", "longpollid must be a string")

    txs: list[TemplateTx] = []
    for i, t in enumerate(raw.get("transactions") or []):
        if not isinstance(t, dict) or not _is_hex(t.get("data")) or not _is_hex(t.get("txid"), 32):
            raise TemplateError("bad-tx", f"transaction {i} malformed")
        wtxid = t.get("hash", t["txid"])
        if not _is_hex(wtxid, 32):
            raise TemplateError("bad-tx", f"transaction {i} malformed")
        txs.append(TemplateTx(t["data"], t["txid"], wtxid, int(t.get("fee", 0)), int(t.get("weight", 0)),
                              int(t.get("sigops", 0))))

    if "default_witness_commitment" in raw or any(str(r).lstrip("!") == "segwit" for r in (raw.get("rules") or ())):
        raise TemplateError("unsupported-segwit", "the node reports an active SegWit rule; this pool builds pre-SegWit blocks only")

    required = parse_required_outputs(raw)
    if sum(o.min_value for o in required) >= coinbase_value:
        raise TemplateError("bad-required-output", "required outputs consume the whole coinbase value")

    tid = hashlib.sha256(
        f"{prev}|{bits_hex}|{version}|{coinbase_value}|{','.join(t.txid for t in txs)}|"
        f"{','.join(o.script.hex() + ':' + str(o.min_value) for o in required)}".encode()
    ).hexdigest()[:16]

    return BlockTemplate(
        version=version, prev_hash=prev, height=height, bits=bits, bits_hex=bits_hex, target=comp.target,
        coinbase_value=coinbase_value, curtime=curtime, mintime=mintime, longpollid=longpollid,
        transactions=tuple(txs), required_outputs=tuple(required), template_id=tid,
        sigoplimit=raw.get("sigoplimit"), sizelimit=raw.get("sizelimit"),
        mutable=tuple(raw.get("mutable") or ()), rules=tuple(raw.get("rules") or ()), warnings=tuple(warnings),
    )


def fetch_template(rpc: RpcClient, *, longpollid: str | None = None, timeout: float | None = None,
                   pow_limit: int | None = None) -> BlockTemplate:
    """Blockierend. Fuer asyncio: asyncio.to_thread(fetch_template, ...)."""
    req: dict = {}
    if longpollid:
        req["longpollid"] = longpollid
    try:
        raw = rpc.call("getblocktemplate", [req], timeout=timeout)
    except RpcWarmup as exc:
        raise TemplateNotReady(f"node warming up: {exc.message}") from None
    except RpcError as exc:
        if exc.code == RPC_CLIENT_NOT_CONNECTED:
            raise TemplateNotReady(f"node not connected: {exc.message}") from None
        if exc.code == RPC_CLIENT_IN_INITIAL_DOWNLOAD:
            raise TemplateNotReady(f"initial block download: {exc.message}") from None
        raise
    return parse_template(raw, pow_limit=pow_limit)


def interpret_bip22_result(result: object) -> tuple[bool, str]:
    """BIP22-Ergebnis von getblocktemplate(mode=proposal) oder submitblock.

    None = gueltig. String = Ablehnungsgrund bzw. Zwischenzustand. Nur None ist Erfolg;
    'duplicate', 'inconclusive*' und alle anderen Strings sind KEIN Erfolg.
    """
    if result is None:
        return True, "valid"
    if isinstance(result, str):
        return False, result
    return False, f"unexpected-result-type:{type(result).__name__}"


def propose_block(rpc: RpcClient, block_hex: str) -> tuple[bool, str]:
    """Prueft einen kompletten Block ohne PoW gegen den Tip (TestBlockValidity).

    Die Node liefert dabei auch 'duplicate*' und 'inconclusive-not-best-prevblk'.
    """
    result = rpc.call("getblocktemplate", [{"mode": "proposal", "data": block_hex}])
    return interpret_bip22_result(result)


def now() -> float:
    return time.time()
