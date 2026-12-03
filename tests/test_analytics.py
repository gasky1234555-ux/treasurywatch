import json
import math
import pathlib
import subprocess
import unittest

from treasurywatch import analytics as A

ROOT = pathlib.Path(__file__).resolve().parent.parent


def ent(amount=1000, value=70_000, entry=100_000, mnav=0.8, total=None, coin="solana"):
    return {
        "id": "acme", "name": "Acme", "symbol": "ACME.US", "country": "US",
        "total_treasury_value_usd": total or value, "m_nav": mnav,
        "holdings": [{"coin_id": coin, "amount": amount, "current_value_usd": value,
                      "total_entry_value_usd": entry, "percentage_of_total_supply": 0.1,
                      "entity_value_usd_percentage": 100.0}],
    }


class Metrics(unittest.TestCase):
    def test_underwater_position(self):
        r = A.normalize(ent(), "solana")
        self.assertAlmostEqual(r["spot"], 70.0)
        self.assertAlmostEqual(r["avg_cost"], 100.0)
        self.assertAlmostEqual(r["pnl_pct"], -0.3)
        self.assertAlmostEqual(r["breakeven_rally"], 100 / 70 - 1)
        self.assertTrue(r["underwater"])
        self.assertEqual(r["buffer"], 0.0)

    def test_in_profit_has_buffer(self):
        r = A.normalize(ent(value=200_000), "solana")
        self.assertFalse(r["underwater"])
        self.assertAlmostEqual(r["buffer"], 0.5)
        self.assertEqual(r["breakeven_rally"], 0.0)

    def test_zero_or_null_entry_means_undisclosed(self):
        for e in (0.0, None):
            r = A.normalize(ent(entry=e), "solana")
            self.assertIsNone(r["avg_cost"])
            self.assertIsNone(r["underwater"])
            self.assertEqual(r["risk_parts"]["opacity"], 20.0)

    def test_missing_coin_or_empty_position(self):
        self.assertIsNone(A.normalize(ent(coin="bitcoin"), "solana"))
        self.assertIsNone(A.normalize(ent(amount=0), "solana"))

    def test_risk_bounds_and_monotonic(self):
        worse = A.normalize(ent(value=30_000, mnav=0.4), "solana")
        mild = A.normalize(ent(value=95_000, mnav=1.2), "solana")
        self.assertGreater(worse["risk_score"], mild["risk_score"])
        for r in (worse, mild):
            self.assertTrue(0 <= r["risk_score"] <= 100)
        self.assertEqual(worse["risk_tier"], "Critical")

    def test_no_negative_nav_blowup(self):
        r = A.normalize(ent(), "solana")
        s = A.shock(r, -1.0)  # -100%
        self.assertEqual(s["value_usd"], 0)
        self.assertEqual(s["pnl_pct"], -1.0)  # wiped out, no crash / NaN


class Shock(unittest.TestCase):
    def test_shock_up_crosses_breakeven(self):
        r = A.normalize(ent(), "solana")
        s = A.shock(r, 0.5)
        self.assertAlmostEqual(s["value_usd"], 105_000)
        self.assertFalse(s["underwater"])
        self.assertAlmostEqual(s["m_nav"], 0.8)  # mNAV deliberately held constant

    def test_mnav_not_invented_when_missing(self):
        r = A.normalize(ent(mnav=None), "solana")
        self.assertIsNone(A.shock(r, -0.5)["m_nav"])

    def test_cohort_counts(self):
        recs = [A.normalize(ent(), "solana"), A.normalize(ent(value=150_000), "solana"),
                A.normalize(ent(entry=None), "solana")]
        c = A.cohort(recs, 0.0)
        self.assertEqual((c["underwater_n"], c["disclosed_cost_n"], c["companies"]), (1, 2, 3))
        self.assertAlmostEqual(c["unrealized_pnl_usd"], 20_000)
        self.assertEqual(A.cohort(recs, -0.5)["underwater_n"], 2)

    def test_weighted_avg_cost(self):
        recs = [A.normalize(ent(amount=1000, entry=100_000), "solana"),
                A.normalize(ent(amount=3000, value=210_000, entry=150_000), "solana")]
        self.assertAlmostEqual(A.weighted_avg_cost(recs), 250_000 / 4000)


class Parity(unittest.TestCase):
    """The browser model (site/model.js) must match the Python model."""

    def test_js_matches_python(self):
        recs = [A.normalize(ent(), "solana"), A.normalize(ent(value=200_000, total=400_000, mnav=1.3), "solana"),
                A.normalize(ent(entry=None), "solana")]
        script = ("const TW=require('./site/model.js');const r=JSON.parse(process.argv[1]);"
                  "console.log(JSON.stringify([-0.7,-0.3,0,0.5,2].map(p=>TW.cohort(r,p))))")
        try:
            out = subprocess.run(["node", "-e", script, json.dumps(recs)], cwd=ROOT,
                                 capture_output=True, text=True, check=True).stdout
        except FileNotFoundError:
            self.skipTest("node not installed")
        for js, p in zip(json.loads(out), [-0.7, -0.3, 0, 0.5, 2]):
            py = A.cohort(recs, p)
            for k, v in py.items():
                if k == "mnav_known_n":
                    continue
                if v is None:
                    self.assertIsNone(js[k], k)
                else:
                    self.assertTrue(math.isclose(js[k], v, rel_tol=1e-9), (p, k, js[k], v))


class Snapshot(unittest.TestCase):
    def test_snapshot_sane_if_present(self):
        f = ROOT / "site" / "data" / "snapshot.json"
        if not f.exists():
            self.skipTest("run python -m treasurywatch.build first")
        s = json.loads(f.read_text())
        sol = s["assets"]["solana"]
        self.assertGreater(len(sol["records"]), 10)
        for r in sol["records"]:
            self.assertAlmostEqual(r["spot"], r["value_usd"] / r["amount"], places=6)
            if r["avg_cost"]:
                self.assertAlmostEqual(r["avg_cost"] * r["amount"], r["entry_usd"], delta=1)
            self.assertTrue(0 <= r["risk_score"] <= 100)


if __name__ == "__main__":
    unittest.main()
