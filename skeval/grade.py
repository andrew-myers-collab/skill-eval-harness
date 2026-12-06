"""Grade recorded transcripts of one skill version against a suite."""
import json

from skeval.match import score_run
from skeval.normalize import normalize
from skeval.suite import DEFAULT_REFUSALS, InputError, finding, natural_key, suite_hash

RESULT_SCHEMA = "skeval-result/1"
STATUSES = ("PASS", "FLAKY", "FAIL", "MISSING")


def load_transcripts(path):
    """Read a JSON Lines file. Raise InputError on a bad line."""
    lines = []
    try:
        with open(path, encoding="utf-8") as fh:
            raw = fh.read().splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError(f"{path}: {exc}") from exc
    for n, text in enumerate(raw, 1):
        if not text.strip():
            continue
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as exc:
            raise InputError(f"{path} line {n}: bad JSON ({exc})") from exc
        if not isinstance(obj, dict):
            raise InputError(f"{path} line {n}: line must be a JSON object")
        for key in ("question_id", "version", "answer"):
            if not isinstance(obj.get(key), str):
                raise InputError(f"{path} line {n}: '{key}' must be a string")
        lines.append(obj)
    return lines


def grade(suite, lines, version, threshold=None):
    """Return the result dict for one version. Raise InputError when the version has no line."""
    thr = threshold if threshold is not None else suite.get("threshold", 0.8)
    patterns = [normalize(p) for p in suite.get("refusal_patterns", DEFAULT_REFUSALS)]
    questions = {q["id"]: q for q in suite["questions"]}
    mine = [ln for ln in lines if ln["version"] == version]
    if not mine:
        raise InputError(f"version '{version}' not found in transcripts")

    findings, runs = [], {}
    for ln in mine:
        qid = ln["question_id"]
        if qid not in questions:
            findings.append(finding("SK010", "WARN", qid, "transcript line names an unknown question"))
            continue
        runs.setdefault(qid, []).append(ln)

    out, num, den = [], 0.0, 0.0
    for qid in sorted(questions, key=natural_key):
        q = questions[qid]
        weight = q.get("weight", 1)
        # Run number defaults to the line order within the question and version.
        rs = sorted(((ln.get("run", i + 1), ln) for i, ln in enumerate(runs.get(qid, []))),
                    key=lambda t: t[0])
        entry = {"id": qid, "runs": len(rs), "passed_runs": 0,
                 "missing_required": [], "forbidden_hits": []}
        if not rs:
            findings.append(finding("SK011", "ERROR", qid, "question has no transcript"))
            entry.update(status="MISSING", score=0.0)
        else:
            scores, missing, hits = [], set(), set()
            for run_no, ln in rs:
                if not ln["answer"].strip():
                    findings.append(finding("SK012", "WARN", qid, f"run {run_no}: empty answer"))
                r = score_run(q, ln["answer"], thr, patterns)
                if r["unexpected_refusal"]:
                    findings.append(finding("SK013", "WARN", qid, f"run {run_no}: unexpected refusal"))
                scores.append(r["score"])
                entry["passed_runs"] += r["passed"]
                missing.update(r["missing_required"])
                hits.update(r["forbidden_hits"])
            p = entry["passed_runs"]
            entry["status"] = "PASS" if p == len(rs) else ("FAIL" if p == 0 else "FLAKY")
            entry["score"] = round(sum(scores) / len(scores), 4)
            entry["missing_required"] = sorted(missing, key=natural_key)
            entry["forbidden_hits"] = sorted(hits, key=natural_key)
        out.append(entry)
        num += weight * entry["score"]
        den += weight

    return {"schema": RESULT_SCHEMA, "skill": suite["skill"], "version": version,
            "suite_sha256": suite_hash(suite), "threshold": thr,
            "suite_score": round(num / den, 4) if den else 0.0,
            "questions": out, "findings": findings}


def counts(result):
    c = {s: 0 for s in STATUSES}
    for q in result["questions"]:
        c[q["status"]] += 1
    return c


def exit_code(result):
    return 0 if all(q["status"] == "PASS" for q in result["questions"]) else 1
