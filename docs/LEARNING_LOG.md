# Learning Log

Plain-language record of what we did at each step and why. Read this top to bottom before an interview.

## Milestone P — Planning (2026-12-22)
- **What:** Defined the project, split it into 10 small milestones over 14 days (see `PLAN.md`), and recorded 12 design decisions (see `../decision.md`).
- **Why plan first:** an NL-to-SQL app has several moving parts (database, LLM, safety, UI, evaluation). Deciding the contracts between them up front (e.g. "`llm.py` exposes one function", "the validator allows one SELECT") means each milestone can be built and tested alone.
- **Key idea:** the app is a *pipeline*: question → schema+prompt → LLM → validate → execute → display. Each stage is a separate file so it can be tested separately.
- **Environment found:** Windows 11, Python 3.12.10, Git 2.56, PostgreSQL 17 (service running; `psql` not yet on PATH).

## Milestone 0 — Setup (2026-12-22)
- **What:** created `.venv` and installed `python-dotenv` + `google-genai`; confirmed `psql` 17.12 works (full path, not on PATH yet); reset the forgotten `postgres` password; created `.env` (key, model, DB password); ran `src/hello_gemini.py` and got "hello" from `gemini-3.8-flash`; `git init`, first commit, pushed to https://github.com/AditiJPandya/Chat-with-db.
- **Password reset:** `pg_hba.conf` controls who may connect and how. We temporarily set localhost rules to `trust` (no password), restarted the service, set a new password with `\password postgres`, then restored the original `scram-sha-256` rules and restarted again. Always keep the "no password" window short.
- **Model choice:** web pages disagreed on the current Gemini model, so we asked the API itself (`client.models.list()`) which models the key can use. Picked a Flash model (small, fast, cheap).
- **Slip to remember:** secrets were typed into `.env.example` (the committed template). Fixed before the first commit: copied to `.env`, blanked the template, scanned staged files for the secret values.
- **Git:** identity set per-repo with the GitHub noreply email so the real email is not in public history.
- **Key ideas:** virtual env isolates dependencies; `.env` + `.gitignore` keep secrets local; `.env.example` documents variable names only.
