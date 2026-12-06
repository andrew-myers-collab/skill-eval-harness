import unittest

from skeval.match import match_fact, score_run
from skeval.normalize import normalize
from tests.helpers import question

PATTERNS = ["i cannot"]


def m(fact, text):
    return match_fact(fact, normalize(text))


class MatchTest(unittest.TestCase):
    def test_any_hit_and_miss(self):
        fact = {"id": "F1", "any": ["30 days", "Thirty Days"]}
        self.assertTrue(m(fact, "You have THIRTY days."))
        self.assertFalse(m(fact, "You have two weeks."))

    def test_all_needs_every_phrase(self):
        fact = {"id": "F1", "all": ["receipt", "order number"]}
        self.assertTrue(m(fact, "Bring the receipt and the order number."))
        self.assertFalse(m(fact, "Bring the receipt."))

    def test_regex_case_insensitive(self):
        fact = {"id": "F1", "regex": r"\bSIZE\b"}
        self.assertTrue(m(fact, "Pick another Size."))
        self.assertFalse(m(fact, "Pick another sizer."))

    def test_number_within_tol(self):
        self.assertTrue(m({"id": "F1", "number": 30, "tol": 1}, "about 31 days"))
        self.assertTrue(m({"id": "F1", "number": 1000, "tol": 0}, "up to 1,000 units"))

    def test_number_outside_tol(self):
        self.assertFalse(m({"id": "F1", "number": 30, "tol": 1}, "about 32 days"))

    def test_unit_must_follow(self):
        fact = {"id": "F1", "number": 30, "unit": "days"}
        self.assertTrue(m(fact, "within 30 days"))
        self.assertTrue(m(fact, "within 30days"))
        self.assertFalse(m(fact, "days: 30"))

    def test_unit_too_far(self):
        fact = {"id": "F1", "number": 30, "unit": "days"}
        self.assertFalse(m(fact, "within 30 calendar days"))

    def test_forbidden_sets_zero(self):
        q = question(expected=[{"id": "F1", "any": ["30 days"]}],
                     forbidden=[{"id": "X1", "any": ["60 days"]}])
        r = score_run(q, "30 days, or 60 days for members", 0.8, PATTERNS)
        self.assertEqual(r["score"], 0.0)
        self.assertEqual(r["forbidden_hits"], ["X1"])
        self.assertFalse(r["passed"])

    def test_weights(self):
        q = question(expected=[{"id": "F1", "any": ["alpha"], "weight": 3},
                               {"id": "F2", "any": ["beta"], "weight": 1}])
        self.assertEqual(score_run(q, "alpha only", 0.8, PATTERNS)["score"], 0.75)
        self.assertEqual(score_run(q, "beta only", 0.8, PATTERNS)["score"], 0.25)
        q2 = question(expected=[{"id": "F1", "any": ["a1x"]}, {"id": "F2", "any": ["b2x"]},
                                {"id": "F3", "any": ["c3x"]}])
        self.assertEqual(score_run(q2, "a1x", 0.8, PATTERNS)["score"], 0.3333)


if __name__ == "__main__":
    unittest.main()
