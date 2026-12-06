import contextlib
import io
import json
import os
import tempfile
import unittest

from skeval import sampledata
from skeval.cli import main


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def keys_sorted(obj):
    if isinstance(obj, dict):
        return list(obj) == sorted(obj) and all(keys_sorted(v) for v in obj.values())
    if isinstance(obj, list):
        return all(keys_sorted(v) for v in obj)
    return True


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        sampledata.write(self.d)
        self.suite = os.path.join(self.d, "suite.json")
        self.tx = os.path.join(self.d, "transcripts.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def grade(self, *extra):
        return run(["grade", "--suite", self.suite, "--transcripts", self.tx, *extra])

    def test_grade_exit_0(self):
        path = os.path.join(self.d, "v1only.jsonl")
        with open(path, "w", encoding="utf-8") as fh:
            for ln in sampledata.transcripts():
                if ln["version"] == "v1" and ln["question_id"] != "Q007":
                    fh.write(json.dumps(ln) + "\n")
            fh.write(json.dumps({"question_id": "Q007", "version": "v1",
                                 "answer": "We send a prepaid label; defective items too."}) + "\n")
        code, out, _ = run(["grade", "--suite", self.suite, "--transcripts", path, "--version", "v1"])
        self.assertEqual(code, 0, out)
        self.assertTrue(out.strip().splitlines()[-1].startswith("suite score 1.0000  PASS 12"))

    def test_grade_exit_1(self):
        code, out, _ = self.grade("--version", "v2")
        self.assertEqual(code, 1)
        self.assertIn("Q004  FAIL   score 0.50  runs 0/2  missing F2 (required)", out)
        self.assertEqual(out.strip().splitlines()[-1],
                         "suite score 0.6346  PASS 6  FLAKY 3  FAIL 2  MISSING 1")

    def test_grade_exit_2(self):
        self.assertEqual(self.grade("--version", "v9")[0], 2)
        bad = os.path.join(self.d, "bad.jsonl")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write('{"question_id": "Q001", "version": "v1", "answer": "ok"}\n{not json\n')
        self.assertEqual(run(["grade", "--suite", self.suite, "--transcripts", bad,
                              "--version", "v1"])[0], 2)
        self.assertEqual(run(["grade", "--suite", os.path.join(self.d, "bad_suite.json"),
                              "--transcripts", self.tx, "--version", "v1"])[0], 2)

    def test_json_parses_and_keys_sorted(self):
        out_file = os.path.join(self.d, "r.json")
        code, out, _ = self.grade("--version", "v1", "--format", "json", "--out", out_file)
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertTrue(keys_sorted(data))
        with open(out_file, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), data)
        self.assertEqual(data["schema"], "skeval-result/1")

    def test_validate_and_compare_exit_codes(self):
        self.assertEqual(run(["validate", self.suite])[0], 0)
        self.assertEqual(run(["validate", os.path.join(self.d, "bad_suite.json")])[0], 1)
        self.assertEqual(run(["validate", self.tx])[0], 2)
        r1, r2 = os.path.join(self.d, "v1.json"), os.path.join(self.d, "v2.json")
        self.grade("--version", "v1", "--out", r1)
        self.grade("--version", "v2", "--out", r2)
        code, out, _ = run(["compare", r1, r2, "--format", "md"])
        self.assertEqual(code, 1)
        self.assertIn("| REG001 |", out)
        self.assertEqual(run(["compare", r1, self.suite])[0], 2)


if __name__ == "__main__":
    unittest.main()
