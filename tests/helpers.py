"""Small builders shared by the tests."""


def suite(*questions, threshold=0.8, skill="demo-skill"):
    return {"schema": "skeval-suite/1", "skill": skill, "threshold": threshold,
            "questions": list(questions)}


def question(qid="Q1", expected=None, forbidden=None, weight=1, must_refuse=False):
    if expected is None:
        expected = [{"id": "F1", "any": ["30 days"], "required": True}]
    return {"id": qid, "prompt": "A synthetic prompt", "weight": weight, "expected": expected,
            "forbidden": forbidden or [], "must_refuse": must_refuse}


def line(qid, answer, version="v1", run=None):
    d = {"question_id": qid, "version": version, "answer": answer}
    if run is not None:
        d["run"] = run
    return d
