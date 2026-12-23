# Chat with your database

Ask questions about a PostgreSQL database in plain English and get back a table, a chart and the SQL that produced it.
Built with Python, PostgreSQL, SQLAlchemy, `sqlglot`, Google Gemini and Streamlit, on the public
[Olist Brazilian e-commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (about 100,000 orders, 9 tables).

> **Privacy by design:** the LLM sees only the table *structure* (names, types, keys), never the rows.
> **Safety by design:** the model's SQL is never trusted. Four independent layers stand between it and your data.

![The app answering "What are the top 5 product categories by revenue?" with a bar chart, a table and the SQL](docs/screenshot.png)

**Example questions:** "Which 5 states have the most customers?", "How many orders were placed in each month of 2017?",
"What are the top 5 product categories by revenue, in English?"

## How it works

```
 Question ──► Streamlit app ──► pipeline.py
                                  1. read the table structure (metadata only)      ◄── PostgreSQL
                                  2. build the prompt: structure + notes + question
                                  3. ask the LLM for ONE SQL query                 ──► Gemini API
                                  4. validate the SQL (parser, not regex)          ── reject unless 1 safe SELECT
                                  5. run it as a read-only user, with timeout
                                     and row cap                                   ──► PostgreSQL (data stays here)
                                  6. on a database error: retry ONCE, showing the
                                     model its own error message
                                  ▼
                       table + automatic chart + the SQL that was run
```

Each step is its own small module in `src/`, so each can be tested alone (the pipeline tests use a fake LLM).

## The four safety layers

An LLM writes text, and text can be wrong or manipulated. So nothing it writes runs until it passes every layer:

| # | Layer | Where | What it stops |
|---|---|---|---|
| 1 | **Parser-based validator** | `src/validator.py` | Anything that is not exactly one SELECT on the 9 allowed tables: `DROP`, multiple statements, `SELECT INTO`, a `DELETE` hidden inside a `WITH`, system tables (`information_schema`, `pg_*`), side-effect functions (`pg_sleep`, ...) |
| 2 | **Read-only database user** | `sql/create_readonly_user.sql` | Any write, even if layer 1 has a bug. The role has `SELECT` privilege only (least privilege) |
| 3 | **Statement timeout** | `src/executor.py` + the role | Runaway queries (10 s) |
| 4 | **Row cap** | `src/executor.py` | Huge results (1000 rows, streamed, with a "truncated" notice) |

The validator parses the SQL with `sqlglot` instead of searching for words, so a column called `updated_at` or the text `'DROP TABLE'`
inside a string is not blocked, while `TRUNCATE`, `SELECT ... INTO` and `pg_sleep()` are. Validator rejections are never retried.
56 of the 90 tests cover these layers (accepted and attack queries), including tests that send writes straight to PostgreSQL to prove the database itself refuses them.

## Results

Accuracy is **execution accuracy**: the model's SQL and a hand-written "gold" SQL are both run, and the answer counts as correct only if
the result rows match (row order and column names ignored, numbers rounded to 2 decimals). Comparing SQL text would wrongly fail
correct answers written differently. The scoring rules were fixed before the first run ([decision D14](decision.md)); each set was run 3 times,
because the model is not fully deterministic even at temperature 0.

| Question set | Prompt v1 (before) | Prompt v2 (after one fix round) |
|---|---|---|
| **Main set**, 25 questions (10 easy, 10 medium, 5 hard) | 100% (25/25 in all 3 runs) | 100% (no regression) |
| **Stress set**, 12 hard questions (frozen in git before running) | **86.1%** mean (83.3% to 91.7%) | 100% *(fitted, see below)* |
| **All 37 questions, before any fix** | **95.5%** mean (36/37, 35/37, 35/37) | |

- **Failure analysis.** Easy and medium questions were never missed. The two repeatable failures were subtle readings of the question: a
  "percentage of *all* orders" whose denominator shrank because of an inner join to reviews, and "days between the first and second order"
  computed as an average over all pairs of orders. Neither was a syntax or join error.
- **How to read the "after" column.** The two general prompt rules added in v2 were written from the stress-set failures, so 100% on that set
  only shows those two patterns are fixed. It is not a measure of generalisation. The 95.5% figure, measured before any fix, is the number to trust.
  Details: [decision D15](decision.md).
- **Limits.** 37 questions is a small sample (one question is about 2.7 points). The questions were written by the author, not by independent
  users. One model was used: `gemini-3.5-flash-lite` (larger Flash models were frequently overloaded on the free tier).
  Eight main-set questions depend on hand-written notes in the prompt (status values, "customer" = unique person, the English-category join);
  all of them passed. A different database would need its own notes.

## Setup (Windows, PowerShell)

Requirements: Python 3.12, PostgreSQL 17, a [Gemini API key](https://aistudio.google.com/apikey), the dataset from Kaggle.

```powershell
git clone https://github.com/AditiJPandya/Chat-with-db.git
cd Chat-with-db
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

1. **Data.** Download the Olist dataset from Kaggle and put the 9 CSV files in a `data/` folder (git-ignored).
2. **Configuration.** Copy `.env.example` to `.env` and fill in `GEMINI_API_KEY`, `GEMINI_MODEL` (a Gemini Flash model your key can use)
   and `DB_ADMIN_PASSWORD`. Leave the `DB_READONLY_*` password for step 4. Secrets live only in `.env`, which is git-ignored.
3. **Database** (run from the project root; `psql` is in `C:\Program Files\PostgreSQL\17\bin`):
   ```powershell
   psql -U postgres -h localhost -c "CREATE DATABASE olist"
   psql -U postgres -h localhost -d olist -v ON_ERROR_STOP=1 -f sql/schema.sql
   psql -U postgres -h localhost -d olist -v ON_ERROR_STOP=1 -f sql/load.sql
   ```
4. **Read-only user.** Choose a password, put it in `.env` as `DB_READONLY_PASSWORD`, then:
   ```powershell
   psql -U postgres -h localhost -d olist -v ro_password=YOUR_PASSWORD -f sql/create_readonly_user.sql
   ```
   The app only ever connects as this user. The admin account is for setup only.

## Run

```powershell
python -m streamlit run app.py          # the web app
python -m pytest tests -q               # 90 tests (database tests need the read-only user)
python eval/run_eval.py --tag mine --runs 3                                    # main question set
python eval/run_eval.py --file eval/stress_questions.json --tag stress --runs 3  # stress set
```

## Project layout

```
app.py                  Streamlit front end (thin: all logic lives in src/)
src/schema.py           table structure -> compact text for the LLM (metadata only)
src/prompts.py          system rules + domain notes + prompt builders
src/llm.py              the ONLY file that talks to Gemini (swap provider = edit this file)
src/validator.py        layer 1: sqlglot-based safety check
src/executor.py         layers 3 and 4: timeout + row cap, read-only transaction
src/pipeline.py         question -> SQL -> validate -> run -> table, with one retry
src/charts.py           rule for when a result is drawn as a chart
sql/                    schema.sql (PK/FK), load.sql, create_readonly_user.sql
eval/                   questions.json, stress_questions.json, run_eval.py, results/
tests/                  validator attacks, database safety, pipeline (fake LLM), charts, scorer
decision.md             15 design decisions: what was chosen, why, and what was given up
docs/                   plan, learning log, interview Q&A
```

## Design decisions worth knowing

Every significant choice is recorded in [decision.md](decision.md) with its trade-offs. A few:
the LLM sees schema only (D3); the SQL is parsed, not pattern-matched (D6); real primary and foreign keys so the model can join correctly (D7);
execution accuracy over SQL-text matching (D8); exactly one retry (D11); fixed scoring rules before the first run (D14).

## Limitations

- Built for one dataset: the prompt notes (D13) are hand-written for Olist and would need rewriting for another database.
- Vague questions get the model's most reasonable interpretation. The SQL is shown so the user can check it, but there is no plain-language explanation of the interpretation.
- No chat history or follow-up questions, no user accounts, no per-user access control: anyone using the app can read all 9 tables.
- The 10-second timeout is the only protection against a legal but very expensive query.
- Free-tier Gemini returns temporary 429/503/504 errors. The app retries briefly, then shows a friendly message.

## Future improvements

Follow-up questions with conversation memory, a one-line explanation of how the model interpreted a vague question, query cost estimation
before running (`EXPLAIN`), few-shot examples chosen by similarity to the question, a larger evaluation set written by independent users,
comparison across several models, and deployment (Docker).

## License

MIT. See [LICENSE](LICENSE).
