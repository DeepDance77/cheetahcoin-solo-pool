import unittest

from fake_node import FakeNode, FakeRpcError, PASSWORD, USER
from gbt_fixture import PREV_A, PREV_B, gbt
from chtacommon.rpc import RpcClient, RpcError
from chtapool.target import POW_LIMIT
from chtapool.template import (TemplateError, TemplateNotReady, fetch_template, interpret_bip22_result,
                              parse_template, propose_block)


def code_of(fn):
    with unittest.TestCase().assertRaises(TemplateError) as ctx:
        fn()
    return ctx.exception.code


class ParseTest(unittest.TestCase):
    def test_valid_template(self):
        t = parse_template(gbt(txs=(1, 2)), pow_limit=POW_LIMIT["main"])
        self.assertEqual((t.version, t.height, t.bits_hex), (536870912, 1000, "1d00ffff"))
        self.assertEqual(t.target_hex, "00000000ffff" + "0" * 52)
        self.assertEqual(t.prev_hash, PREV_A)
        self.assertEqual(len(t.transactions), 2)
        self.assertEqual(t.warnings, ())

    def test_no_required_outputs_all_value_goes_to_the_miner(self):
        t = parse_template(gbt())
        self.assertEqual(t.required_outputs, ())
        self.assertEqual(t.warnings, ())
        self.assertEqual(t.miner_value, t.coinbase_value)

    def test_template_with_unknown_coinbase_requirements_is_refused(self):
        """Nennt eine kuenftige Node Pflichtausgaben, darf der Pool keinen (ungueltigen) Block ohne sie bauen."""
        self.assertEqual(code_of(lambda: parse_template(gbt(required="coinbasetxn"))), "unsupported-coinbase-rule")
        for key in ("minerfund", "stakingrewards"):
            self.assertEqual(code_of(lambda: parse_template(gbt(**{key: {"script": "00", "amount": 1}}))), "unsupported-coinbase-rule")

    def test_segwit_templates_are_refused(self):
        """Wird SegWit auf dem Netz aktiv, braeuchte die Coinbase eine Witness-Verpflichtung; der Pool baut dann keinen Block."""
        self.assertEqual(code_of(lambda: parse_template(gbt(default_witness_commitment="6a24aa21a9ed" + "00" * 32))), "unsupported-segwit")
        self.assertEqual(code_of(lambda: parse_template(gbt(rules=["csv", "!segwit"]))), "unsupported-segwit")
        self.assertEqual(code_of(lambda: parse_template(gbt(rules=["segwit"]))), "unsupported-segwit")
        self.assertEqual(parse_template(gbt(rules=["csv"])).rules, ("csv",))

    def test_cheetah_and_spike_bits_are_accepted_with_the_cheetah_limit(self):
        for bits in ("1e01f3ff", "1836f9bf"):
            t = parse_template(gbt(bits=bits), pow_limit=POW_LIMIT["main"])
            self.assertEqual(t.bits_hex, bits)

    def test_fees_are_part_of_coinbase_value(self):
        t = parse_template(gbt(txs=(1, 2, 3), coinbasevalue=1_000_000_000_300), pow_limit=POW_LIMIT["main"])
        self.assertEqual(t.total_fees, 300)
        self.assertEqual(t.coinbase_value, 1_000_000_000_300)

    def test_rejects_old_version(self):
        self.assertEqual(code_of(lambda: parse_template(gbt(version=3))), "bad-version")

    def test_rejects_target_bits_mismatch(self):
        bad = gbt(target="00000000fffe" + "0" * 52)
        self.assertEqual(code_of(lambda: parse_template(bad)), "target-bits-mismatch")

    def test_target_may_be_missing(self):
        d = gbt()
        del d["target"]
        self.assertEqual(parse_template(d).target_hex, "00000000ffff" + "0" * 52)

    def test_rejects_bad_bits(self):
        for bits in ("1d00ff", "zzzzzzzz", "1d00ffff00"):
            d = gbt()
            d["bits"] = bits
            self.assertEqual(code_of(lambda d=d: parse_template(d)), "bad-bits", bits)

    def test_rejects_bits_above_powlimit_for_chain(self):
        # 0x20123456 ist fuer Mainnet ueber powLimit, fuer Regtest erlaubt
        self.assertEqual(code_of(lambda: parse_template(gbt(bits="20123456"), pow_limit=POW_LIMIT["main"])), "bad-bits")
        parse_template(gbt(bits="20123456"), pow_limit=POW_LIMIT["regtest"])

    def test_rejects_malformed_fields(self):
        cases = [
            gbt(previousblockhash="zz" * 32),
            gbt(previousblockhash="11" * 31),
            gbt(target="00"),
            gbt(coinbasevalue=0),
            gbt(height=0),
            gbt(curtime=10, mintime=20),
            gbt(noncerange="0000ffff"),
        ]
        for d in cases:
            with self.assertRaises(TemplateError):
                parse_template(d)

    def test_rejects_malformed_transaction(self):
        d = gbt(txs=(1,))
        d["transactions"][0]["txid"] = "abcd"
        self.assertEqual(code_of(lambda: parse_template(d)), "bad-tx")

    def test_template_id_depends_on_content_not_time(self):
        a = parse_template(gbt(txs=(1,)))
        b = parse_template(gbt(txs=(1,), curtime=1_700_000_100))
        c = parse_template(gbt(txs=(1, 2)))
        d = parse_template(gbt(txs=(1,), coinbasevalue=312_000_000))
        e = parse_template(gbt(txs=(1,), prev=PREV_B))
        self.assertEqual(a.template_id, b.template_id)
        self.assertNotEqual(len({a.template_id, c.template_id, d.template_id, e.template_id}), 1)
        self.assertEqual(len({a.template_id, c.template_id, d.template_id, e.template_id}), 4)

    def test_not_an_object(self):
        self.assertEqual(code_of(lambda: parse_template([])), "bad-template")


class FetchTest(unittest.TestCase):
    def client(self, fake):
        return RpcClient(fake.url, USER, PASSWORD, timeout=3)

    def test_sends_no_rules_and_longpollid(self):
        with FakeNode() as fake:
            fake.handlers["getblocktemplate"] = lambda p: gbt()
            fetch_template(self.client(fake))
            self.assertEqual(fake.calls[-1][1], [{}])
            fetch_template(self.client(fake), longpollid="abc")
            self.assertEqual(fake.calls[-1][1], [{"longpollid": "abc"}])

    def test_not_connected_and_ibd_are_not_ready(self):
        with FakeNode() as fake:
            for code in (-9, -10, -28):
                def boom(_p, code=code):
                    raise FakeRpcError(code, "x")
                fake.handlers["getblocktemplate"] = boom
                with self.assertRaises(TemplateNotReady):
                    fetch_template(self.client(fake))

    def test_other_errors_propagate(self):
        with FakeNode() as fake:
            def boom(_p):
                raise FakeRpcError(-8, "bad")
            fake.handlers["getblocktemplate"] = boom
            with self.assertRaises(RpcError):
                fetch_template(self.client(fake))


class Bip22Test(unittest.TestCase):
    def test_only_null_is_success(self):
        self.assertEqual(interpret_bip22_result(None), (True, "valid"))
        for r in ("duplicate", "inconclusive", "inconclusive-not-best-prevblk", "duplicate-inconclusive",
                  "high-hash", "bad-cb-amount"):
            self.assertEqual(interpret_bip22_result(r), (False, r))
        self.assertFalse(interpret_bip22_result({"a": 1})[0])
        self.assertFalse(interpret_bip22_result(True)[0])

    def test_propose_block_request_shape(self):
        with FakeNode() as fake:
            fake.handlers["getblocktemplate"] = lambda p: "bad-cb-amount"
            ok, why = propose_block(RpcClient(fake.url, USER, PASSWORD, timeout=3), "00ff")
            self.assertEqual((ok, why), (False, "bad-cb-amount"))
            self.assertEqual(fake.calls[-1][1], [{"mode": "proposal", "data": "00ff"}])


if __name__ == "__main__":
    unittest.main()
