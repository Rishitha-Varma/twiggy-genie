import os

from pathlib import Path
from dotenv import load_dotenv
from groq import AsyncGroq


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)

if not GROQ_API_KEY:

    raise ValueError(
        "GROQ_API_KEY not found in .env file"
    )


client = AsyncGroq(
    api_key=GROQ_API_KEY
)


async def generate_response(
    messages,
    tools=None
):

    parameters = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": 0.1,
        "max_completion_tokens": 2048
    }

    if tools:

        parameters["tools"] = tools

        parameters["tool_choice"] = "auto"

    response = await client.chat.completions.create(
        **parameters
    )

    return response