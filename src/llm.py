"""The ONLY file that talks to the LLM provider (decision D4).

The rest of the app calls generate_sql() and catches LLMError. Switching from
Gemini to another provider means editing this file and nothing else.
"""
import os
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()

_client = None
RETRYABLE_CODES = {429, 503, 504}  # rate limit, overloaded, timeout: usually temporary
ATTEMPTS = 3


class LLMError(RuntimeError):
    """The AI service failed. The message is safe to show to the user."""


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(
            api_key=os.environ["GEMINI_API_KEY"],
            http_options=types.HttpOptions(timeout=30_000),  # milliseconds: fail, don't hang
        )
    return _client


def clean_sql(text: str) -> str:
    """Strip markdown fences (```sql ... ```) and surrounding whitespace."""
    text = text.strip()
    match = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if match:
        text = match.group(1)
    return text.strip()


def generate_sql(prompt: str, system: str | None = None) -> str:
    """Send the prompt to Gemini and return plain SQL text.

    system: standing rules for the model (system instruction).
    temperature=0: ask for the most likely answer, so results are repeatable.
    Temporary errors (429/503/504) are retried with a short wait, then LLMError.
    """
    config = types.GenerateContentConfig(system_instruction=system, temperature=0)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            response = _get_client().models.generate_content(
                model=os.environ["GEMINI_MODEL"], contents=prompt, config=config
            )
            return clean_sql(response.text or "")
        except errors.APIError as exc:
            if exc.code in RETRYABLE_CODES and attempt < ATTEMPTS:
                time.sleep(3 * attempt)  # wait 3 s, then 6 s
                continue
            if exc.code in RETRYABLE_CODES:
                raise LLMError("The AI service is busy right now. Please try again in a minute.") from exc
            raise LLMError(f"The AI service returned an error ({exc.code}).") from exc
        except Exception as exc:  # network down, DNS failure, timeout...
            if attempt < ATTEMPTS:
                time.sleep(3 * attempt)
                continue
            raise LLMError("Could not reach the AI service. Check your internet connection.") from exc
    raise LLMError("The AI service did not answer.")  # not reached; keeps the function total
