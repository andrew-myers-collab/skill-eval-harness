import copy
import json
import unittest

from skeval import sampledata
from skeval.suite import suite_hash, validate


def bad_part(index):
    """Return a suite that holds only one question of bad_suite.json."""
    s = sampledata.bad_suite()
    s["questions"] = [s["questions"][index]]
    return s


def codes(s):
    return [f["code"] for f in validate(s)]


class SuiteTest(unittest.TestCase):
    def test_sk001(self):
        s = sampledata.suite()
        s["schema"] = "other/9"
        self.assertIn("SK001", codes(s))
        self.assertIn("SK001", codes({"schema": "skeval-suite/1", "skill": "x", "questions": []}))
        s = sampledata.suite()
        s["questions"][0]["weight"] = "heavy"
        self.assertEqual(codes(s), ["SK001"])

    def test_sk002(self):
        self.assertEqual(codes(bad_part(0)), ["SK002"])
        s = sampledata.suite()
        s["questions"].append(copy.deepcopy(s["questions"][0]))
        self.assertEqual(codes(s), ["SK002"])

    def test_sk003(self):
        self.assertEqual(codes(bad_part(1)), ["SK003"])

    def test_sk004(self):
        self.assertEqual(codes(bad_part(2)), ["SK004"])
        s = sampledata.suite()
        s["questions"][0]["expected"].append({"id": "F9", "any": ["a b c"], "regex": "x"})
        s["questions"][0]["expected"].append({"id": "F8", "required": True})
        self.assertEqual(codes(s), ["SK004", "SK004"])

    def test_sk005_and_sk006(self):
        self.assertEqual(codes(bad_part(3)), ["SK005"])
        self.assertEqual(codes(bad_part(4)), ["SK006"])
        self.assertEqual(sorted(codes(sampledata.bad_suite())),
                         ["SK002", "SK003", "SK004", "SK005", "SK006"])

    def test_clean_suite_has_none(self):
        self.assertEqual(validate(sampledata.suite()), [])

    def test_hash_stable_under_key_order(self):
        s = sampledata.suite()
        flipped = json.loads(json.dumps(s, sort_keys=True))
        flipped["questions"] = [dict(reversed(list(q.items()))) for q in flipped["questions"]]
        self.assertEqual(suite_hash(s), suite_hash(flipped))
        flipped["questions"][0]["prompt"] += "!"
        self.assertNotEqual(suite_hash(s), suite_hash(flipped))


if __name__ == "__main__":
    unittest.main()
