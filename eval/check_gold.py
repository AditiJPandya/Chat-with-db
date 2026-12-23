"""M7 helper: run every gold query and print a short result, so a human can check it.
Flags empty results and queries that take long. Uses the READ-ONLY user."""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

from executor import run_query  # noqa: E402
from schema import get_engine  # noqa: E402

QFILE = sys.argv[1] if len(sys.argv) > 1 else "eval/questions.json"
questions = json.loads((ROOT / QFILE).read_text(encoding="utf-8"))
engine = get_engine(os.environ["DB_READONLY_USER"], os.environ["DB_READONLY_PASSWORD"])

counts = {}
for q in questions:
    counts[q["difficulty"]] = counts.get(q["difficulty"], 0) + 1
    start = time.time()
    try:
        result = run_query(engine, q["gold_sql"])
        flag = "EMPTY!" if not result.rows else ""
        print(f"{q['id']} {time.time() - start:4.1f}s rows={len(result.rows):<3} {flag} {result.rows[:4]}")
    except Exception as exc:  # noqa: BLE001
        print(f"{q['id']} ERROR: {str(exc).splitlines()[0][:100]}")
print("\ncounts by difficulty:", counts, "| total:", len(questions), "| ids unique:",
      len({q['id'] for q in questions}) == len(questions))

