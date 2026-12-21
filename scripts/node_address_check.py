#!/usr/bin/env python3
"""Vergleicht die Adress-Pruefung des Pools mit der ECHTEN Cheetahcoin-Node (`validateaddress`, Mainnet-Modus, offline).

Die Parameter im Pool (Versionsbyte 28 fuer 'C...', 5 fuer '3...') stammen aus dem gelesenen Quellcode (src/chainparams.cpp, v2.5.0).
Dieses Skript fragt die gebaute Node, ob sie dieselben Adressen als gueltig ansieht und dasselbe Auszahlscript ergibt. Es werden nur
Zufallsadressen ohne Schluessel verwendet. Starte die Node vorher OFFLINE im Mainnet-Modus, z. B.
    cheetahcoind -datadir=/tmp/m -rpcuser=u -rpcpassword=p -rpcport=19021 -port=19022 -connect=0 -listen=0 -dnsseed=0
    python scripts/node_address_check.py --rpc-url http://127.0.0.1:19021/ --rpc-user u --rpc-password p
Rueckgabewert 0 nur, wenn alles uebereinstimmt."""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ("common", "stratum", "tests"):
    sys.path.insert(0, os.path.join(ROOT, p))

from chtacommon.rpc import RpcClient, RpcError          # noqa: E402
from chtapool.address import AddressError, decode_address  # noqa: E402
from test_address import b58encode        # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rpc-url", required=True)
    ap.add_argument("--rpc-user", required=True)
    ap.add_argument("--rpc-password", required=True)
    a = ap.parse_args(argv)
    rpc = RpcClient(a.rpc_url, a.rpc_user, a.rpc_password, timeout=30.0)
    chain = rpc.call("getblockchaininfo")["chain"]
    if chain != "main":
        print("FEHLER: erwartet wird die Node im Mainnet-Modus (chain=main), gefunden:", chain)
        return 2
    h20, h32 = os.urandom(20), os.urandom(32)
    # (Name, Adresse, soll die Node sie akzeptieren?, soll der Pool sie akzeptieren?)
    cases = [
        ("P2PKH 'C...' (Version 28)", b58encode(28, h20), True, True),
        ("P2SH '3...' (Version 5)", b58encode(5, h20), True, True),
        ("Bitcoin-Stil '1...' (Version 0)", b58encode(0, h20), False, False),
        ("Testnet-Stil (Version 88)", b58encode(88, h20), False, False),
        ("Testnet-Skript (Version 196)", b58encode(196, h20), False, False),
        ("Litecoin-Stil 'L...' (Version 48)", b58encode(48, h20), False, False),
        ("DigiByte-Stil 'D...' (Version 30)", b58encode(30, h20), False, False),
    ]
    bad = 0
    for name, addr, node_ok, pool_ok in cases:
        info = rpc.call("validateaddress", [addr])
        node_says = bool(info.get("isvalid"))
        try:
            t = decode_address(addr, "main")
            pool_says, pool_script = True, t.script_hex
        except AddressError:
            pool_says, pool_script = False, None
        script_ok = True
        if node_says and pool_says:
            script_ok = info.get("scriptPubKey") == pool_script
        ok = node_says == node_ok and pool_says == pool_ok and script_ok
        bad += 0 if ok else 1
        print(f"{'OK    ' if ok else 'FEHLER'} {name:38s} Node={node_says!s:5} Pool={pool_says!s:5} Script gleich={script_ok}  {addr}")
    print("ALLES UEBEREINSTIMMEND" if not bad else f"{bad} ABWEICHUNG(EN)")
    return 0 if not bad else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RpcError as e:
        print("RPC-Fehler:", e)
        sys.exit(2)
