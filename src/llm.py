"""The ONLY file that talks to the LLM provider (decision D4).

The rest of the app calls generate_sql(). Switching from Gemini to another
provider means editing this file and nothing else.
"""
import os
import re

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

_client = None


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
    """
    response = _get_client().models.generate_content(
        model=os.environ["GEMINI_MODEL"],
        contents=prompt,
        config=types.GenerateContentConfig(system_instruction=system, temperature=0),
    )
    return clean_sql(response.text or "")
