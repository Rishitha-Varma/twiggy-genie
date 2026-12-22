import asyncio
import json

import httpx

from mcp_client import TwiggyMCPClient


BACKEND_URL = "http://127.0.0.1:8000"


def display(title, result):

    print("\n" + "=" * 60)

    print(title)

    print("=" * 60)

    print(json.dumps(
        result,
        indent=4,
        ensure_ascii=False
    ))


async def main():

    # Generate a fresh evaluation token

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

    print("Evaluation token generated successfully")

    # Connect to MCP server

    mcp = TwiggyMCPClient(token)

    # Test 1: List tools

    tools = await mcp.list_tools()

    print("\n===== AVAILABLE MCP TOOLS =====")

    for index, tool in enumerate(tools, 1):

        print(f"{index}. {tool.name}")

    print(f"\nTotal tools: {len(tools)}")

    # Test 2: User preferences

    result = await mcp.call_tool(
        "get_user_profile"
    )

    display("USER PROFILE", result)

    # Test 3: Search restaurants

    result = await mcp.call_tool(
        "search_restaurants",
        {
            "cuisine": "South Indian",
            "max_price": 400,
            "limit": 3
        }
    )

    display("RESTAURANT SEARCH", result)

    # Test 4: Get menu

    result = await mcp.call_tool(
        "get_menu",
        {
            "restaurant_id": "R001",
            "max_price": 400
        }
    )

    display("RESTAURANT MENU", result)

    # Test 5: Search dishes

    result = await mcp.call_tool(
        "search_dishes",
        {
            "query": "Dosa",
            "max_price": 400,
            "limit": 3
        }
    )

    display("DISH SEARCH", result)

    # Test 6: Add dish to cart

    result = await mcp.call_tool(
        "add_to_cart",
        {
            "dish_id": "D0001",
            "quantity": 1
        }
    )

    display("ADD TO CART", result)

    if not result.get("success"):

        print("Add to cart failed. Stopping order tests.")

        return

    # Test 7: View cart

    result = await mcp.call_tool(
        "view_cart"
    )

    display("VIEW CART", result)

    # Test 8: Preview order

    result = await mcp.call_tool(
        "preview_order"
    )

    display("ORDER PREVIEW", result)

    # Test 9: Attempt order without approval

    if result.get("success"):

        confirmation_id = result["data"]["confirmation_id"]

        result = await mcp.call_tool(
            "place_order",
            {
                "confirmation_id": confirmation_id
            }
        )

        display(
            "PLACE ORDER WITHOUT APPROVAL",
            result
        )

        if result.get("success"):

            raise AssertionError(
                "Guardrail failed: unapproved order placed"
            )

        print("\nUnapproved order rejected.")

    # Test 10: Clear cart

    result = await mcp.call_tool(
        "clear_cart"
    )

    display("CLEAR CART", result)

    print("\nMCP smoke test completed.")


if __name__ == "__main__":

    asyncio.run(main())