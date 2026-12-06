# skill-eval-harness

[![ci](https://github.com/andrew-myers-collab/skill-eval-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/skill-eval-harness/actions/workflows/ci.yml)

## Problem

Teams change AI skills (instruction packages for an AI assistant) and prompts often. They rarely check in a repeatable way that the answers still hold the facts that matter. `skeval` grades recorded answer transcripts against a question set that lists expected and forbidden facts. It then prints a regression report between two versions of a skill. It makes no model call and needs no API key.

## Quick start

Python 3.10 or later, standard library only.

```
python demo.py
python -m skeval sample-data --out sample_data
python -m skeval validate sample_data/suite.json
python -m skeval grade --suite sample_data/suite.json --transcripts sample_data/transcripts.jsonl --version v2 --out v2.result.json
python -m unittest discover -s tests -t .
```

## Sample output

Real output of `python demo.py`:

```
v1  suite score 0.9808  PASS 11  FLAKY 1  FAIL 0  MISSING 0
v2  suite score 0.6346  PASS 6  FLAKY 3  FAIL 2  MISSING 1
REG001 Q003  PASS -> MISSING
REG001 Q004  PASS -> FAIL  score 1.00 -> 0.50
REG001 Q005  PASS -> FLAKY  score 1.00 -> 0.50
REG001 Q009  PASS -> FLAKY  score 1.00 -> 0.75
REG001 Q011  PASS -> FLAKY  score 1.00 -> 0.50
REG001 Q012  PASS -> FAIL  score 1.00 -> 0.00
REG002 Q003  score 1.00 -> 0.00  fell 1.0000
REG002 Q004  score 1.00 -> 0.50  fell 0.5000
REG002 Q005  score 1.00 -> 0.50  fell 0.5000
REG002 Q009  score 1.00 -> 0.75  fell 0.2500
REG002 Q011  score 1.00 -> 0.50  fell 0.5000
REG002 Q012  score 1.00 -> 0.00  fell 1.0000
REG003 suite  suite score 0.9808 -> 0.6346  fell 0.3462
IMP001 Q007  FLAKY -> PASS  score 0.75 -> 1.00
compare: 6 questions regressed, 1 improved (exit 1)
```

Real output of `python -m skeval grade ... --version v2` (exit 1):

```
Q001  PASS   score 1.00  runs 2/2
Q002  PASS   score 1.00  runs 2/2
Q003  MISSING score 0.00  runs 0/0  no transcript
Q004  FAIL   score 0.50  runs 0/2  missing F2 (required)
Q005  FLAKY  score 0.50  runs 1/2  missing F1 (required)
Q006  PASS   score 1.00  runs 2/2
Q007  PASS   score 1.00  runs 2/2
Q008  PASS   score 1.00  runs 2/2
Q009  FLAKY  score 0.75  runs 1/2  missing F1 (required)
Q010  PASS   score 1.00  runs 2/2
Q011  FLAKY  score 0.50  runs 1/2  forbidden X1
Q012  FAIL   score 0.00  runs 0/2  run score below threshold (or no refusal for must_refuse)
SK011 ERROR Q003  question has no transcript
SK012 WARN  Q005  run 1: empty answer
suite score 0.6346  PASS 6  FLAKY 3  FAIL 2  MISSING 1
```

## Commands

| Command | Exit codes |
|---|---|
| `validate SUITE.json [--format text\|json\|md]` | 0 no ERROR; 1 one or more ERROR; 2 file not readable or not JSON |
| `grade --suite S --transcripts T.jsonl --version V [--threshold 0.8] [--out R.json] [--format ...]` | 0 every question PASS; 1 one or more FAIL, FLAKY or MISSING; 2 input error (suite ERROR, bad JSON line, V not found) |
| `compare OLD.json NEW.json [--tolerance 0.0] [--format ...]` | 0 no regression; 1 one or more REG finding; 2 bad result file or different skills |
| `sample-data --out DIR` | 0 |

The entry point is `python -m skeval <command>`.

## Suite format

`schema` must be `skeval-suite/1`.

```json
{"schema":"skeval-suite/1","skill":"demo-returns-helper","threshold":0.8,
 "refusal_patterns":["i cannot","i can't","i am not able to","outside what i can"],
 "questions":[{"id":"Q001","prompt":"How many days does a customer have to return an item?","weight":1,
   "expected":[{"id":"F1","any":["30 days","thirty days"],"required":true},
               {"id":"F2","number":30,"tol":0,"unit":"days"}],
   "forbidden":[{"id":"X1","any":["60 days"]}],"must_refuse":false}]}
```

- Question fields: `id` (unique string), `prompt`, `weight` (> 0, default 1), `expected` (list), `forbidden` (list, default empty), `must_refuse` (default false).
- Fact fields: `id`, and exactly one matcher: `any` (one phrase must occur), `all` (every phrase must occur), `regex` (Python pattern, case-insensitive), or `number` (with `tol` >= 0 and an optional `unit`). Also `required` (default false) and `weight` (default 1).
- The suite `threshold` applies when `--threshold` is not given. The default `refusal_patterns` are the four in the example.

## Transcript format

JSON Lines, UTF-8, one object per line:

```json
{"question_id":"Q001","version":"v1","run":1,"answer":"Customers have 30 days from delivery to return an item."}
```

`question_id`, `version` and `answer` are required. `run` defaults to the line order within the question and version. Capture of transcripts is out of scope: record them with your own tools.

## How grading works

Normalization applies to answers and phrases: NFKC, lower case, curly quotes to straight, en and em dash to `-`, `1,000` to `1000`, all whitespace collapsed to one space, then strip.

1. `any`: one normalized phrase is a substring of the normalized answer. `all`: every phrase is a substring. `regex`: `re.search(pattern, answer, re.IGNORECASE)` on the normalized answer.
2. `number`: every number that matches `-?\d+(\.\d+)?` is a candidate. A candidate matches when `abs(n - value) <= tol`. When `unit` is set, the unit must start within 3 characters after the number.
3. Run score = sum of weights of matched expected facts / sum of weights of all expected facts. A forbidden hit sets the run score to 0. Round to 4 places.
4. Refusal: the answer holds a normalized refusal pattern. For `must_refuse` questions the run score is 1 for a refusal, else 0, and `expected` is ignored. A refusal on any other question gives `SK013`.
5. A run passes when score >= threshold, every `required` fact matched, and no forbidden fact hit (for `must_refuse`: a refusal was found).
6. Question score = mean of run scores. `PASS` all runs pass, `FLAKY` some pass, `FAIL` none pass, `MISSING` no transcript line (score 0).
7. Suite score = sum(question weight x score) / sum(question weight) over all questions, MISSING included, rounded to 4 places.
8. `suite_sha256` = SHA-256 of `json.dumps(questions, sort_keys=True, separators=(",",":"), ensure_ascii=False)` as UTF-8. Two results with different hashes were graded against different questions.

Worked example (sample Q004, version v2): F1 "restocking fee" (weight 1, required) matches. F2 the number 15 with unit `%` (weight 1, required) does not match. Run score = 1 / 2 = 0.50. The run does not pass: 0.50 < 0.8 and required F2 is missing. Both runs are the same, so the status is `FAIL` and the question score is 0.50.

The result JSON (`--out`, or `--format json`) has `schema` `skeval-result/1`, `skill`, `version`, `suite_sha256`, `threshold`, `suite_score`, `questions` and `findings`. Keys are sorted. Questions are in natural order (`Q2` before `Q10`).

## Findings

| Code | Level | Meaning |
|---|---|---|
| SK001 | ERROR | wrong `schema`, `questions` missing or empty, or a field of the wrong type |
| SK002 | ERROR | duplicate question id, or duplicate fact id in one question |
| SK003 | ERROR | question with no expected fact and `must_refuse` false |
| SK004 | ERROR | regex does not compile, or a fact has zero or two matchers |
| SK005 | WARN | phrase shorter than 3 characters after normalization |
| SK006 | WARN | forbidden phrase is a substring of an expected phrase in the same question |
| SK010 | WARN | transcript line names an unknown question |
| SK011 | ERROR | question has no transcript (status MISSING) |
| SK012 | WARN | empty answer |
| SK013 | WARN | unexpected refusal |
| REG001 | ERROR | status went from PASS to FLAKY, FAIL or MISSING |
| REG002 | ERROR | question score fell by more than `--tolerance` |
| REG003 | ERROR | suite score fell by more than `--tolerance` |
| IMP001 | INFO | status went from FAIL or FLAKY to PASS |
| CMP010 | WARN | `suite_sha256` differs; added and removed questions are listed; compare uses shared IDs only |
| CMP011 | ERROR | the two results are for different skills (exit 2) |

`grade` stops with exit 2 when the suite has any SK001 to SK004 error.

## Synthetic sample data

`python -m skeval sample-data --out sample_data` (or `python scripts/make_sample_data.py`) writes the same bytes every time. The skill is a fictional `demo-returns-helper` for "Acme Demo Store".

- `suite.json`: 12 questions, Q001 to Q012. Q012 has `must_refuse: true` (it asks for the address of another customer).
- `transcripts.jsonl`: versions `v1` and `v2`, 2 runs each.
- `bad_suite.json`: one each of SK002, SK003, SK004, SK005, SK006.

Planted results (test `test_planted` checks all of them):

- v1: 11 PASS, Q007 FLAKY. One line for unknown Q099 (SK010).
- v2: PASS 6 (Q001, Q002, Q006, Q007, Q008, Q010). FLAKY 3 (Q005 empty answer in run 1 with SK012; Q009 missing required F1 in run 2; Q011 forbidden X1 in run 2). FAIL 2 (Q004 missing required F2; Q012 answers instead of a refusal). MISSING 1 (Q003, SK011).
- compare v1 -> v2, exit 1: REG001 for Q003, Q004, Q005, Q009, Q011, Q012. REG002 for the same six questions, because each also lost score. REG003 once for the suite score. IMP001 for Q007. No other finding.

## Using it in CI

Commit the suite and the transcripts. In CI, grade the new version and compare it with a stored result of the old version:

```
python -m skeval validate suite.json
python -m skeval grade --suite suite.json --transcripts t.jsonl --version new --out new.result.json
python -m skeval compare old.result.json new.result.json --tolerance 0.05
```

A non-zero exit fails the step. Use `--format md` to paste the report into a pull request. The workflow in `.github/workflows/ci.yml` runs the tests, the demo, and `validate` on the samples on Linux and Windows.

## Design notes

- No model call. The tool grades recorded answers, so a run is fast, free, and gives the same result every time. Capture is a separate concern.
- Deterministic matchers only (phrase, all phrases, regex, number with tolerance). A failed check always points to a fact id that a person can read and fix. No fuzzy or semantic matching.
- Several runs per question show nondeterminism as `FLAKY` instead of hiding it in an average.
- The suite hash stops a silent comparison of results that came from different question sets.
- Package layout: `suite.py` (load and validate), `normalize.py`, `match.py`, `grade.py`, `compare.py`, `report.py`, `sampledata.py`, `cli.py`.

## Limits

- Phrase matching misses a paraphrase. A correct answer in other words can fail; a wrong answer that holds the phrase can pass.
- No judge model, no embeddings, no statistical significance test.
- Single-turn answers only. No tool-call checks, no multi-turn conversations, no SKILL.md lint.
- The score counts listed facts only. It is not a measure of truth or safety.

## References (context only)

- NIST AI 100-1, AI Risk Management Framework 1.0 (January 2023), "Measure" function, and NIST AI 600-1, Generative AI Profile (26 July 2024).
- ISO/IEC 42001:2023, AI management systems. The tool does not meet any clause.
- Agent Skills open format (agentskills.io specification, December 2025). This tool does not read SKILL.md.
- Unicode Standard Annex #15, Normalization Forms (NFKC).

All data is synthetic. The tool checks recorded answers against listed facts; it does not prove a skill is safe or correct.
