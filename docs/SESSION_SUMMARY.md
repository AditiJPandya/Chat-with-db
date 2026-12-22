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
- Viva so far: planning Q1-Q5 (user got Q1, Q3 partly; Q2, Q4, Q5 unknown, answers saved) and the .env warm-up (correct).
- **Current: Milestone 0 (setup), Day 1.** Files created: .gitignore, .env.example, requirements.txt, src/hello_gemini.py.
- M0 steps for the user: (1) create/activate .venv, (2) pip install -r requirements.txt, (3) psql on PATH + login, (4) get Gemini key and model name, (5) copy .env.example to .env and fill it, (6) run src/hello_gemini.py (expect "hello"), (7) git init, commit, push to GitHub (check .env/.venv are not tracked).
- Waiting for: output of steps 3, 6, 7 (or the error). Then log M0 in LEARNING_LOG.md, ask M0 viva questions, add them to VIVA.md.

## Next milestones
M1a tables with PK/FK (Day 2), M1b load CSVs (Day 3), M2 schema extractor, M3 prompt + LLM, M4 safety layer, M5 executor + retry, M6 Streamlit, M7 test set of 25, M8 evaluation, M9 README + resume bullets. Details in docs/PLAN.md.
