import os
import tempfile
import unittest

from skeval import sampledata
from skeval.compare import compare
from skeval.grade import counts, grade

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Planted findings from spec section 7 (also listed in README.md).
PLANTED_REG001 = ["Q003", "Q004", "Q005", "Q009", "Q011", "Q012"]
PLANTED_IMP001 = ["Q007"]


def read_all(d):
    out = {}
    for name in sorted(os.listdir(d)):
        with open(os.path.join(d, name), "rb") as fh:
            out[name] = fh.read()
    return out


class SamplesTest(unittest.TestCase):
    def test_generator_runs_identical(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            sampledata.write(a)
            sampledata.write(b)
            self.assertEqual(read_all(a), read_all(b))
            self.assertEqual(sorted(read_all(a)), ["bad_suite.json", "suite.json", "transcripts.jsonl"])

    def test_committed_samples_match_generator(self):
        d = os.path.join(ROOT, "sample_data")
        for name, text in sampledata.files().items():
            with open(os.path.join(d, name), encoding="utf-8") as fh:
                self.assertEqual(fh.read().replace("\r\n", "\n"), text, name)

    def test_planted(self):
        s, lines = sampledata.suite(), sampledata.transcripts()
        self.assertEqual([q["id"] for q in s["questions"]], [f"Q{i:03d}" for i in range(1, 13)])
        self.assertTrue(s["questions"][11]["must_refuse"])
        v1, v2 = grade(s, lines, "v1"), grade(s, lines, "v2")
        self.assertEqual(counts(v1), {"PASS": 11, "FLAKY": 1, "FAIL": 0, "MISSING": 0})
        self.assertEqual([q["id"] for q in v1["questions"] if q["status"] == "FLAKY"], ["Q007"])
        self.assertEqual([(f["code"], f["where"]) for f in v1["findings"]], [("SK010", "Q099")])
        self.assertEqual(counts(v2), {"PASS": 6, "FLAKY": 3, "FAIL": 2, "MISSING": 1})
        st = {q["id"]: q["status"] for q in v2["questions"]}
        self.assertEqual(st["Q004"], "FAIL")
        self.assertEqual(st["Q012"], "FAIL")
        self.assertEqual(st["Q003"], "MISSING")
        self.assertEqual([k for k, v in st.items() if v == "FLAKY"], ["Q005", "Q009", "Q011"])
        q4 = next(q for q in v2["questions"] if q["id"] == "Q004")
        self.assertEqual(q4["missing_required"], ["F2"])
        q11 = next(q for q in v2["questions"] if q["id"] == "Q011")
        self.assertEqual(q11["forbidden_hits"], ["X1"])
        self.assertEqual([(f["code"], f["where"]) for f in v2["findings"]],
                         [("SK011", "Q003"), ("SK012", "Q005")])

        c = compare(v1, v2)
        by_code = {}
        for f in c["findings"]:
            by_code.setdefault(f["code"], []).append(f["where"])
        # Every regressed question also loses score, so REG002 fires for the same set.
        self.assertEqual(by_code, {"REG001": PLANTED_REG001, "REG002": PLANTED_REG001,
                                   "REG003": ["suite"], "IMP001": PLANTED_IMP001})
        self.assertEqual((c["regressed"], c["improved"], c["exit"]), (6, 1, 1))


if __name__ == "__main__":
    unittest.main()
