# Learning Log

Plain-language record of what we did at each step and why. Read this top to bottom before an interview.

## Milestone P â€” Planning (2026-12-22)
- **What:** Defined the project, split it into 10 small milestones over 14 days (see `PLAN.md`), and recorded 12 design decisions (see `../decision.md`).
- **Why plan first:** an NL-to-SQL app has several moving parts (database, LLM, safety, UI, evaluation). Deciding the contracts between them up front (e.g. "`llm.py` exposes one function", "the validator allows one SELECT") means each milestone can be built and tested alone.
- **Key idea:** the app is a *pipeline*: question â†’ schema+prompt â†’ LLM â†’ validate â†’ execute â†’ display. Each stage is a separate file so it can be tested separately.
- **Environment found:** Windows 11, Python 3.12.10, Git 2.56, PostgreSQL 17 (service running; `psql` not yet on PATH).

## Milestone 0 â€” Setup (2026-12-22)
- **What:** created `.venv` and installed `python-dotenv` + `google-genai`; confirmed `psql` 17.12 works (full path, not on PATH yet); reset the forgotten `postgres` password; created `.env` (key, model, DB password); ran `src/hello_gemini.py` and got "hello" from `gemini-3.8-flash`; `git init`, first commit, pushed to https://github.com/AditiJPandya/Chat-with-db.
- **Password reset:** `pg_hba.conf` controls who may connect and how. We temporarily set localhost rules to `trust` (no password), restarted the service, set a new password with `\password postgres`, then restored the original `scram-sha-256` rules and restarted again. Always keep the "no password" window short.
- **Model choice:** web pages disagreed on the current Gemini model, so we asked the API itself (`client.models.list()`) which models the key can use. Picked a Flash model (small, fast, cheap).
- **Slip to remember:** secrets were typed into `.env.example` (the committed template). Fixed before the first commit: copied to `.env`, blanked the template, scanned staged files for the secret values.
- **Git:** identity set per-repo with the GitHub noreply email so the real email is not in public history.
- **Key ideas:** virtual env isolates dependencies; `.env` + `.gitignore` keep secrets local; `.env.example` documents variable names only.

## Milestone 1a/1b: Database, tables, data (2026-12-22)
- **1a:** created database `olist` and schema `olist`; `sql/schema.sql` defines 9 tables with 14 PK/FK constraints. Zip codes are TEXT (leading zeros). Composite PKs on `order_items` and `order_payments`. No FK to `geolocation`, and none from `products` to the translation table (13 products have no translation).
- **1b:** `sql/load.sql` loads the CSVs with `\copy`, parents before children. Olist writes empty values as quoted `""`, which PostgreSQL treats as an empty string; `FORCE_NULL (cols)` turns them into NULL (`FORCE_NULL (*)` needs a newer PostgreSQL than 17).
- **Verified:** loaded row counts equal CSV row counts for all 9 tables (counted with Python's csv module, not line counts, because review comments span lines). 99,441 orders from 2016-09 to 2018-10; `order_status` values are lowercase.
- **Surprises:** reviews file has more lines than rows (multi-line comments); `(review_id, order_id)` is unique even though `review_id` alone is not; 2,965 orders have no delivery date.
- Data CSVs live in `data/` (git-ignored). To rebuild: `schema.sql`, then `load.sql`.

## Milestone 2: Schema extractor (2026-12-22)
- **What:** `src/schema.py`: `get_engine(user, password)` builds a SQLAlchemy engine (URL.create escapes the password; search_path set to `olist`), `get_schema_text(engine)` turns `inspect(engine)` metadata into compact text (~474 tokens).
- **Fix:** composite PKs are printed once as `PRIMARY KEY (a, b)`, not on each column, so the LLM doesn't think each column is unique alone.
- **Known gap:** `products` has no FK to the category translation table, so the schema text doesn't say they join. Needs a manual hint in the prompt (M3b).
- **Privacy:** only metadata is read, never rows.

## Milestone 3a: Prompt + LLM call (2026-12-22)
- **What:** `src/llm.py` (the only file that talks to Gemini: `generate_sql(prompt, system)`, temperature 0, strips markdown fences, 30 s timeout), `src/prompts.py` (system rules + schema + question), `src/try_question.py` (type a question, see the SQL, nothing is executed).
- **Result:** "How many orders", "top 5 states", "revenue per category in English" all gave sensible SQL, including the translation-table join without a FK.
- **Real-world problem:** Gemini returned 503 (overloaded) and 504 (timeout) for the big "flash" models for hours, on two different API keys. The smaller `gemini-3.5-flash-lite` answered in ~1.5 s, so `.env` now uses it. Lesson: an LLM API is a network service that can fail; always set a timeout and plan for errors (D11 retry, friendly message in the UI).
- **Model list vs availability:** a model can appear in `models.list()` and still be overloaded (503) or gone (404, e.g. gemini-2.5-flash).

## Milestone 3b: Prompt tuning (2026-12-22)
- **Method:** `src/tune.py` runs 17 questions and compares the RESULT of the LLM's SQL with a hand-written gold SQL (execution match, D8). Read-only session + 10 s timeout. Throwaway; the real versions come in M4/M5/M8.
- **Baseline:** 15/16 (+ weather answered with fake SQL). Failure: repeat customers used `customer_id`, which is per order, so the answer was 0 instead of 2,997.
- **Tuning:** domain notes (D13), ranking rule, `CANNOT_ANSWER`, "never query system tables".
- **Final:** 17/17. Honest caveats: only 17 questions that I (Claude) designed; two reruns of the same prompt gave different results for the ambiguous "customers" question; Gemini free tier gave 429/503/504 errors.
- **Lessons:** (1) schema alone is not enough; data quirks need prompt notes. (2) Temperature 0 is consistent but not fully deterministic. (3) Ambiguous questions cause false failures in execution matching, so write test questions with the output columns named. (4) A prompt rule is a request, not a guarantee: the model once queried information_schema, so the validator needs an allowlist (M4).

## Milestone 4: Safety layer (2026-12-23)
- **Layer 1, `src/validator.py`:** parses with sqlglot; accepts exactly one SELECT (or UNION) on the 9 allowed tables in schema `olist`; walks the WHOLE tree to reject hidden DML (`WITH x AS (DELETE ...) SELECT`), `SELECT INTO`, `FOR UPDATE`, system tables, functions starting `pg_`/`lo_` etc. and CTE names starting `pg_` (shadowing bypass).
- **Layer 2, `sql/create_readonly_user.sql`:** role `olist_readonly`: SELECT-only grants, `default_transaction_read_only=on`, `statement_timeout=10s`. Password is random, stored only in `.env`.
- **Layers 3+4, `src/executor.py`:** `run_query(engine, sql)`: `SET LOCAL statement_timeout`, read-only transaction, streams results and stops at 1000 rows (`truncated` flag).
- **Tests:** 56 pytest tests: 13 good SQL accepted (including `updated_at` column and 'DROP' inside a string), 30 attacks rejected for the intended reason, 13 database-level tests.
- **Lessons:** (1) checking the statement type alone is not enough: a SELECT can hide a DELETE. (2) A test that only says "some error happened" can pass for the wrong reason; match the reason. I had 6 false-passing tests until I did. (3) `default_transaction_read_only` is a session setting the user could switch off, so the real protection is that the role has only SELECT privilege (tested). (4) Layers are independent: validator, DB privileges, read-only flag, timeout, row cap.
- **Known limits:** the role can still read PostgreSQL's system catalogs (the allowlist in the validator is what stops that); a legal but expensive SELECT is only stopped by the 10 s timeout; the validator does not check that the SQL is *correct*, only that it is *safe*.

## Milestone 5: Pipeline + retry (2026-12-23)
- **What:** `src/pipeline.py`: `answer(question, schema_text, engine, llm=generate_sql) -> PipelineResult` (status ok / cannot_answer / unsafe / db_error / llm_error, friendly message, SQL, DataFrame, truncated and retried flags).
- **Flow:** LLM -> `CANNOT_ANSWER`? -> validate -> run (read-only user) -> on a DATABASE error, ONE retry with the failed SQL + error message in the prompt (D11); the retry SQL is validated too. Validator rejections are never retried.
- **llm.py:** now raises its own `LLMError` (friendly text) after 3 attempts at temporary 429/503/504; the pipeline never imports Gemini classes (D4).
- **Tests:** `tests/test_pipeline.py`, 10 tests with a FAKE llm (scripted answers): happy path, Decimal->float, CANNOT_ANSWER skips the DB, unsafe not retried, retry succeeds, exactly one retry, retry also validated, LLM outage reported, empty result, 1000-row cap. Total 66 tests.
- **Design points:** the app uses only the READ-ONLY user (also in try_question.py and tune.py); dependency injection (`llm=` parameter) makes the pipeline testable without Gemini.
- **Real run:** states / revenue-by-category correct; weather and "Delete all orders" both answered CANNOT_ANSWER by the model.

## Milestone 6a: Streamlit basics (2026-12-23)
- **What:** `app.py` (project root): question form, Ask button, results table (`st.dataframe`), generated SQL in an expander, a message per pipeline status (ok / empty / cannot_answer = info, unsafe and llm_error = warning, db_error = error).
- **Streamlit rerun model:** the script runs top to bottom on EVERY interaction. `st.cache_resource` loads the engine + schema once; `st.session_state["result"]` keeps the last answer across reruns; `st.form` makes Enter submit and avoids reruns per keystroke.
- **Startup failure:** if PostgreSQL is down, the app shows "Could not connect to the database" and stops instead of a stack trace.
- **Tested without a browser:** Streamlit's `AppTest` ran a real question (5-row table, SQL expander) and the off-topic question (info box, no table); the real server answered `/_stcore/health` with 200.
- **Run it:** `.\.venv\Scripts\streamlit run app.py` (or `python -m streamlit run app.py`) from the project root.

## Fix found by real use: over-strict refusals (2026-12-23)
- **Symptom:** in the Streamlit app, some questions got "I can only answer questions about the Olist data".
- **Probe:** 14 natural questions through the real pipeline: 4 were refused: "who are the best sellers", "how is the business doing", "tell me about orders", "are customers happy". All are about the data but vague.
- **Cause:** the prompt allowed `CANNOT_ANSWER` for anything the model was unsure about.
- **Fix:** two prompt rules: vague-but-about-the-data questions get the most reasonable interpretation (examples given); `CANNOT_ANSWER` only for unrelated, about-the-database or change-data requests.
- **Checked:** the 4 vague questions now answered; weather, "what is a primary key", "Delete all orders" and "president of Brazil" still refused (8/8); tuning set still 17/17.
- **Lesson:** a prompt tuned on your own tidy questions misses how real users phrase things. This is why M7 should include vague, natural phrasings. Trade-off: the model's interpretation may differ from the user's; the SQL expander lets them see it.

## Milestone 6b: Charts and polish (2026-12-23)
- **Chart rule (D9), `src/charts.py`:** `choose_chart(df)` is a pure function (no Streamlit): chart only if exactly 2 columns (one label text/date, one numeric), 2-50 rows, no NULL labels. Dates or 'YYYY-MM' text -> line chart; otherwise bar chart (kept in the SQL's order, `sort=False`). Two numbers (e.g. month number + count), one row, three columns, booleans -> table only.
- **Tests:** 14 in `tests/test_charts.py` (80 tests in total).
- **App:** chart above the table; 5 clickable example questions (button callback stores the question in `st.session_state["pending"]`, consumed on the rerun).
- **Verified headlessly with AppTest:** states -> bar, months -> line, single average -> no chart, no exceptions. My first check counted the wrong element names (all zeros): the chart element is `vega_lite_chart`. A check that cannot fail proves nothing, so I looked at the real element types first.
- **Limits:** the rule can't tell a meaningful numeric label (year as integer) from a number; a 2-column result with one number and one text that is not a category (e.g. an id) still gets a bar chart.

## Milestone 7: Test set (2026-12-23)
- **What:** `eval/questions.json` (25 questions: 10 easy, 10 medium, 5 hard, each with `id`, `difficulty`, `notes` flag, `question`, `gold_sql`) and `eval/check_gold.py` (runs every gold query with the read-only user and prints a short result).
- **Method:** each question names its output ("Return one number", "the seller_id and the total price") to avoid the false failures we saw in M3b; fresh questions, none from the tuning set; every gold query run and eyeballed; tie check at every top-N cutoff (no ties).
- **Scoring rules:** fixed before any run, in decision D14 (set-of-rows match, numbers rounded to 2 decimals, labelled failures, three runs, honest split by `notes`).
- **Honesty:** 8 questions depend on prompt notes (flag `notes: true`); sample is small; questions are not from independent users.


## Milestone 8: Evaluation (2026-12-23)
- **Tool:** `eval/run_eval.py` runs a question file through the real pipeline, scores by D14, labels failures, prints accuracy overall / per difficulty / with-vs-without prompt notes, and saves each run to `eval/results/*.json` with a fingerprint of the prompt and the model name. Usage: `python eval/run_eval.py --tag NAME --runs 3 [--file eval/stress_questions.json]`.
- **Scorer tests:** `tests/test_eval_compare.py` (10 tests). A test found a real bug: Python says `True == 1.0`, so a boolean answer would have matched a numeric gold. Booleans are now tagged. A negative control (deliberately wrong answers: off by one, wrong table, extra column, SQL error, DROP, refusal) confirmed the scorer fails what it should.
- **Surprise:** 25/25 on all 3 runs. Instead of celebrating, I checked the scorer (negative control), then wrote a harder 12-question stress set (`eval/stress_questions.json`), froze it in git before running it, and ran it with the unchanged prompt: mean 86.1%.
- **Error analysis:** two repeatable failure patterns (shrinking denominator through an inner join; averaging all gaps instead of first-to-second). Both are subtle reading-of-the-question errors, not syntax or join mistakes. Easy and medium questions: 100%.
- **Prompt round and result:** see D15. After: main 100% (no regression), stress 100% (fitted, so optimistic).
- **Resume number (honest):** about 95% (35.3/37 mean over 3 runs) execution accuracy before the stress-driven fix, on 37 questions across easy/medium/hard.
- **Tests in repo:** 90 passing.

## Milestone 9: README and resume bullets (2026-12-23)
- **README.md:** one-line pitch, architecture diagram, the 4 safety layers (table), results with the honest numbers and caveats, setup in the right order (Kaggle data, `.env`, schema, load, read-only user), run commands, layout, decisions, limitations, future work.
- **docs/RESUME_BULLETS.md:** 3 bullets using only verified numbers (95.5% over 37 questions, 90 tests, ~1.55M rows, 15 decisions), what can and cannot be claimed, and a 30-second pitch.
- **Facts checked against the repo before writing:** test count (90), env variable names (9), file list, row count (sum of the 9 loaded tables = 1,550,922; earlier I had said 1.7M, which was wrong).
