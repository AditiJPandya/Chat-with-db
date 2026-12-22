# Learning Log

Plain-language record of what we did at each step and why. Read this top to bottom before an interview.

## Milestone P — Planning (2026-12-22)
- **What:** Defined the project, split it into 10 small milestones over 14 days (see `PLAN.md`), and recorded 12 design decisions (see `../decision.md`).
- **Why plan first:** an NL-to-SQL app has several moving parts (database, LLM, safety, UI, evaluation). Deciding the contracts between them up front (e.g. "`llm.py` exposes one function", "the validator allows one SELECT") means each milestone can be built and tested alone.
- **Key idea:** the app is a *pipeline*: question → schema+prompt → LLM → validate → execute → display. Each stage is a separate file so it can be tested separately.
- **Environment found:** Windows 11, Python 3.12.10, Git 2.56, PostgreSQL 17 (service running; `psql` not yet on PATH).
