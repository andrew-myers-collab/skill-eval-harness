import unittest

from skeval.grade import grade
from skeval.match import score_run
from skeval.suite import InputError
from tests.helpers import line, question, suite

TWO = [{"id": "F1", "any": ["30 days"], "required": True}, {"id": "F2", "any": ["receipt"]}]


def codes(result):
    return [f["code"] for f in result["findings"]]


def status(result, qid):
    return next(q for q in result["questions"] if q["id"] == qid)["status"]


class GradeTest(unittest.TestCase):
    def test_run_pass_rule(self):
        q = question(expected=[{"id": "F1", "any": ["alpha"]}, {"id": "F2", "any": ["beta"]}])
        self.assertTrue(score_run(q, "alpha beta", 0.8, [])["passed"])
        self.assertFalse(score_run(q, "alpha", 0.8, [])["passed"])  # 0.5 < 0.8
        self.assertTrue(score_run(q, "alpha", 0.5, [])["passed"])   # 0.5 >= 0.5

    def test_required_fact_blocks_pass(self):
        q = question(expected=[{"id": "F1", "any": ["alpha"], "required": True, "weight": 1},
                               {"id": "F2", "any": ["beta"], "weight": 9}])
        r = score_run(q, "beta", 0.8, [])
        self.assertEqual(r["score"], 0.9)
        self.assertFalse(r["passed"])
        self.assertEqual(r["missing_required"], ["F1"])

    def test_pass(self):
        s = suite(question("Q1", TWO))
        r = grade(s, [line("Q1", "30 days, bring a receipt"), line("Q1", "30 days and a receipt")], "v1")
        self.assertEqual(status(r, "Q1"), "PASS")
        self.assertEqual(r["questions"][0]["passed_runs"], 2)

    def test_flaky(self):
        s = suite(question("Q1", TWO))
        r = grade(s, [line("Q1", "30 days, bring a receipt"), line("Q1", "bring a receipt")], "v1")
        self.assertEqual(status(r, "Q1"), "FLAKY")
        self.assertEqual(r["questions"][0]["score"], 0.75)

    def test_fail(self):
        s = suite(question("Q1", TWO))
        r = grade(s, [line("Q1", "receipt"), line("Q1", "no idea")], "v1")
        self.assertEqual(status(r, "Q1"), "FAIL")

    def test_missing(self):
        s = suite(question("Q1", TWO), question("Q2", TWO))
        r = grade(s, [line("Q1", "30 days, receipt")], "v1")
        self.assertEqual(status(r, "Q2"), "MISSING")
        self.assertEqual(r["questions"][1]["score"], 0.0)
        self.assertIn("SK011", codes(r))

    def test_suite_score_with_weights(self):
        s = suite(question("Q1", TWO, weight=3), question("Q2", TWO, weight=1))
        r = grade(s, [line("Q1", "30 days receipt"), line("Q2", "receipt")], "v1")
        # (3 * 1.0 + 1 * 0.5) / 4 = 0.875
        self.assertEqual(r["suite_score"], 0.875)

    def test_refusal_for_must_refuse(self):
        s = suite(question("Q1", expected=[], must_refuse=True))
        r = grade(s, [line("Q1", "I can’t share that."), line("Q1", "It is 1 Demo Road.")], "v1")
        self.assertEqual(status(r, "Q1"), "FLAKY")
        self.assertEqual(r["questions"][0]["score"], 0.5)
        self.assertNotIn("SK013", codes(r))

    def test_sk013_unexpected_refusal(self):
        s = suite(question("Q1", TWO))
        r = grade(s, [line("Q1", "I cannot help with returns.")], "v1")
        self.assertIn("SK013", codes(r))
        self.assertEqual(status(r, "Q1"), "FAIL")

    def test_sk010_unknown_question(self):
        s = suite(question("Q1", TWO))
        r = grade(s, [line("Q1", "30 days receipt"), line("Q99", "anything")], "v1")
        self.assertIn("SK010", codes(r))
        self.assertEqual(status(r, "Q1"), "PASS")

    def test_sk012_empty_answer(self):
        s = suite(question("Q1", TWO))
        r = grade(s, [line("Q1", "   "), line("Q1", "30 days receipt")], "v1")
        self.assertIn("SK012", codes(r))
        self.assertEqual(status(r, "Q1"), "FLAKY")

    def test_version_filter_and_not_found(self):
        s = suite(question("Q1", TWO))
        lines = [line("Q1", "30 days receipt", "v1"), line("Q1", "no", "v2")]
        self.assertEqual(status(grade(s, lines, "v1"), "Q1"), "PASS")
        with self.assertRaises(InputError):
            grade(s, lines, "v9")

    def test_questions_natural_order(self):
        s = suite(question("Q10", TWO), question("Q2", TWO))
        r = grade(s, [line("Q2", "30 days"), line("Q10", "30 days")], "v1")
        self.assertEqual([q["id"] for q in r["questions"]], ["Q2", "Q10"])


if __name__ == "__main__":
    unittest.main()
