import copy
import unittest

from skeval.compare import compare


def result(qs, suite_score=None, skill="demo-skill", sha="abc", version="v1"):
    questions = [{"id": i, "status": st, "score": sc, "runs": 2, "passed_runs": 0,
                  "missing_required": [], "forbidden_hits": []} for i, st, sc in qs]
    if suite_score is None:
        suite_score = round(sum(q["score"] for q in questions) / len(questions), 4)
    return {"schema": "skeval-result/1", "skill": skill, "version": version, "suite_sha256": sha,
            "threshold": 0.8, "suite_score": suite_score, "questions": questions, "findings": []}


def codes(cmp):
    return [(f["code"], f["where"]) for f in cmp["findings"]]


class CompareTest(unittest.TestCase):
    def test_reg001(self):
        c = compare(result([("Q1", "PASS", 1.0)], 1.0), result([("Q1", "MISSING", 0.0)], 1.0))
        self.assertIn(("REG001", "Q1"), codes(c))
        self.assertEqual(c["exit"], 1)
        self.assertEqual(c["findings"][0]["message"], "PASS -> MISSING")

    def test_reg002_with_tolerance(self):
        old = result([("Q1", "PASS", 1.0)], 1.0)
        new = result([("Q1", "PASS", 0.9)], 1.0)
        self.assertEqual(codes(compare(old, new, 0.0)), [("REG002", "Q1")])
        self.assertEqual(codes(compare(old, new, 0.1)), [])
        self.assertEqual(compare(old, new, 0.1)["exit"], 0)

    def test_reg003(self):
        old = result([("Q1", "PASS", 1.0)], 0.9)
        new = result([("Q1", "PASS", 1.0)], 0.8)
        self.assertEqual(codes(compare(old, new)), [("REG003", "suite")])
        self.assertEqual(codes(compare(old, new, 0.2)), [])

    def test_imp001(self):
        c = compare(result([("Q1", "FLAKY", 0.5)]), result([("Q1", "PASS", 1.0)]))
        self.assertEqual(codes(c), [("IMP001", "Q1")])
        self.assertEqual(c["exit"], 0)
        self.assertEqual(c["improved"], 1)

    def test_cmp010_with_added_question(self):
        old = result([("Q1", "PASS", 1.0)], 1.0)
        new = result([("Q1", "PASS", 1.0), ("Q2", "FAIL", 0.0)], 1.0, sha="def")
        c = compare(old, new)
        self.assertEqual(codes(c), [("CMP010", "suite")])
        self.assertIn("added: Q2", c["findings"][0]["message"])
        self.assertIn("shared question IDs only", c["findings"][0]["message"])
        self.assertEqual(c["exit"], 0)

    def test_cmp011_exits_2(self):
        c = compare(result([("Q1", "PASS", 1.0)]), result([("Q1", "PASS", 1.0)], skill="other"))
        self.assertEqual(codes(c), [("CMP011", "suite")])
        self.assertEqual(c["exit"], 2)

    def test_same_files_exit_0(self):
        r = result([("Q1", "PASS", 1.0), ("Q2", "FLAKY", 0.5)])
        c = compare(r, copy.deepcopy(r))
        self.assertEqual(c["findings"], [])
        self.assertEqual(c["exit"], 0)


if __name__ == "__main__":
    unittest.main()
