# Decision Log

Every important choice is recorded here: **what** we chose, **why**, and **what we gave up**.
Status: `PROPOSED` (waiting for you to confirm) â†’ `DECIDED` â†’ `CHANGED` (with a new entry).
Being able to explain these is the most valuable part of this project in an interview.

---

## D1. Environment: Windows 11, Python 3.12, PostgreSQL 17 â€” DECIDED
- **Found on your machine:** Python 3.12.10, Git 2.56, PostgreSQL 17 service running. `psql` is not on PATH yet.
- **Why it matters:** no installs needed except Python libraries. We will fix `psql` in Milestone 0.

## D2. Project scope: "Version 1 only" â€” DECIDED
- Build exactly the 8 requirements from your brief. Nothing extra.
- **Why:** a finished small project beats an unfinished big one. Extras go to "Future improvements" in the README.

## D3. LLM sees the SCHEMA only, never table data â€” DECIDED
- Sent to the LLM: table names, columns, types, primary/foreign keys (optionally 2â€“3 sample rows per table).
- **Why:** privacy (real databases hold customer data), lower cost (fewer tokens), and it is the key design claim of the project.
- **Trade-off:** the LLM can't know actual values (e.g. is order_status `'delivered'` or `'Delivered'`?). Sample rows or a "distinct values" hint for low-cardinality columns fix this. We will test whether we need them.

## D4. LLM provider: Gemini â€” DECIDED (2026-12-22)
- You have a Gemini key. Free tier is fine for a student project. Exact model name and SDK are chosen in M0 from Google's current docs.
- **Watch-out:** free-tier terms may allow the provider to use prompts to improve their products. This is one more reason D3 (schema only, no data) matters.
- **Rate limits:** free tier has requests-per-minute limits, so the evaluation script (25 questions) will need a small delay between calls.
- **Design choice (decided now):** all LLM calls go through ONE small file `llm.py` with one function `generate_sql(prompt) -> str`. Switching provider later = editing one file.

## D5. Python database library: SQLAlchemy + psycopg2 â€” DECIDED (approved 2026-12-22)
- `psycopg2` is the driver (talks to PostgreSQL). `SQLAlchemy` gives us schema inspection (`inspect(engine)`) for free, which is Requirement 2, and works well with pandas.
- **Alternative rejected:** raw psycopg2 only, because we would have to write `information_schema` queries by hand. (We may still look at `information_schema` once, to understand what SQLAlchemy does for us.)

## D6. SQL validation: parse the SQL with `sqlglot`, don't use regex â€” DECIDED (approved 2026-12-22)
- Reject unless: exactly ONE statement AND it is a SELECT (or WITH ... SELECT).
- **Why not regex / "does it contain DROP"?** Regex has false positives (a column called `updated_at`) and false negatives (comments, odd casing). A parser understands structure.
- **Defence in depth** (the validator is NOT our only protection):
  1. Validator (parse-based)
  2. Read-only PostgreSQL user (`GRANT SELECT` only) â€” even if validator fails, DB refuses writes
  3. `statement_timeout` (e.g. 10 s)
  4. Row limit (e.g. 1000) enforced by the app

## D7. Database design: load CSVs into a `olist` schema with real PK/FK â€” DECIDED (approved 2026-12-22)
- Create tables with explicit `CREATE TABLE` (typed columns, PKs, FKs), then bulk load with `COPY` or pandas.
- **Why not just `df.to_sql()`?** It creates tables without keys. Requirement 1 asks for proper keys, and the LLM needs foreign keys to write correct JOINs.
- **Known Olist quirks to handle:** `order_items` has a composite PK `(order_id, order_item_id)`; `order_reviews` has duplicate `review_id`s; `geolocation` has no natural unique key (probably no FK to it). We decide these in Milestone 1.

## D8. Evaluation method: EXECUTION accuracy â€” DECIDED (approved 2026-12-22)
- A test passes if the **result** of the LLM's SQL equals the result of our hand-written "gold" SQL (compare as sorted rows), not if the SQL text matches.
- **Why:** many different SQL strings are correct. Comparing text would wrongly fail good answers.
- Each failure is labelled with a reason (wrong join, wrong column, wrong date logic, blocked by validator, SQL error, ...).

## D9. Front end: Streamlit; charts with `st.bar_chart` / `st.line_chart` â€” DECIDED (approved 2026-12-22)
- Simple rule for charts: 2 columns, 1 text/date + 1 numeric, â‰¤ ~50 rows â†’ draw a chart; otherwise table only.

## D10. Secrets and data hygiene â€” DECIDED
- API key and DB passwords live in `.env` (never committed). `.env.example` shows the variable names.
- Raw CSVs are large â†’ in `.gitignore`, README explains where to download them.

## D11. Retry on SQL error: exactly once â€” DECIDED (approved 2026-12-22)
- If the DB returns an error, send the LLM: question + schema + failed SQL + error message. One retry only.
- **Why only once:** bounded cost/latency; if two tries fail, a human-readable error is more honest.

## D12. Way of working â€” DECIDED
- One milestone at a time; you confirm it works before the next.
- After each milestone: viva questions â†’ your answers â†’ I correct/explain. Everything is saved in `docs/VIVA.md`.
- What we did each day is saved in `docs/LEARNING_LOG.md` for revision.

---

## D13. Domain notes in the prompt, including the allowed `order_status` values â€” DECIDED (2026-12-22)
- **What:** `prompts.py` has a `DOMAIN_NOTES` block with facts the schema can't show: `customer_id` is per order (use `customer_unique_id` for people), "number of customers" = distinct `customer_unique_id`, `order_status` allowed values (lowercase), revenue = `price`, and the category-translation join.
- **Why:** with only the schema, the model got repeat-customer questions wrong (0 instead of 2,997) and was inconsistent about what "customers" means.
- **Trade-off / bend of D3:** listing the `order_status` values sends distinct values of ONE low-cardinality enum column to the LLM. This is metadata-like, not row data (no customer, order or price is shared). D3 already allowed "distinct values hint for low-cardinality columns".
- **Also added:** rule "which X has the most" returns the ranking value too; `CANNOT_ANSWER` for off-topic questions; never query system tables.
- **Cost:** notes are hand-written for this dataset. A different database needs new notes (limits generality; listed in README "Limitations").

---

## D14. How the test set is scored (fixed BEFORE the first run) â€” DECIDED (2026-12-23)
- **Test set:** `eval/questions.json`, 25 questions (10 easy / 10 medium / 5 hard), each with a gold SQL checked against the database. Written fresh: none of the 17 prompt-tuning questions are reused.
- **Pass rule (execution accuracy, D8):** run the model's SQL and the gold SQL with the read-only user; they match if the SETS of rows are equal as multisets: row order ignored, column names ignored, column order and count matter; all numbers (int, float, Decimal) are compared as floats rounded to 2 decimals.
- **Every failure gets one label:** wrong_result, sql_error (after the retry), blocked_by_validator, refused (cannot_answer), llm_error (service down: re-run, not counted as the model's fault).
- **Reporting:** overall %, per difficulty, and a split by the `notes` flag. `notes: true` marks 8 questions that depend on knowledge we put in the prompt (status values, "customers" = unique people, the English category join); the split shows how much of the score comes from hand-written prompt notes.
- **Non-determinism:** the model is not fully deterministic even at temperature 0, so run the full set 3 times and report the mean and the range, not one lucky run.
- **Rules about the rules:** the questions and gold SQL are not changed after seeing model results, except to fix a proven gold-query bug (recorded here). The prompt may be improved once after the first run (plan, M8), then the second result is reported next to the first.
- **Known limitations:** 25 questions is a small sample (one question = 4 points); the questions were written by the assistant and the learner, not by independent users; H03 averages over reviews, not over orders (an order with two reviews counts twice).


---

## D15. One round of prompt improvement after the first evaluation, and how to report it — DECIDED (2026-12-23)
- **Evaluation 1 (prompt 119e1f6846, model gemini-3.5-flash-lite, 3 runs each):** main set 25/25 every run (100%); stress set (12 hard questions, frozen in git before the run, commit 9aca17c) 11/12, 10/12, 10/12 = mean 86.1%.
- **Two repeatable failures:** S02 (3 of 3 runs): "percentage of ALL orders" used an INNER JOIN to reviews, so the denominator only counted orders with a review (57.84 instead of 57.40). S11 (2 of 3 runs): "average days between first and second order" averaged gaps between all later orders instead of first-to-second.
- **Change (D14 allows one round):** two GENERAL rules in `prompts.py`: (1) the denominator of "percentage of all X" comes from its own subquery; (2) first/second/nth event per person uses `ROW_NUMBER() OVER (PARTITION BY ...)`. No question text or answer was put in the prompt.
- **Evaluation 2 (prompt dba8c60ccf):** main set 25/25 x3 (no regression); stress set 12/12 x3.
- **How to report (honest):** the stress "after" score is FITTED: the rules were written from those failures, so 100% there only shows the fixes work for those two patterns. The unbiased accuracy is the pre-tuning result on all 37 questions: 36/37, 35/37, 35/37 = mean 95.5%. A third, untouched set would be needed to measure generalisation of the new rules.
- **Limits to state:** 37 questions (one question = 2.7 points); questions written by the assistant with the learner, not by independent users; one model (gemini-3.5-flash-lite, chosen because the larger Flash models were overloaded); the earlier 17 tuning questions are not in these numbers.
