# 2-Week Plan (about 1–2 hours per day; weekends can absorb slippage)

**Rule:** one milestone → you run it → you confirm → viva questions → next.

| Day | Milestone | What you will have at the end | New concepts |
|-----|-----------|-------------------------------|--------------|
| 1 | **M0 Setup** | Project folder, venv, Git repo + GitHub, `psql` working, `.env`, one successful "hello" call to the LLM API | virtual env, env vars/secrets, API key, git basics |
| 2 | **M1a Database + tables** | Database `olist`, tables created with PK/FK from a `schema.sql` file | DDL, primary/foreign keys, data types, composite keys |
| 3 | **M1b Load data** | All 9 CSVs loaded; row counts match the CSVs; a few sanity queries | `COPY`, pandas loading, data-quality surprises |
| 4 | **M2 Schema extractor** | `schema.py`: prints the schema as clean text for an LLM | SQLAlchemy `inspect`, why LLMs need schema |
| 5 | **M3a Prompt + LLM call** | `llm.py` + `prompts.py`: question in → SQL string out | prompt structure, system vs user message, temperature, stripping markdown fences |
| 6 | **M3b Prompt tuning** | Try ~10 questions by hand in the terminal; improve prompt (sample rows, value hints) | few-shot examples, hallucinated columns |
| 7 | **Buffer / catch-up** | Review, fix, rest | — |
| 8 | **M4 Safety layer** | `validator.py` (sqlglot) + read-only DB user + timeout + row limit, with unit tests that try to attack it | SQL injection, least privilege, `statement_timeout`, pytest |
| 9 | **M5 Executor + retry** | `pipeline.py`: question → SQL → validate → run → DataFrame; one retry on error | error handling, retry with feedback |
| 10 | **M6a Streamlit basics** | Question box, SQL shown, results table | Streamlit rerun model, `st.session_state` |
| 11 | **M6b Charts + polish** | Auto chart when suitable, friendly errors | chart-selection rule |
| 12 | **M7 Test set** | `eval/questions.json`: 25 questions with gold SQL (10 easy, 10 medium, 5 hard) | writing good test cases, gold answers |
| 13 | **M8 Run evaluation** | `eval/run_eval.py` → accuracy % + failure table; one round of prompt improvement; re-run | execution accuracy, error analysis |
| 14 | **M9 README + resume** | Full README (diagram, setup, results, limitations, future work) + 3 resume bullets | documentation |

## Folder structure (we build it up gradually, not all at once)
```
chat-with-your-db/
├── decision.md          # why we chose what we chose
├── README.md            # final public-facing doc (written at the end)
├── docs/
│   ├── PLAN.md          # this file
│   ├── LEARNING_LOG.md  # what we did each step, in plain words
│   └── VIVA.md          # interview questions + answers per milestone
├── sql/                 # schema.sql, create_readonly_user.sql
├── src/                 # schema.py, llm.py, prompts.py, validator.py, pipeline.py
├── app.py               # Streamlit
├── eval/                # questions.json, run_eval.py, results
├── tests/               # validator tests
├── data/                # CSVs (git-ignored)
├── .env / .env.example
└── requirements.txt
```

## Architecture (text diagram)
```
User question
     │
     ▼
 Streamlit UI ──► pipeline.py
                    │ 1. get schema text (schema.py)      ◄── PostgreSQL (metadata only)
                    │ 2. build prompt (prompts.py)
                    │ 3. call LLM (llm.py)                ──► LLM API  (sees schema + question ONLY)
                    │ 4. validate SQL (validator.py)      ── reject unless 1 SELECT
                    │ 5. run with read-only user,
                    │    timeout + row limit              ──► PostgreSQL (real data stays here)
                    │ 6. on DB error: retry once with error message
                    ▼
            DataFrame + SQL text ──► table (+ chart) in UI
```

## Out of scope for v1 (listed so we don't drift)
Chat history/follow-up questions, multi-database support, user login, caching, query explanation, fine-tuning, vector search over schema, Docker/deployment.
