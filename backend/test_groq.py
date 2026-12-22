import asyncio
import json

from llm import (
    client,
    GROQ_MODEL,
    generate_response
)


async def main():

    print("\n===== GROQ CONNECTION TEST =====\n")

    models = await client.models.list()

    available_models = [
        model.id for model in models.data
    ]

    print("Selected model:", GROQ_MODEL)

    if GROQ_MODEL not in available_models:

        print("Selected model is unavailable.")

        print("\nAvailable models:")

        for model in available_models:
            print(model)

        return

    # Test 1: Normal conversation

    messages = [
        {
            "role": "system",
            "content": (
                "You are Genie, a helpful "
                "food ordering assistant."
            )
        },
        {
            "role": "user",
            "content": "Introduce yourself briefly."
        }
    ]

    response = await generate_response(messages)

    print("\n===== NORMAL RESPONSE =====\n")

    print(
        response.choices[0].message.content
    )

    # Test 2: Tool selection

    tools = [
        {
            "type": "function",
            "function": {
                "name": "search_dishes",
                "description": (
                    "Search food dishes by name, "
                    "price and spice level."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string"
                        },
                        "max_price": {
                            "type": "integer"
                        },
                        "min_spice": {
                            "type": "integer"
                        }
                    },
                    "required": [
                        "query",
                        "max_price"
                    ]
                }
            }
        }
    ]

    messages = [
        {
            "role": "system",
            "content": (
                "You are a food ordering assistant. "
                "Use the available search tool "
                "when the user requests food."
            )
        },
        {
            "role": "user",
            "content": (
                "Find me a spicy dosa under 300 rupees."
            )
        }
    ]

    response = await generate_response(
        messages,
        tools
    )

    message = response.choices[0].message

    print("\n===== TOOL CALL RESPONSE =====\n")

    if message.tool_calls:

        for tool_call in message.tool_calls:

            print(
                "Selected tool:",
                tool_call.function.name
            )

            arguments = json.loads(
                tool_call.function.arguments
            )

            print(
                "Arguments:",
                json.dumps(arguments, indent=4)
            )

        print("\nGroq tool calling successful!")

    else:

        print("No tool selected.")

        print(message.content)

    print("\n===== TOKEN USAGE =====\n")

    if response.usage:

        print(
            "Input tokens:",
            response.usage.prompt_tokens
        )

        print(
            "Output tokens:",
            response.usage.completion_tokens
        )

        print(
            "Total tokens:",
            response.usage.total_tokens
        )


if __name__ == "__main__":

    asyncio.run(main())