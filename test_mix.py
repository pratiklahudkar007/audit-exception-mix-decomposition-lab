import unittest,json,csv,io
import numpy as np
from fastapi.testclient import TestClient
from app import app
from mix import decompose,generate,replay,benchmark,design
class MixTests(unittest.TestCase):
    def test_replay_deterministic(self):self.assertEqual(replay(33,"mix_reversal"),replay(33,"mix_reversal"))
    def test_exact_bridge(self):
        for scenario in ("mix_reversal","mix_only","control_deterioration"):
            for seed in (0,1,5):
                r=replay(seed,scenario);self.assertAlmostEqual(r["raw_delta"],r["mix_effect"]+r["rate_effect"])
    def test_row_rate_sum(self):
        r=replay(44,"mix_reversal");self.assertAlmostEqual(r["rate_effect"],sum(x["rate"] for x in r["rows"]))
    def test_row_mix_sum(self):
        r=replay(44,"mix_reversal");self.assertAlmostEqual(r["mix_effect"],sum(x["mix"] for x in r["rows"]))
    def test_reference_weights(self):
        for ref in ("baseline","pooled","equal"):
            r=replay(4,"mix_reversal",ref);self.assertAlmostEqual(sum(x["ref"] for x in r["rows"]),1)
            self.assertAlmostEqual(sum(x["standard"] for x in r["rows"]),r["standard_delta"])
    def test_reference_bridge_invariant(self):
        a=replay(2,"mix_reversal","baseline");b=replay(2,"mix_reversal","equal");self.assertEqual(a["mix_effect"],b["mix_effect"])
    def test_same_weights(self):
        r=replay(44,"control_deterioration");self.assertAlmostEqual(r["standard_delta"],r["raw_delta"]);self.assertEqual(r["mix_effect"],0)
    def test_no_rate_change(self):
        r=decompose([100]*4,[200,100,100,100],[1,2,5,20],[2,2,5,20]);self.assertAlmostEqual(r["rate_effect"],0)
    def test_hold_if_missing(self):
        r=replay(22,"missing_segment");self.assertEqual(r["status"],"HOLD");self.assertIsNone(r["standard_ci"]);self.assertIsNone(r["mix_effect"])
    def test_invalid_counts(self):
        for v in ([1,2,3],[-1,2,3,4],[1.2,2,3,4],[1,2,3,float("nan")]):
            with self.assertRaises(ValueError):decompose(v,[4]*4,[0]*4,[0]*4)
    def test_impossible_events(self):
        with self.assertRaises(ValueError):decompose([4]*4,[4]*4,[5]*4,[0]*4)
    def test_empty_period(self):
        with self.assertRaises(ValueError):decompose([0]*4,[4]*4,[0]*4,[0]*4)
    def test_bad_reference(self):
        with self.assertRaises(ValueError):replay(44,"mix_only","bad")
    def test_generator_totals(self):
        n0,n1,e0,e1=generate(34,"mix_reversal");self.assertEqual(int(n0.sum()+n1.sum()),20000);self.assertTrue((e0<=n0).all() and (e1<=n1).all())
    def test_reversal(self):
        r=replay(44,"mix_reversal");self.assertGreater(r["raw_delta"],0);self.assertLess(r["standard_delta"],0);self.assertTrue(r["reversal"])
    def test_ci_order(self):
        r=replay(44,"mix_reversal");self.assertLessEqual(*r["standard_ci"])
    def test_benchmark_reproduction(self):
        with open("benchmark.json") as f:self.assertEqual(json.load(f),benchmark())
    def test_api(self):
        c=TestClient(app);self.assertEqual(c.get("/api/review").status_code,200);self.assertEqual(c.get("/api/review?scenario=missing_segment").json()["status"],"HOLD")
    def test_invalid_api(self):
        c=TestClient(app)
        for q in ("seed=-1","scenario=bad","reference=bad"):self.assertEqual(c.get("/api/review?"+q).status_code,422)
    def test_csv(self):
        c=TestClient(app);rows=list(csv.DictReader(io.StringIO(c.get("/api/evidence.csv?scenario=missing_segment").text)));self.assertEqual(len(rows),4);self.assertEqual(rows[-1]["r1"],"")
    def test_static(self):
        c=TestClient(app)
        for url in ("/","/style.css","/ui.js","/api/benchmark"):self.assertEqual(c.get(url).status_code,200)
if __name__=="__main__":unittest.main()
