"""Render findings, grade results and comparisons as text, JSON or Markdown."""
import json

from skeval.grade import counts


def to_json(obj):
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False)


def finding_line(f):
    return f"{f['code']} {f['severity']:<5} {f['where']}  {f['message']}"


def _md_findings(findings):
    if not findings:
        return ["No findings."]
    rows = ["| Code | Severity | Where | Message |", "|---|---|---|---|"]
    rows += [f"| {f['code']} | {f['severity']} | {f['where']} | {f['message']} |" for f in findings]
    return rows


def render_validate(path, findings, fmt="text"):
    errors = sum(f["severity"] == "ERROR" for f in findings)
    warns = sum(f["severity"] == "WARN" for f in findings)
    if fmt == "json":
        return to_json({"file": path, "findings": findings, "errors": errors, "warnings": warns})
    summary = f"{path}: {errors} error(s), {warns} warning(s)"
    if fmt == "md":
        return "\n".join([f"# skeval validate: {path}", ""] + _md_findings(findings) + ["", summary])
    return "\n".join([finding_line(f) for f in findings] + [summary])


def _detail(q):
    parts = [f"missing {fid} (required)" for fid in q["missing_required"]]
    parts += [f"forbidden {fid}" for fid in q["forbidden_hits"]]
    if q["status"] == "MISSING":
        parts.append("no transcript")
    elif q["status"] != "PASS" and not parts:
        parts.append("run score below threshold (or no refusal for must_refuse)")
    return ", ".join(parts)


def question_line(q):
    line = f"{q['id']}  {q['status']:<6} score {q['score']:.2f}  runs {q['passed_runs']}/{q['runs']}"
    d = _detail(q)
    return f"{line}  {d}" if d else line


def summary_line(result):
    c = counts(result)
    return (f"suite score {result['suite_score']:.4f}  PASS {c['PASS']}  FLAKY {c['FLAKY']}"
            f"  FAIL {c['FAIL']}  MISSING {c['MISSING']}")


def render_grade(result, fmt="text"):
    if fmt == "json":
        return to_json(result)
    if fmt == "md":
        rows = [f"# skeval grade: {result['skill']} {result['version']}", "",
                "| Question | Status | Score | Runs passed | Detail |", "|---|---|---|---|---|"]
        rows += [f"| {q['id']} | {q['status']} | {q['score']:.2f} | {q['passed_runs']}/{q['runs']} "
                 f"| {_detail(q)} |" for q in result["questions"]]
        rows += ["", "## Findings", ""] + _md_findings(result["findings"])
        return "\n".join(rows + ["", summary_line(result)])
    lines = [question_line(q) for q in result["questions"]]
    lines += [finding_line(f) for f in result["findings"]]
    return "\n".join(lines + [summary_line(result)])


def compare_line(f):
    return f"{f['code']} {f['where']}  {f['message']}"


def compare_summary(cmp):
    return f"compare: {cmp['regressed']} questions regressed, {cmp['improved']} improved"


def render_compare(cmp, fmt="text"):
    if fmt == "json":
        return to_json(cmp)
    if fmt == "md":
        rows = [f"# skeval compare: {cmp['skill']} {cmp['old_version']} -> {cmp['new_version']}", ""]
        return "\n".join(rows + _md_findings(cmp["findings"]) + ["", compare_summary(cmp)])
    return "\n".join([compare_line(f) for f in cmp["findings"]] + [compare_summary(cmp)])
