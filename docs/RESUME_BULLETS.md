# Resume bullets (honest numbers, verified against eval/results/)

## The three bullets

- Built a natural-language-to-SQL assistant (Python, PostgreSQL, SQLAlchemy, Gemini, Streamlit) over a 9-table, ~1.55M-row e-commerce
  database; the LLM receives only the table structure, never row data, and the app returns a table, an automatically chosen chart and the SQL it ran.
- Designed four independent safety layers for LLM-generated SQL (sqlglot parse-based validator with table allowlist, SELECT-only database role,
  statement timeout, row cap) and wrote 90 automated tests, including attacks such as a DELETE hidden inside a CTE, SELECT INTO and system-table
  reads; verified the database itself rejects writes even when the validator is bypassed.
- Evaluated with execution accuracy (result sets vs hand-written gold SQL) on 37 questions, 3 runs each: 95.5% mean before the fix round; error
  analysis found two systematic failure patterns (shrinking denominator, nth-event logic), fixed with general prompt rules with no regression on
  the 25 held-out questions; documented 15 design decisions with trade-offs.

## What you can and cannot claim

- CAN say: "95.5% execution accuracy on a 37-question benchmark (3-run mean)". Be ready to say it is a small set written by you, one model, free tier.
- CANNOT say: "100% accuracy". The 100% scores are either on easy questions or on the stress set that the fix was written from (fitted).
- CAN say: "1.5M rows", "90 tests", "4 safety layers", "15 documented decisions".
- If asked "why not higher?": the two failures were subtle readings of the question (denominator, first-to-second), found by a stress set
  written after a perfect first score looked too good to trust.

## 30-second interview pitch

"I built a chat-with-your-database app where the AI only sees the schema, never the data. The interesting part is that I don't trust the AI's
SQL: a parser checks it, the database account can only read, queries have a timeout and a row cap. I measured accuracy by running the model's
SQL against hand-written answers: 95% on 37 questions. When my first test scored 100%, I distrusted it, built a harder set, found two real
failure patterns, and fixed them without overfitting claims."
