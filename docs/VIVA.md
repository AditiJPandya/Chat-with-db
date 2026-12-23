# Viva Question Bank

After each milestone: I ask questions, you answer in chat, then I correct you and add notes here.
**Try to answer before reading the answer key.**

---

## Milestone P â€” Planning

**Q1. Why do we send only the schema to the LLM and not the data?**
> Privacy (real tables hold customer data that shouldn't leave the system), cost (data = many tokens), and it's enough: to write SQL the model needs structure, not values. Trade-off: it can't know exact values (e.g. status strings), so optional sample rows / value hints may be added.

**Q2. The LLM can generate any text. Name the layers that stop a malicious or wrong query from hurting the database.**
> (1) Parse-based validator: single SELECT only. (2) Read-only DB user (least privilege) â€” database itself refuses writes. (3) `statement_timeout`. (4) Row limit. If one layer fails, the next still protects us = defence in depth.

**Q3. Why validate with a SQL parser instead of checking if the text contains "DROP" or "DELETE"?**
> Regex gives false positives (column `deleted_at`, string literal 'drop') and false negatives (comments, casing, `;` tricks). A parser reads the actual structure, so we can say "this is exactly one SELECT statement".

**Q4. How will we measure whether the app is "accurate"? Why not compare SQL text?**
> Execution accuracy: run the generated SQL and the gold SQL, compare result sets. Different SQL strings can produce identical correct answers, so text comparison would punish correct answers.

**Q5. Why does `llm.py` hide the provider behind one function?**
> Separation of concerns / replaceability: the rest of the app calls `generate_sql()`; switching Gemini â†” OpenAI â†” Anthropic touches one file.

### Your answers and feedback (2026-12-22)
- **Q1 â€” Partly right.** You got privacy. Sharpen it: data sent to a third-party API leaves our control, and free tiers may use prompts for improvement. Missing: cost (data = tokens) and that schema is *enough* to write SQL. Also name the trade-off (LLM can't see actual values).
- **Q2 â€” Didn't know.** See answer key above: validator â†’ read-only user â†’ timeout â†’ row limit.
- **Q3 â€” Right idea, wrong layer.** Yes, DML/DDL can destroy data. But the question was *why a parser, not text search*: text search misses/overblocks (`deleted_at` column, comments, casing). Note the term: INSERT/UPDATE/DELETE are DML; DROP/ALTER are DDL.
- **Q4 â€” Didn't know.** See answer key above (execution accuracy).
- **Q5 â€” Didn't know.** See answer key above (replaceability).

---

## Warm-up (before M0)

**Q. Why keep the API key in `.env` and not in the Python code?**
> Code gets committed to Git and pushed to GitHub, where it becomes public (and stays in history even if deleted later). Anyone with the key can use your quota or bill. `.env` is listed in `.gitignore`, so it never leaves your machine; we commit `.env.example` (variable names only, no values). Code reads it at runtime via `os.environ` / python-dotenv. Rotate (regenerate) a key immediately if it ever leaks.

**Your answer:** "to not show it to the public" â€” Correct. Add the *how*: `.gitignore` + `.env.example`, and that Git history keeps leaked keys even after deletion.

---
<!-- Later milestones are appended below by Claude after each step -->

## Milestone 0 â€” Setup

**Q1. Why do we create a `.venv` instead of `pip install` globally?**
> Isolation: each project gets its own library versions, so projects don't break each other, and `requirements.txt` can reproduce the exact setup on another machine.

**Q2. Why did we restore `pg_hba.conf` to `scram-sha-256` after the password reset?**
> `trust` lets anyone on the machine log in as `postgres` with no password. It was only a temporary trick to get in and set a new password. `scram-sha-256` is the secure password check (the password is never sent or stored in plain text).

**Q3. Why is the real key in `.env` but not in `.env.example`? What goes wrong otherwise?**
> `.env` is git-ignored and stays on your machine. `.env.example` is committed and public, so a real key there is published; Git history keeps it even after deletion, and others could use your quota. Fix = rotate the key.

**Q4. Why did we ask the API for the model list instead of trusting a web page?**
> Docs pages and caches go out of date or disagree. The API reports exactly which models this key can call right now.

**Q5. Why set the git email to a noreply address?**
> Commits in a public repo permanently show the author email. The noreply address keeps the real one private while GitHub still links commits to your account.

### Your answers and feedback
_(waiting for your answers â€” write them in chat and I'll fill this in)_

---


## Milestone 1a: Database and tables

**Q1. Primary key vs foreign key?**
> PK: uniquely identifies each row in its own table. FK: a column that must match an existing PK/unique value in another table; the database enforces it (no order for a non-existent customer). In the child table the FK column is usually not a key itself.

**Q2. Why can't `order_id` alone be the PK of `order_items`?**
> One order has several items, so `order_id` repeats. `(order_id, order_item_id)` is unique = composite key.

**Q3. Why are zip codes `TEXT`, not `INTEGER`?**
> They are labels, not numbers. Leading zeros (`01310`) would be lost as integers, and you never do arithmetic on them. Rule: if you wouldn't add or average it, store it as text.

**Q4. Why no FK from `products` to the category translation table?**
> Some product categories are missing from the translation table. A FK would reject valid rows during loading. Real data is messy; a constraint that rejects valid data does more harm than good.

**Q5. How do FKs help the LLM?**
> They tell the model exactly which columns join which tables (`orders.customer_id` = `customers.customer_id`), so it doesn't guess joins. Fewer guessed joins = fewer wrong queries.

### Your answers and feedback (2026-12-22)
- **Q1: Mostly right.** PK correct. Sharpen FK: must match an existing PK/unique value in another table, enforced by the DB.
- **Q2: Right.**
- **Q3: Didn't know.** See answer key.
- **Q4: Didn't know.** See answer key.
- **Q5: Right idea.** Add: tells the LLM which columns to JOIN on.

---

## Milestone 1b: Loading data

**Q1. Why load tables in a specific order?**
> Foreign keys: a child row (`order_items`) must point to existing parent rows (orders, products, sellers). Parents first, then children, otherwise PostgreSQL raises an FK violation.

**Q2. Why `FORCE_NULL`? What happens without it?**
> Olist writes empty values as quoted `""`. PostgreSQL reads that as an empty string, not NULL. Timestamp/number columns can't hold an empty string, so the load fails with "invalid input syntax". `FORCE_NULL (cols)` converts `""` to NULL.

**Q3. Why compare with a CSV parser's row count, not the line count?**
> Review comments contain line breaks inside quotes, so a row can span several lines. Line count gave 104,164; the true row count is 99,224. A parser understands quoting, so its count is the trustworthy one.

**Q4. 2,965 orders have no delivery date: bug?**
> Not by itself. Verify by grouping by a related column: non-delivered statuses (shipped, invoiced, canceled...) should have no delivery date. Only 8 *delivered* orders lack one; those are source-data quirks, not load errors.

**Q5. All statuses are lowercase; the LLM sees only the schema. What goes wrong? Two fixes?**
> It may write `'Delivered'` or `'DELIVERED'`, returning 0 rows with no error. Fixes: (a) include distinct values of low-cardinality columns in the prompt; (b) include 2-3 sample rows per table. (Trade-off noted in D3.)

### Your answers and feedback (2026-12-22)
- **Q1: Right direction.** Missing the reason: foreign keys.
- **Q2: Didn't know.** See key.
- **Q3: Didn't know.** See key.
- **Q4: Good reasoning.** Next step: group by status to check the NULLs make sense (8 delivered orders without a date are the oddities).
- **Q5: Didn't know.** See key. We test this in M3b.

---

## Milestone 2: Schema extractor

**Q1. What does `inspect(engine)` give us that we'd otherwise write by hand?**
> It runs the metadata queries for us. By hand we'd query `information_schema.columns`, `table_constraints`, `key_column_usage`, etc. and join them; those differ per database. SQLAlchemy hides that, so the same code works on other databases (D5).

**Q2. Why send the schema as text? What if we send nothing?**
> The LLM only knows what's in the prompt. Without the schema it invents table/column names (hallucination) and the SQL fails or answers wrongly.

**Q3. Why could the old composite-PK output mislead?**
> Two lines marked PRIMARY KEY look like two separate unique keys. The key is the PAIR `(order_id, order_item_id)`; `order_id` alone repeats. A wrong assumption of one row per order leads to bad joins and double counting.

**Q4. A question where the model struggles because of what the schema text lacks?**
> "Top 5 product categories by revenue, in English." English names are in `product_category_name_translation`, but there is no FK from `products`, so the schema never says the two columns join. The model may return Portuguese names or guess. Fix: a manual join hint in the prompt (M3b).

**Q5. Does `schema.py` break "LLM never sees data"?**
> No. It reads only metadata (names, types, keys), never rows. (Column names themselves can be sensitive in some DBs, so the claim is "no row data leaves".)

### Your answers and feedback (2026-12-22)
- **Q1: Didn't know.** See key.
- **Q2: Right.**
- **Q3: Right.** Add the consequence: miscounts/double counting.
- **Q4: Didn't know.** Key insight: dropping the FK in M1a means the model needs a prompt hint.
- **Q5: Right.**

---

## Milestone 3a: Prompt and LLM call

**Q1. System message vs user message?**
> System message = standing rules from the developer, the same for every request (role, "return one SELECT, no explanation"). User message = this request's content (schema + question). Models weigh the system message more strongly, so rules go there.

**Q2. Why temperature 0? What would higher do?**
> Temperature controls randomness. 0 = always the most likely answer, so the same question gives the same SQL. Higher = more varied output; the same question could yield different SQL per run, and evaluation numbers would not be repeatable.

**Q3. Why strip the ```sql fences?**
> Models wrap code in markdown fences. PostgreSQL would see backticks and raise a syntax error. `clean_sql` leaves only the query.

**Q4. Why is all Gemini code in `llm.py`?**
> Replaceability: switching provider means editing one file (D4).

**Q5. Gemini returns 503/504. What should a real app do?**
> Timeout (don't hang), retry with backoff for transient errors, fall back to another model, and show a friendly error instead of crashing.

### Findings from the user's own experiments
- "What is the weather?" -> the model returned SQL-shaped text saying the schema has no weather data. Needs an explicit "cannot answer" outcome (M3b).
- "What is a primary key?" -> the model queried `information_schema.table_constraints`, a table NOT in the schema text. A prompt rule is only a request; the validator needs a table allowlist (M4). Defence in depth again.

### Your answers and feedback (2026-12-22)
- **Q1: Not quite.** Not "well-trained": it is the developer's standing rules; the user message is the per-request content.
- **Q2: Didn't know.** See key.
- **Q3: Didn't know.** See key.
- **Q4: Right.**
- **Q5: Half right.** Fallback model (yes). Missing: timeout, retry with backoff, friendly error.

---

## Milestone 3b: Prompt tuning

**Q1. Repeat customers scored 0. Cause and fix?**
> There were two IDs and the model used the wrong one: `customer_id` is generated per ORDER, so it never repeats; `customer_unique_id` identifies the person. The schema doesn't say which is which. Fixed with domain notes in the prompt (D13).

**Q2. Temperature 0 still gave different answers on different runs. What does that mean for reporting accuracy?**
> Temperature 0 is very consistent, not perfectly deterministic. One run is a sample, not a fact: run the evaluation more than once or report an approximate figure (e.g. "about 85-90%").

**Q3. Four "failures" in the tuned run were not wrong SQL. Why? How to avoid in the test set?**
> Execution matching is strict, so ambiguity creates false failures: different output columns, different value formats (month `1.0` vs `'2017-01'`), ambiguous words ("customers" = rows or people). Write each test question to name its output columns and make the gold query agree.

**Q4. Does listing `order_status` values break D3?**
> Doesn't: only 8 allowed values of one column are shared; no row data (no customer, order, price, date). Bends it: they come from database contents, not structure. Acceptable only for low-cardinality, non-sensitive columns; recorded deliberately as D13.

**Q5. Why is "never query information_schema" in the prompt not enough?**
> A prompt rule is a request, not a guarantee: the model can ignore it or be tricked by the user's text (prompt injection). The real control must be outside the model: validator with a table allowlist (M4), plus read-only user and timeout. Defence in depth.

### Your answers and feedback (2026-12-22)
- **Q1: Partly right.** Not missing: two IDs exist, the model picked the per-order one. Fixed in the prompt notes.
- **Q2: Didn't know.** See key.
- **Q3: Didn't know.** See key.
- **Q4: Good start.** Needs both sides of the argument (see key).
- **Q5: Didn't know.** See key: rules in prompts are requests, so enforce outside the model.

---

## Milestone 4: Safety layer

**Q1. `WITH a AS (DELETE ... RETURNING *) SELECT * FROM a` starts with SELECT. How is it still caught?**
> The parser builds a tree; we walk EVERY node and reject any node whose TYPE is Delete/Insert/Drop/etc. The DELETE sits inside the WITH inside the SELECT, so the walk finds it. We check node types, not words (so `deleted_at` is not blocked).

**Q2. Why parse instead of searching for words? One example of each failure.**
> False positive: a column `updated_at`, or 'DROP TABLE' inside a string literal, contains the words but is harmless. False negative: a word list misses what it didn't think of: `TRUNCATE`, `SELECT ... INTO evil`, `pg_sleep(100)`, `COPY ... PROGRAM`. A parser knows the structure ("exactly one SELECT").

**Q3. "read-only" is a session setting the user could turn off. Why is the DB still safe?**
> Because the role was granted only SELECT. PostgreSQL answers "permission denied" to any write whether the setting is on or off (tested). Least privilege: give an account only what it needs.

**Q4. Six "database refuses writes" tests passed while the connection was broken. What was wrong?**
> They only checked that SOME error occurred, and a syntax error from my own code counted. The fix: match the REASON ("read-only transaction", "permission denied") and send writes straight to PostgreSQL, bypassing our code. A test must be able to fail for the right reason.

**Q5. One thing the safety layer does NOT protect against?**
> Wrong answers (safe != correct; that is what the evaluation measures); expensive-but-legal queries (only the 10 s timeout limits them); the user can read everything in the 9 allowed tables (no per-user access control); the role can still read system catalogs (only the validator allowlist blocks that).

### Your answers and feedback (2026-12-23)
- **Q1: Half right.** Outcome right; method wrong: it checks node TYPES in a parse tree, not the word "delete".
- **Q2: Didn't know.** See key.
- **Q3: Didn't know.** See key (privileges, not the setting).
- **Q4: Didn't know.** See key.
- **Q5: Didn't know.** See key.

---

## Milestone 5: Pipeline and retry

**Q1. Retry on a database error, but not on a validator rejection. Why?**
> A database error is a mistake the model can fix when shown the message ("column does not exist"). A validator rejection is a safety decision: retrying would let the model keep trying variations until one slips past, like letting an attacker guess repeatedly. Safety rejections are final. (Gemini 503/429 errors are separate: retried inside `llm.py`.)

**Q2. Why only ONE retry (D11)?**
> Cost (more tokens), latency (the user waits), and diminishing returns: if two tries fail, an honest error message beats a third guess. Unlimited retries could also loop forever.

**Q3. What does the `llm=` parameter allow in tests?**
> A FAKE llm with scripted answers (dependency injection): tests are fast, free, don't depend on Gemini being up, and can simulate bad columns, a DROP or an outage on demand.

**Q4. Why the read-only user everywhere, even for reading the schema?**
> Least privilege, and one engine means no code path can reach the admin account even through a future bug. Reading metadata only needs read access.

**Q5. What does the pipeline return for an off-topic question? Why no database access?**
> Status `cannot_answer`, a friendly message, no SQL, empty table. It stops as soon as the model says CANNOT_ANSWER, before validation and execution, so nothing runs.

### Your answers and feedback (2026-12-23)
- **Q1: Partly right.** "Not proper" is right; the real reason is mistake-the-model-can-fix vs safety decision.
- **Q2: Right.** Add latency and diminishing returns.
- **Q3: Didn't know.** Fake LLM / dependency injection.
- **Q4: Right idea.** Add: one engine, no path to admin.
- **Q5: Partly right.** Specific status and the early stop before validation/execution.

---

## Milestone 6a: Streamlit basics

**Q1. Why `st.cache_resource` for the engine and schema?**
> Streamlit reruns the whole script on every interaction. Connecting and reading the schema each time would be slow and wasteful; cache_resource runs it once and reuses the result.

**Q2. What does `st.session_state` do? What goes wrong without it?**
> It is a dictionary that survives reruns. We keep the LAST ANSWER in it (the schema lives in cache_resource). Without it the answer is an ordinary variable: any later interaction reruns the script and the answer disappears.

**Q3. Why show the generated SQL?**
> The model can be wrong and the SQL is the only way to check what was really asked of the database: trust and transparency, catching wrong joins/filters, debugging and demos.

**Q4. Why catch the startup connection error and show a short message?**
> A stack trace is not actionable and can expose internals (host, user names). A clear message ("Is PostgreSQL running?") tells the user what to try.

### Your answers and feedback (2026-12-23)
- **Q1: Right.**
- **Q2: Partly right.** session_state holds the last answer, not the schema; without it the answer vanishes on the next rerun.
- **Q3: Partly right.** Beyond table names: verify, trust, debug.
- **Q4: Not quite.** Not "trained for errors": a friendly, non-leaking message instead of a stack trace.

---

---

## Milestone 6b: Charts (answer key; you said "idk", so these are the model answers)

1. **Why a chart only for some results?** A chart is only honest when the shape of the data fits one: one label column plus one number column. A chart of 8 columns, or of one single number, misleads or says nothing. A wrong chart is worse than no chart.
2. **Two "table only" conditions.** Any of: not exactly 2 columns; no numeric column; fewer than 2 or more than 50 rows; NULL labels; all-null numbers.
3. **Why is the chart rule a pure function?** `choose_chart(df)` takes data and returns a decision; it touches no Streamlit, no database and no LLM. So it can be unit-tested with plain DataFrames (14 tests) without opening a browser.
4. **Why did the first check count 0?** My test looked for the wrong element name. Streamlit's chart element is `vega_lite_chart`. The test passed vacuously because it counted something that never exists. Lesson: a test that cannot fail proves nothing; check it can fail.

## Milestone 7: Test set (answer key)

1. **Fresh vs reused questions?** Reused questions (the 17 used while tuning the prompt) are *fitted*: the prompt was shaped by them, so the score is optimistic. Fresh questions that were never used for tuning measure real, held-out accuracy.
2. **What does the `notes` flag measure?** It marks the 8 questions that can only be answered correctly because of the domain notes in the prompt (for example `customer_unique_id`). It shows how much accuracy depends on hand-written hints rather than on the schema alone.
3. **When is ignoring row order wrong?** When the question asks for an ordering ("top 5 by revenue", "newest first"). Then the same rows in a different order is a wrong answer. For unordered questions, order is arbitrary, so we compare as multisets.
4. **Why tie checks at top-N cutoffs?** If rank 5 and rank 6 have equal values, "top 5" has more than one correct answer, and the gold SQL would randomly disagree with a correct model answer. I checked that no ties sit at any cutoff.
5. **Why 3 runs?** Even at `temperature=0` the model is consistent but not fully deterministic. One run can be lucky; 3 runs give a mean and a range.

## Milestone 8: Evaluation (answer key)

1. **Why distrust 25/25?** A perfect score on easy, assistant-written questions probably means the test is too easy (ceiling effect), not that the system is perfect. It cannot show weaknesses.
2. **Fitted vs held-out?** Fitted = questions that shaped the prompt (score inflated). Held-out = never used for tuning (honest). After the prompt fix, the stress set 12/12 is fitted, because the fix was written from its failures. The 25 held-out questions staying 25/25 shows no regression.
3. **What did the negative control prove?** I fed the scorer 9 deliberately wrong answers and it flagged all 9. So a pass means something: the scorer can fail.
4. **The `True == 1.0` bug.** In Python `True == 1` is true, so a boolean answer and the number 1 were counted as equal. A test found it. Fix: tag booleans as `("bool", v)` before comparing.
5. **Which number can you claim?** 95.5% mean over 37 questions, 3 runs each, before the fix round. Not "100%". Limits: small sample, questions written by the assistant, one model.

## Weak spots (answer key)

- **Temperature / non-determinism:** `temperature=0` makes the model pick the most likely token every time, so output is very consistent, but GPU arithmetic and server changes can still vary it. Never assume identical output.
- **Strict result matching:** we compare *results*, not SQL text, because many different SQLs are correct. Numbers are rounded to 2 decimals. Strict = same rows, same values.
- **Prompt rules vs enforcement:** a prompt rule ("only SELECT") is a request, and the model can ignore it or be tricked. Enforcement (validator, read-only role) cannot be argued with. Never rely on the prompt for security.
- **`trust` vs `scram-sha-256` in pg_hba.conf:** `trust` lets anyone connect without a password, so I set it only temporarily to reset the password, then restored `scram-sha-256` (password hashed, never sent in clear).
- **Defence in depth:** several independent layers (validator, read-only role, timeout, row cap), so one failing does not break security. Tested: with the validator bypassed, PostgreSQL itself still refuses writes.
- **Why parse, not regex:** a regex can be fooled by a comment, a string, or a `DELETE` hidden in a CTE. A parser (sqlglot) builds the real tree, and we walk every node.
- **`.env` vs `.env.example`:** `.env` holds real secrets and is git-ignored. `.env.example` is the committed template with blank values, so others know which variables to set.
- **noreply email:** commits carry a public email; the GitHub noreply address keeps the real one private.

