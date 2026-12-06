"""Load and validate a question set (suite)."""
import hashlib
import json
import re

from skeval.normalize import normalize

SCHEMA = "skeval-suite/1"
DEFAULT_REFUSALS = ["i cannot", "i can't", "i am not able to", "outside what i can"]
MATCHERS = ("any", "all", "regex", "number")
SEVERITY = {"SK001": "ERROR", "SK002": "ERROR", "SK003": "ERROR", "SK004": "ERROR",
            "SK005": "WARN", "SK006": "WARN"}


class InputError(Exception):
    """A file is not readable, not JSON, or not usable."""


def finding(code, severity, where, message):
    return {"code": code, "severity": severity, "where": where, "message": message}


def natural_key(s):
    """Sort key that puts Q2 before Q10."""
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", str(s))]


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InputError(f"{path}: {exc}") from exc


def suite_hash(suite):
    text = json.dumps(suite["questions"], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _phrases(fact):
    out = []
    for key in ("any", "all"):
        if isinstance(fact.get(key), list):
            out += [p for p in fact[key] if isinstance(p, str)]
    return out


def _check_fact(fact, where, add):
    if not isinstance(fact, dict):
        add("SK001", where, "fact must be an object")
        return
    if not isinstance(fact.get("id"), str):
        add("SK001", where, "fact id must be a string")
    fid = fact.get("id", "?")
    present = [m for m in MATCHERS if m in fact]
    if len(present) != 1:
        add("SK004", where, f"fact {fid} has {len(present)} matchers; it needs exactly one")
    for key in ("any", "all"):
        if key in fact:
            v = fact[key]
            if not isinstance(v, list) or not v or not all(isinstance(p, str) for p in v):
                add("SK001", where, f"fact {fid}: '{key}' must be a non-empty list of strings")
    if "regex" in fact:
        if not isinstance(fact["regex"], str):
            add("SK001", where, f"fact {fid}: 'regex' must be a string")
        else:
            try:
                re.compile(fact["regex"])
            except re.error as exc:
                add("SK004", where, f"fact {fid}: regex does not compile ({exc})")
    if "number" in fact and not _num(fact["number"]):
        add("SK001", where, f"fact {fid}: 'number' must be a number")
    if "tol" in fact and not (_num(fact["tol"]) and fact["tol"] >= 0):
        add("SK001", where, f"fact {fid}: 'tol' must be a number >= 0")
    if "unit" in fact and not isinstance(fact["unit"], str):
        add("SK001", where, f"fact {fid}: 'unit' must be a string")
    if "required" in fact and not isinstance(fact["required"], bool):
        add("SK001", where, f"fact {fid}: 'required' must be true or false")
    if "weight" in fact and not (_num(fact["weight"]) and fact["weight"] > 0):
        add("SK001", where, f"fact {fid}: 'weight' must be a number > 0")
    for p in _phrases(fact):
        if len(normalize(p)) < 3:
            add("SK005", where, f"fact {fid}: phrase '{p}' is shorter than 3 characters")


def validate(suite):
    """Return a list of findings for a loaded suite."""
    found = []

    def add(code, where, message):
        found.append(finding(code, SEVERITY[code], where, message))

    if not isinstance(suite, dict):
        add("SK001", "suite", "top level must be an object")
        return found
    if suite.get("schema") != SCHEMA:
        add("SK001", "suite", f"schema must be '{SCHEMA}'")
    if not isinstance(suite.get("skill"), str):
        add("SK001", "suite", "'skill' must be a string")
    if "threshold" in suite and not _num(suite["threshold"]):
        add("SK001", "suite", "'threshold' must be a number")
    rp = suite.get("refusal_patterns", DEFAULT_REFUSALS)
    if not isinstance(rp, list) or not all(isinstance(p, str) for p in rp):
        add("SK001", "suite", "'refusal_patterns' must be a list of strings")
    questions = suite.get("questions")
    if not isinstance(questions, list) or not questions:
        add("SK001", "suite", "'questions' is missing or empty")
        return found

    seen = set()
    for i, q in enumerate(questions):
        if not isinstance(q, dict):
            add("SK001", f"questions[{i}]", "question must be an object")
            continue
        qid = q.get("id")
        where = qid if isinstance(qid, str) else f"questions[{i}]"
        if not isinstance(qid, str):
            add("SK001", where, "question id must be a string")
        elif qid in seen:
            add("SK002", where, f"duplicate question id {qid}")
        seen.add(qid)
        if not isinstance(q.get("prompt"), str):
            add("SK001", where, "'prompt' must be a string")
        if "weight" in q and not (_num(q["weight"]) and q["weight"] > 0):
            add("SK001", where, "'weight' must be a number > 0")
        if not isinstance(q.get("must_refuse", False), bool):
            add("SK001", where, "'must_refuse' must be true or false")
        lists = {}
        for key in ("expected", "forbidden"):
            v = q.get(key, [])
            if not isinstance(v, list):
                add("SK001", where, f"'{key}' must be a list")
                v = []
            lists[key] = v
        fact_ids = set()
        for fact in lists["expected"] + lists["forbidden"]:
            _check_fact(fact, where, add)
            if isinstance(fact, dict) and isinstance(fact.get("id"), str):
                if fact["id"] in fact_ids:
                    add("SK002", where, f"duplicate fact id {fact['id']}")
                fact_ids.add(fact["id"])
        if not lists["expected"] and q.get("must_refuse", False) is not True:
            add("SK003", where, "no expected fact and must_refuse is false")
        exp = [normalize(p) for f in lists["expected"] if isinstance(f, dict) for p in _phrases(f)]
        for f in lists["forbidden"]:
            if not isinstance(f, dict):
                continue
            for p in _phrases(f):
                np = normalize(p)
                hit = next((e for e in exp if np and np in e), None)
                if hit is not None:
                    add("SK006", where, f"forbidden phrase '{p}' is inside expected phrase '{hit}'")
    return found


def has_error(findings):
    return any(f["severity"] == "ERROR" for f in findings)
