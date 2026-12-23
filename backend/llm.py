import os

from pathlib import Path
from types import SimpleNamespace

from dotenv import load_dotenv
from groq import AsyncGroq

from streaming import emit_event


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
        "max_completion_tokens": 2048,
        "stream": True
    }

    if tools:

        parameters["tools"] = tools

        parameters["tool_choice"] = "auto"

    await emit_event(
        "status",
        {
            "message": "Genie is thinking..."
        }
    )

    stream = await client.chat.completions.create(
        **parameters
    )

    content_parts = []

    tool_calls = {}

    usage = None

    try:

        async for chunk in stream:

            chunk_usage = getattr(
                chunk,
                "usage",
                None
            )

            groq_metadata = getattr(
                chunk,
                "x_groq",
                None
            )

            if chunk_usage is not None:

                usage = chunk_usage

            elif groq_metadata is not None:

                metadata_usage = getattr(
                    groq_metadata,
                    "usage",
                    None
                )

                if metadata_usage is not None:

                    usage = metadata_usage

            if not chunk.choices:

                continue

            delta = chunk.choices[0].delta

            # Stream visible assistant text only.

            if delta.content:

                content_parts.append(
                    delta.content
                )

                await emit_event(
                    "text",
                    {
                        "content": delta.content
                    }
                )

            # Reconstruct streamed tool calls.

            if delta.tool_calls:

                for call in delta.tool_calls:

                    index = call.index

                    if index not in tool_calls:

                        tool_calls[index] = {
                            "id": "",
                            "name": "",
                            "arguments": ""
                        }

                    if call.id:

                        tool_calls[index]["id"] += call.id

                    if call.function:

                        if call.function.name:

                            tool_calls[index]["name"] += (
                                call.function.name
                            )

                        if call.function.arguments:

                            tool_calls[index]["arguments"] += (
                                call.function.arguments
                            )

    finally:

        await stream.close()

    final_tool_calls = []

    for index in sorted(tool_calls):

        call = tool_calls[index]

        if not call["id"] or not call["name"]:

            raise ValueError(
                "Incomplete streamed tool call"
            )

        final_tool_calls.append(
            SimpleNamespace(
                id=call["id"],
                type="function",
                function=SimpleNamespace(
                    name=call["name"],
                    arguments=call["arguments"]
                )
            )
        )

    final_content = "".join(content_parts)

    if final_tool_calls:

        # Remove intermediate text before executing tools.

        await emit_event(
            "text_reset",
            {}
        )

    message = SimpleNamespace(
        content=final_content,
        tool_calls=final_tool_calls or None
    )

    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=message
            )
        ],
        usage=usage
    )