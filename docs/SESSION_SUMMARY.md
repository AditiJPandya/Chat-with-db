# Session Summary (for resuming in a new chat)

**To resume:** open the folder `C:\Users\aditi\chat-with-your-db` in VS Code, start a new Claude chat there, and say:
"Read docs/SESSION_SUMMARY.md, decision.md and docs/PLAN.md, then continue from the current status."

## Project
Natural-language-to-SQL assistant ("chat with your database"): Python + PostgreSQL + Olist dataset + Gemini + Streamlit. LLM sees schema only, never data. Learner: final-year B.Tech IT student, knows SQL/PostgreSQL/pandas, new to LLM APIs.

## How we work (rules from the user)
- One milestone at a time; user confirms it works before the next.
- Before each milestone: 3-4 lines on what and why; explain new concepts simply.
- On errors: help understand and nudge, don't rewrite everything.
- After every step: ask viva questions, user answers, then correct and explain. Save to `docs/VIVA.md`.
- Log what we did in `docs/LEARNING_LOG.md`; record decisions in `decision.md`.
- Keep v1 simple (~2 weeks). No extra features. At the end: 3 resume bullets with the accuracy number.

## Environment
Windows 11, Python 3.12.10, Git 2.56, PostgreSQL 17 (service running; `psql` at `C:\Program Files\PostgreSQL\17\bin`, not on PATH). User has a Gemini key, Kaggle and GitHub accounts. User does not remember the postgres password (reset help may be needed).

## Status
- Planning milestone: DONE. 12 decisions approved (see decision.md). Plan in docs/PLAN.md.
- **Milestone 0 (setup): DONE (2026-12-22).** .venv + deps installed, postgres password reset (pg_hba.conf restored to scram-sha-256), .env filled (model: gemini-3.8-flash), hello_gemini.py printed "hello", pushed to https://github.com/AditiJPandya/Chat-with-db (git identity = GitHub noreply, per-repo).
- Viva: planning Q1-Q5 and M0 Q1-Q5 done, answers saved in docs/VIVA.md. Weak spots to revisit: pg_hba trust vs scram, .env vs .env.example, noreply email, defence-in-depth layers, execution accuracy.
- **M1a + M1b DONE (2026-12-22):** database/schema `olist`, sql/schema.sql, sql/load.sql, all 9 CSVs loaded and row counts verified. Viva for both saved.
- **M2 DONE (2026-12-22):** src/schema.py (get_engine(user,password), get_schema_text(engine)), ~474 tokens; sqlalchemy + psycopg2-binary installed. M2 viva saved (Q2, Q3, Q5 right).
- **M3a DONE (2026-12-22):** src/llm.py, src/prompts.py, src/try_question.py. .env model is now gemini-3.5-flash-lite (the bigger flash models gave 503/504 all day; two API keys tried). User found: off-topic question gives SQL-shaped text; model queried information_schema (not in schema).
- **M3b DONE (2026-12-22):** tuned prompt (DOMAIN_NOTES, CANNOT_ANSWER, ranking rule), src/tune.py harness, 17/17 on my own 17 questions (optimistic: tuned on the same questions; real number comes in M7/M8). Decision D13 added. M3b viva saved.
- **M4 DONE (2026-12-23):** src/validator.py (sqlglot, tree walk, table allowlist), sql/create_readonly_user.sql (role olist_readonly; password in .env as DB_READONLY_PASSWORD), src/executor.py (run_query: timeout + read-only + 1000-row cap, QueryResult), 56 pytest tests (tests/). M4 viva saved (weak: all but Q1).
- **M5 DONE (2026-12-23):** src/pipeline.py (answer(question, schema_text, engine, llm=...) -> PipelineResult with status ok/cannot_answer/unsafe/db_error/llm_error), llm.py raises LLMError after 3 attempts on 429/503/504, 66 tests pass, try_question.py is the terminal front end (read-only user). M5 viva saved.
- **M6a DONE (2026-12-23):** app.py (Streamlit; run `.\.venv\Scripts\python.exe -m streamlit run app.py`): form, table, SQL expander, status messages, cache_resource + session_state. Tested with AppTest and a health check. M6a viva saved.
- **M6b, M7, M8 DONE (2026-12-23).** Charts (src/charts.py, 14 tests), 25-question set (eval/questions.json, rules D14), stress set (eval/stress_questions.json), eval/run_eval.py, results in eval/results/. Decisions D14 and D15. Honest numbers: main 25/25 x3; stress 86.1% before the prompt round, 100% after (fitted); pre-tuning mean over 37 questions = 95.5%. Model used: gemini-3.5-flash-lite. 90 tests pass.
- **Viva questions are DEFERRED to the very end of the project (user request).** Pending: M6b (4 questions) and M7 (5 questions), plus M8 questions to write. Weak spots to revise: temperature/non-determinism, strict execution matching, prompt rules vs enforcement, pg_hba trust vs scram, defence in depth, why parse not regex.
- **M9 DONE (2026-12-23):** README.md (diagram, safety layers, honest results, setup, run, limits, future work) and docs/RESUME_BULLETS.md (3 bullets + what can/cannot be claimed + pitch).
- **Next: the deferred VIVA round** (all pending questions: M6b, M7, M8 + weak spots), then optional polish: screenshot in README, LICENSE, a fresh-clone setup test.
- Weak spots to revise: temperature/non-determinism, strict execution matching, prompt rules vs enforcement, pg_hba trust vs scram.
- Note: `psql` is still not on PATH; use full path `C:\Program Files\PostgreSQL\17\bin\psql.exe`.
## Next milestones
M1a tables with PK/FK (Day 2), M1b load CSVs (Day 3), M2 schema extractor, M3 prompt + LLM, M4 safety layer, M5 executor + retry, M6 Streamlit, M7 test set of 25, M8 evaluation, M9 README + resume bullets. Details in docs/PLAN.md.










