"""Milestone 8: run the test set through the real pipeline and score it (rules: decision D14).

Usage (from the project root):
    python eval/run_eval.py --tag baseline            # one run of all 25 questions
    python eval/run_eval.py --tag baseline --runs 3   # three runs: mean and range
    python eval/run_eval.py --ids E01 M05 --tag debug # only some questions
"""
import argparse
import hashlib
import json
import math
import os
import sys
import time
from datetime import datetime
from numbers import Number
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

import pandas as pd  # noqa: E402
from sqlalchemy.exc import DBAPIError  # noqa: E402

import pipeline  # noqa: E402
from executor import run_query  # noqa: E402
from prompts import DOMAIN_NOTES, SYSTEM_PROMPT  # noqa: E402
from schema import get_engine, get_schema_text  # noqa: E402

# failure labels (D14)
PASS, WRONG, SQL_ERROR, BLOCKED, REFUSED, LLM_DOWN = (
    "pass", "wrong_result", "sql_error", "blocked_by_validator", "refused", "llm_error")
STATUS_TO_LABEL = {pipeline.CANNOT: REFUSED, pipeline.UNSAFE: BLOCKED,
                   pipeline.DB_ERROR: SQL_ERROR, pipeline.LLM_ERROR: LLM_DOWN}


# ---------- comparison (D14): multiset of rows, numbers rounded to 2 decimals ----------
def _norm_value(v):
    if v is None or (isinstance(v, float) and math.isnan(v)) or v is pd.NaT:
        return None
    if isinstance(v, bool):
        return ("bool", v)  # tagged: in Python True == 1.0, which must NOT count as a match
    if isinstance(v, Number):
        return round(float(v), 2)  # int, float, Decimal, numpy numbers: 2017 == 2017.0
    return v


def normalize_rows(rows) -> list:
    """Row order is ignored (sorted); column order and count matter; names are ignored."""
    return sorted((tuple(_norm_value(v) for v in row) for row in rows), key=repr)


def results_match(got_rows, want_rows) -> bool:
    return normalize_rows(got_rows) == normalize_rows(want_rows)


# ---------- running ----------
def prompt_fingerprint() -> str:
    return hashlib.sha1((SYSTEM_PROMPT + DOMAIN_NOTES).encode()).hexdigest()[:10]


def run_one(q, schema_text, engine, gold_cache) -> dict:
    if q["id"] not in gold_cache:
        gold_cache[q["id"]] = run_query(engine, q["gold_sql"]).rows
    want = gold_cache[q["id"]]

    for _ in range(3):  # a persistent AI-service outage is retried, then reported separately
        result = pipeline.answer(q["question"], schema_text, engine)
        if result.status != pipeline.LLM_ERROR:
            break
        time.sleep(20)

    got = [tuple(r) for r in result.data.itertuples(index=False, name=None)]
    if result.status == pipeline.OK:
        label = PASS if (not result.truncated and results_match(got, want)) else WRONG
    else:
        label = STATUS_TO_LABEL[result.status]
    return {"id": q["id"], "difficulty": q["difficulty"], "notes": q["notes"], "label": label,
            "question": q["question"], "sql": result.sql, "retried": result.retried,
            "message": result.message, "got": repr(normalize_rows(got)[:3]),
            "want": repr(normalize_rows(want)[:3])}


def pct(n, d) -> str:
    return f"{100 * n / d:5.1f}% ({n}/{d})" if d else "n/a"


def summarize(rows) -> dict:
    scored = [r for r in rows if r["label"] != LLM_DOWN]  # service outages are not the model's fault (D14)
    passed = [r for r in scored if r["label"] == PASS]
    out = {"overall": (len(passed), len(scored)), "llm_error": len(rows) - len(scored)}
    for d in ("easy", "medium", "hard"):
        sub = [r for r in scored if r["difficulty"] == d]
        out[d] = (sum(r["label"] == PASS for r in sub), len(sub))
    for flag, name in ((True, "with_notes"), (False, "without_notes")):
        sub = [r for r in scored if r["notes"] == flag]
        out[name] = (sum(r["label"] == PASS for r in sub), len(sub))
    return out


def print_summary(rows, title):
    s = summarize(rows)
    print(f"\n=== {title} ===")
    print(f"overall        {pct(*s['overall'])}")
    for d in ("easy", "medium", "hard"):
        print(f"  {d:<12} {pct(*s[d])}")
    print(f"questions needing prompt notes   {pct(*s['with_notes'])}")
    print(f"questions NOT needing them       {pct(*s['without_notes'])}")
    if s["llm_error"]:
        print(f"AI service errors (excluded from score): {s['llm_error']}")
    failures = [r for r in rows if r["label"] not in (PASS, LLM_DOWN)]
    if failures:
        print("\nFailures:")
        for r in failures:
            print(f"  {r['id']} [{r['label']}] {r['question'][:70]}")
            print(f"      sql : {r['sql'].replace(chr(10), ' ')[:110]}")
            if r["label"] == WRONG:
                print(f"      got : {r['got'][:100]}\n      want: {r['want'][:100]}")
            elif r["message"]:
                print(f"      why : {r['message'][:110]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="run")
    ap.add_argument("--file", default="eval/questions.json", help="question file")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--sleep", type=float, default=2.0, help="seconds between questions (rate limit)")
    args = ap.parse_args()

    questions = json.loads((ROOT / args.file).read_text(encoding="utf-8"))
    if args.ids:
        questions = [q for q in questions if q["id"] in args.ids]

    engine = get_engine(os.environ["DB_READONLY_USER"], os.environ["DB_READONLY_PASSWORD"])
    schema_text = get_schema_text(engine)
    gold_cache: dict = {}
    fingerprint = prompt_fingerprint()
    out_dir = ROOT / "eval" / "results"
    out_dir.mkdir(exist_ok=True)

    all_runs = []
    for run_no in range(1, args.runs + 1):
        rows = []
        for q in questions:
            r = run_one(q, schema_text, engine, gold_cache)
            rows.append(r)
            print(f"[run {run_no}] {r['id']} {r['label']}{' (retried)' if r['retried'] else ''}", flush=True)
            time.sleep(args.sleep)
        print_summary(rows, f"{args.tag} run {run_no}  (prompt {fingerprint})")
        all_runs.append(rows)

    if args.runs > 1:
        scores = [summarize(r)["overall"] for r in all_runs]
        pcts = [100 * a / b for a, b in scores if b]
        print(f"\n=== {args.tag}: {args.runs} runs ===\nmean {sum(pcts) / len(pcts):.1f}%  "
              f"range {min(pcts):.1f}% to {max(pcts):.1f}%   per run: {[f'{a}/{b}' for a, b in scores]}")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = out_dir / f"{stamp}_{args.tag}.json"
    path.write_text(json.dumps({"tag": args.tag, "prompt_fingerprint": fingerprint,
                                "model": os.environ.get("GEMINI_MODEL"), "runs": all_runs},
                               indent=1), encoding="utf-8")
    print(f"\nsaved {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

