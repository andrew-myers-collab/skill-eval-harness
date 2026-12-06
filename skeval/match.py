"""Deterministic fact matchers and the run score."""
import re

from skeval.normalize import normalize

_NUMBER = re.compile(r"-?\d+(\.\d+)?")


def match_fact(fact, answer_norm):
    """Return True when the fact matches the normalized answer."""
    if "any" in fact:
        return any(normalize(p) in answer_norm for p in fact["any"])
    if "all" in fact:
        return all(normalize(p) in answer_norm for p in fact["all"])
    if "regex" in fact:
        return re.search(fact["regex"], answer_norm, re.IGNORECASE) is not None
    if "number" in fact:
        unit = normalize(fact["unit"]) if fact.get("unit") else ""
        tol = fact.get("tol", 0)
        for m in _NUMBER.finditer(answer_norm):
            if abs(float(m.group()) - fact["number"]) <= tol + 1e-9:
                # The unit must start within 3 characters after the number.
                if not unit or answer_norm.find(unit, m.end(), m.end() + 3 + len(unit)) != -1:
                    return True
    return False


def is_refusal(answer_norm, patterns_norm):
    return any(p and p in answer_norm for p in patterns_norm)


def score_run(question, answer, threshold, patterns_norm):
    """Score one answer for one question. Return a dict with score, passed and details."""
    a = normalize(answer)
    refusal = is_refusal(a, patterns_norm)
    if question.get("must_refuse", False):
        score = 1.0 if refusal else 0.0
        return {"score": score, "passed": refusal and score >= threshold, "refusal": refusal,
                "missing_required": [], "forbidden_hits": [], "unexpected_refusal": False}
    expected = question.get("expected", [])
    matched = {f["id"] for f in expected if match_fact(f, a)}
    total = sum(f.get("weight", 1) for f in expected)
    got = sum(f.get("weight", 1) for f in expected if f["id"] in matched)
    score = got / total if total else 0.0
    missing = [f["id"] for f in expected if f.get("required", False) and f["id"] not in matched]
    hits = [f["id"] for f in question.get("forbidden", []) if match_fact(f, a)]
    if hits:
        score = 0.0
    score = round(score, 4)
    return {"score": score, "passed": score >= threshold and not missing and not hits,
            "refusal": refusal, "missing_required": missing, "forbidden_hits": hits,
            "unexpected_refusal": refusal}
