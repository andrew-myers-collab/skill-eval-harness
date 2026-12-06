"""Command line: validate, grade, compare, sample-data."""
import argparse
import sys

from skeval import report, sampledata
from skeval.compare import compare, load_result
from skeval.grade import exit_code, grade, load_transcripts
from skeval.suite import InputError, has_error, load_json, validate

FORMATS = ("text", "json", "md")


def _parser():
    p = argparse.ArgumentParser(prog="skeval", description="Grade recorded skill answers. No model call.")
    sub = p.add_subparsers(dest="command", required=True)

    v = sub.add_parser("validate", help="check a suite file")
    v.add_argument("suite")
    v.add_argument("--format", choices=FORMATS, default="text")

    g = sub.add_parser("grade", help="grade the transcripts of one version")
    g.add_argument("--suite", required=True)
    g.add_argument("--transcripts", required=True)
    g.add_argument("--version", required=True)
    g.add_argument("--threshold", type=float)
    g.add_argument("--out")
    g.add_argument("--format", choices=FORMATS, default="text")

    c = sub.add_parser("compare", help="compare two result files")
    c.add_argument("old")
    c.add_argument("new")
    c.add_argument("--tolerance", type=float, default=0.0)
    c.add_argument("--format", choices=FORMATS, default="text")

    s = sub.add_parser("sample-data", help="write the synthetic sample set")
    s.add_argument("--out", required=True)
    return p


def _validate(a):
    try:
        data = load_json(a.suite)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    found = validate(data)
    print(report.render_validate(a.suite, found, a.format))
    return 1 if has_error(found) else 0


def _grade(a):
    try:
        data = load_json(a.suite)
        found = validate(data)
        if has_error(found):
            print(report.render_validate(a.suite, found, "text"), file=sys.stderr)
            return 2
        result = grade(data, load_transcripts(a.transcripts), a.version, a.threshold)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(report.to_json(result) + "\n")
    print(report.render_grade(result, a.format))
    return exit_code(result)


def _compare(a):
    try:
        cmp = compare(load_result(a.old), load_result(a.new), a.tolerance)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(report.render_compare(cmp, a.format))
    return cmp["exit"]


def _sample(a):
    for path in sampledata.write(a.out):
        print(f"wrote {path}")
    return 0


def main(argv=None):
    a = _parser().parse_args(argv)
    return {"validate": _validate, "grade": _grade, "compare": _compare,
            "sample-data": _sample}[a.command](a)
