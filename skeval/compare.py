"""Compare two graded result files and list regressions."""
from skeval.grade import RESULT_SCHEMA
from skeval.suite import InputError, finding, load_json, natural_key

_ORDER = {"CMP011": 0, "CMP010": 1, "REG001": 2, "REG002": 3, "REG003": 4, "IMP001": 5}


def load_result(path):
    data = load_json(path)
    if not isinstance(data, dict) or data.get("schema") != RESULT_SCHEMA:
        raise InputError(f"{path}: schema must be '{RESULT_SCHEMA}'")
    for key in ("skill", "version", "suite_sha256", "suite_score", "questions"):
        if key not in data:
            raise InputError(f"{path}: key '{key}' is missing")
    for q in data["questions"]:
        if not isinstance(q, dict) or not {"id", "status", "score"} <= set(q):
            raise InputError(f"{path}: each question needs id, status and score")
    return data


def _scores(a, b):
    return f"score {a:.2f} -> {b:.2f}"


def compare(old, new, tolerance=0.0):
    """Return a dict with findings, counts and the exit code."""
    found = []
    base = {"schema": "skeval-compare/1", "skill": new["skill"], "old_version": old["version"],
            "new_version": new["version"], "tolerance": tolerance}
    if old["skill"] != new["skill"]:
        found.append(finding("CMP011", "ERROR", "suite",
                             f"different skills: '{old['skill']}' and '{new['skill']}'"))
        return {**base, "findings": found, "regressed": 0, "improved": 0, "exit": 2}

    oq = {q["id"]: q for q in old["questions"]}
    nq = {q["id"]: q for q in new["questions"]}
    shared = sorted(set(oq) & set(nq), key=natural_key)
    if old["suite_sha256"] != new["suite_sha256"]:
        added = sorted(set(nq) - set(oq), key=natural_key)
        removed = sorted(set(oq) - set(nq), key=natural_key)
        found.append(finding("CMP010", "WARN", "suite",
                             f"suite_sha256 differs; added: {', '.join(added) or 'none'}; "
                             f"removed: {', '.join(removed) or 'none'}; "
                             "compare uses shared question IDs only"))

    for qid in shared:
        o, n = oq[qid], nq[qid]
        os_, ns = o["status"], n["status"]
        if os_ == "PASS" and ns in ("FLAKY", "FAIL", "MISSING"):
            msg = f"{os_} -> {ns}" + ("" if ns == "MISSING" else "  " + _scores(o["score"], n["score"]))
            found.append(finding("REG001", "ERROR", qid, msg))
        drop = round(o["score"] - n["score"], 4)
        if drop > tolerance:
            found.append(finding("REG002", "ERROR", qid,
                                 f"{_scores(o['score'], n['score'])}  fell {drop:.4f}"))
        if os_ in ("FAIL", "FLAKY") and ns == "PASS":
            found.append(finding("IMP001", "INFO", qid,
                                 f"{os_} -> {ns}  {_scores(o['score'], n['score'])}"))

    drop = round(old["suite_score"] - new["suite_score"], 4)
    if drop > tolerance:
        found.append(finding("REG003", "ERROR", "suite",
                             f"suite score {old['suite_score']:.4f} -> {new['suite_score']:.4f}"
                             f"  fell {drop:.4f}"))

    found.sort(key=lambda f: (_ORDER[f["code"]], natural_key(f["where"])))
    regressed = len({f["where"] for f in found if f["code"] in ("REG001", "REG002")})
    improved = sum(f["code"] == "IMP001" for f in found)
    code = 1 if any(f["code"].startswith("REG") for f in found) else 0
    return {**base, "findings": found, "regressed": regressed, "improved": improved, "exit": code}
