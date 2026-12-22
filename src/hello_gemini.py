"""Milestone 0: prove that we can call Gemini from Python. Throwaway script."""
import os

from dotenv import load_dotenv
from google import genai

load_dotenv()  # reads .env and puts its values into os.environ

api_key = os.environ["GEMINI_API_KEY"]
model = os.environ["GEMINI_MODEL"]

client = genai.Client(api_key=api_key)
response = client.models.generate_content(
    model=model,
    contents="Reply with exactly one word: hello",
)
print(response.text)
