import asyncio
import json
import httpx

from conversation import GenieConversation


BACKEND_URL = "http://127.0.0.1:8000"


async def main():

    print("=" * 60)

    print("          WELCOME TO TWIGGY GENIE")

    print("=" * 60)

    # Create an evaluation user.

    async with httpx.AsyncClient() as client:

        response = await client.post(
            f"{BACKEND_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Bengaluru",
                "budget": 500
            }
        )

        response.raise_for_status()

        token = response.json()["token"]

    print("\nUser Profile:")

    print("City: Bengaluru")

    print("Diet: Vegetarian")

    print("Allergy: Peanut")

    print("Budget: Rs.500")

    # Initialize the complete conversation system.

    genie = GenieConversation(token)

    await genie.initialize()

    print("\nGenie is ready!")

    print("Type 'exit' to stop.")

    print("Type 'reset' to clear conversation history.")

    while True:

        try:
            user_message = input("\nYou: ").strip()

        except (EOFError, KeyboardInterrupt):
            print("\nExiting Twiggy Genie...")
            break

        if user_message.lower() == "exit":

            print(
                "\nGenie: Thank you for using Twiggy Genie!"
            )

            break

        if user_message.lower() == "reset":

            genie.reset()

            print("Conversation history cleared.")

            continue

        if not user_message:

            continue

        try:

            result = await genie.chat(
                user_message
            )

            print("\nGenie:")

            print(result["response"])

            print("\n----- EXECUTION METRICS -----")

            print(
                json.dumps(
                    result.get("metrics", {}),
                    indent=4
                )
            )

        except Exception as error:

            print("\nError:", error)


if __name__ == "__main__":

    asyncio.run(main())