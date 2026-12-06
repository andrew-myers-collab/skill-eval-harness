"""One-command demo: write samples, grade v1 and v2, compare them."""
import os
import tempfile

from skeval import report, sampledata
from skeval.compare import compare
from skeval.grade import grade, load_transcripts
from skeval.suite import load_json


def main():
    with tempfile.TemporaryDirectory() as tmp:
        sampledata.write(tmp)
        suite = load_json(os.path.join(tmp, "suite.json"))
        lines = load_transcripts(os.path.join(tmp, "transcripts.jsonl"))
    v1 = grade(suite, lines, "v1")
    v2 = grade(suite, lines, "v2")
    print(f"v1  {report.summary_line(v1)}")
    print(f"v2  {report.summary_line(v2)}")
    cmp = compare(v1, v2)
    for f in cmp["findings"]:
        print(report.compare_line(f))
    print(f"{report.compare_summary(cmp)} (exit {cmp['exit']})")


if __name__ == "__main__":
    main()
