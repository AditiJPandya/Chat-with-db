# Viva Question Bank

After each milestone: I ask questions, you answer in chat, then I correct you and add notes here.
**Try to answer before reading the answer key.**

---

## Milestone P — Planning

**Q1. Why do we send only the schema to the LLM and not the data?**
> Privacy (real tables hold customer data that shouldn't leave the system), cost (data = many tokens), and it's enough: to write SQL the model needs structure, not values. Trade-off: it can't know exact values (e.g. status strings), so optional sample rows / value hints may be added.

**Q2. The LLM can generate any text. Name the layers that stop a malicious or wrong query from hurting the database.**
> (1) Parse-based validator: single SELECT only. (2) Read-only DB user (least privilege) — database itself refuses writes. (3) `statement_timeout`. (4) Row limit. If one layer fails, the next still protects us = defence in depth.

**Q3. Why validate with a SQL parser instead of checking if the text contains "DROP" or "DELETE"?**
> Regex gives false positives (column `deleted_at`, string literal 'drop') and false negatives (comments, casing, `;` tricks). A parser reads the actual structure, so we can say "this is exactly one SELECT statement".

**Q4. How will we measure whether the app is "accurate"? Why not compare SQL text?**
> Execution accuracy: run the generated SQL and the gold SQL, compare result sets. Different SQL strings can produce identical correct answers, so text comparison would punish correct answers.

**Q5. Why does `llm.py` hide the provider behind one function?**
> Separation of concerns / replaceability: the rest of the app calls `generate_sql()`; switching Gemini ↔ OpenAI ↔ Anthropic touches one file.

### Your answers and feedback (2026-12-22)
- **Q1 — Partly right.** You got privacy. Sharpen it: data sent to a third-party API leaves our control, and free tiers may use prompts for improvement. Missing: cost (data = tokens) and that schema is *enough* to write SQL. Also name the trade-off (LLM can't see actual values).
- **Q2 — Didn't know.** See answer key above: validator → read-only user → timeout → row limit.
- **Q3 — Right idea, wrong layer.** Yes, DML/DDL can destroy data. But the question was *why a parser, not text search*: text search misses/overblocks (`deleted_at` column, comments, casing). Note the term: INSERT/UPDATE/DELETE are DML; DROP/ALTER are DDL.
- **Q4 — Didn't know.** See answer key above (execution accuracy).
- **Q5 — Didn't know.** See answer key above (replaceability).

---

## Warm-up (before M0)

**Q. Why keep the API key in `.env` and not in the Python code?**
> Code gets committed to Git and pushed to GitHub, where it becomes public (and stays in history even if deleted later). Anyone with the key can use your quota or bill. `.env` is listed in `.gitignore`, so it never leaves your machine; we commit `.env.example` (variable names only, no values). Code reads it at runtime via `os.environ` / python-dotenv. Rotate (regenerate) a key immediately if it ever leaks.

**Your answer:** "to not show it to the public" — Correct. Add the *how*: `.gitignore` + `.env.example`, and that Git history keeps leaked keys even after deletion.

---
<!-- Later milestones are appended below by Claude after each step -->
