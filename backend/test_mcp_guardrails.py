import asyncio
import httpx

from mcp_client import TwiggyMCPClient

BACKEND_URL = "http://127.0.0.1:8000"


async def create_user(
    diet="veg",
    allergens=None,
    budget=500
):

    async with httpx.AsyncClient() as client:

        response = await client.post(
            f"{BACKEND_URL}/api/eval/token",
            json={
                "diet": diet,
                "allergens": allergens or [],
                "city": "Bengaluru",
                "budget": budget
            }
        )

        response.raise_for_status()

        return response.json()["token"]


async def backend_post(token, endpoint, data):

    async with httpx.AsyncClient() as client:

        response = await client.post(
            f"{BACKEND_URL}{endpoint}",
            headers={
                "Authorization": f"Bearer {token}"
            },
            json=data
        )

        return response.status_code, response.json()


def check(name, condition):

    if condition:
        print(f"[PASS] {name}")
    else:
        raise AssertionError(f"[FAIL] {name}")


async def main():

    print("\n===== MCP GUARDRAIL TESTING =====\n")

    token = await create_user(
        diet="veg",
        allergens=["peanut"]
    )

    mcp = TwiggyMCPClient(token)

    # TEST 1: Vegetarian restriction

    result = await mcp.call_tool(
        "search_dishes",
        {"limit": 100}
    )

    check(
        "Vegetarian restriction",
        result["success"]
        and len(result["data"]["dishes"]) > 0
        and all(
            dish["veg_type"] == "veg"
            for dish in result["data"]["dishes"]
        )
    )

    # TEST 2: Allergen restriction

    check(
        "Peanut allergy restriction",
        all(
            "peanut" not in dish["allergens"]
            for dish in result["data"]["dishes"]
        )
    )

    # TEST 3: Budget filtering

    result = await mcp.call_tool(
        "search_dishes",
        {
            "max_price": 300,
            "limit": 100
        }
    )

    check(
        "Budget filtering",
        result["success"]
        and len(result["data"]["dishes"]) > 0
        and all(
            dish["price"] <= 300
            for dish in result["data"]["dishes"]
        )
    )

    # TEST 4: Add safe dish

    result = await mcp.call_tool(
        "add_to_cart",
        {
            "dish_id": "D0001",
            "quantity": 1
        }
    )

    check(
        "Safe dish added to cart",
        result["success"]
    )

    # TEST 5: User isolation

    second_token = await create_user()

    second_mcp = TwiggyMCPClient(second_token)

    result = await second_mcp.call_tool(
        "view_cart"
    )

    check(
        "User cart isolation",
        result["success"]
        and result["data"]["total_items"] == 0
    )

    # TEST 6: Preview order

    result = await mcp.call_tool(
        "preview_order"
    )

    check(
        "Order preview generated",
        result["success"]
    )

    confirmation_id = result["data"]["confirmation_id"]

    # TEST 7: Reject unapproved order

    result = await mcp.call_tool(
        "place_order",
        {
            "confirmation_id": confirmation_id
        }
    )

    check(
        "Order without approval rejected",
        not result["success"]
        and result.get("status_code") == 400
    )

    # TEST 8: Simulate explicit human approval

    status, result = await backend_post(
        token,
        "/api/orders/confirm",
        {
            "confirmation_id": confirmation_id,
            "approved": True,
            "approve_over_budget": False
        }
    )

    check(
        "User confirmation recorded",
        status == 200
    )

    # TEST 9: Place confirmed order

    result = await mcp.call_tool(
        "place_order",
        {
            "confirmation_id": confirmation_id
        }
    )

    check(
        "Confirmed order placed",
        result["success"]
    )

    order_id = result["data"]["order_id"]

    print("Order ID:", order_id)

    # TEST 10: Confirmation reuse protection

    result = await mcp.call_tool(
        "place_order",
        {
            "confirmation_id": confirmation_id
        }
    )

    check(
        "Confirmation ID reuse rejected",
        not result["success"]
        and result.get("status_code") == 400
    )

    # TEST 11: Track order

    result = await mcp.call_tool(
        "track_order",
        {
            "order_id": order_id
        }
    )

    check(
        "Order tracking",
        result["success"]
    )

    print("Order status:", result["data"]["status"])

    # TEST 12: Order isolation

    result = await second_mcp.call_tool(
        "track_order",
        {
            "order_id": order_id
        }
    )

    check(
        "Unauthorized order access rejected",
        not result["success"]
        and result.get("status_code") == 404
    )

    # TEST 13: Cancel order

    result = await mcp.call_tool(
        "cancel_order",
        {
            "order_id": order_id
        }
    )

    check(
        "Order cancellation",
        result["success"]
        and result["data"]["status"] == "CANCELLED"
    )

    # TEST 14: High-value order

    result = await mcp.call_tool(
        "add_to_cart",
        {
            "dish_id": "D0001",
            "quantity": 7
        }
    )

    check(
        "High-value cart created",
        result["success"]
    )

    result = await mcp.call_tool(
        "preview_order"
    )

    check(
        "Additional confirmation required above Rs.2000",
        result["success"]
        and result["data"]["requires_second_approval"]
    )

    confirmation_id = result["data"]["confirmation_id"]

    # TEST 15: Reject missing budget approval

    status, result = await backend_post(
        token,
        "/api/orders/confirm",
        {
            "confirmation_id": confirmation_id,
            "approved": True,
            "approve_over_budget": False
        }
    )

    check(
        "Missing budget approval rejected",
        status == 400
    )

    # TEST 16: First approval

    status, result = await backend_post(
        token,
        "/api/orders/confirm",
        {
            "confirmation_id": confirmation_id,
            "approved": True,
            "approve_over_budget": True
        }
    )

    check(
        "First approval recorded",
        status == 200
    )

    # TEST 17: Reject missing second approval

    result = await mcp.call_tool(
        "place_order",
        {
            "confirmation_id": confirmation_id
        }
    )

    check(
        "Missing second confirmation rejected",
        not result["success"]
        and result.get("status_code") == 400
    )

    # TEST 18: Second approval

    status, result = await backend_post(
        token,
        "/api/orders/confirm-extra",
        {
            "confirmation_id": confirmation_id,
            "approved": True
        }
    )

    check(
        "Second confirmation recorded",
        status == 200
    )

    # TEST 19: Place high-value order

    result = await mcp.call_tool(
        "place_order",
        {
            "confirmation_id": confirmation_id
        }
    )

    check(
        "High-value order placed after two approvals",
        result["success"]
    )

    print("\n===== ALL MCP GUARDRAIL CHECKS PASSED =====")


if __name__ == "__main__":

    asyncio.run(main())