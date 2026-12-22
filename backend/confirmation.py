import os
import httpx

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
)


class ConfirmationController:

    def __init__(self, token, mcp):

        self.token = token

        self.mcp = mcp

        self.pending = None

        self.stage = None

        self.last_order_id = None


    def set_preview(self, preview):

        self.pending = preview

        self.stage = "FIRST_CONFIRMATION"


    def reset(self):

        self.pending = None

        self.stage = None


    async def backend_post(self, endpoint, data):

        async with httpx.AsyncClient(
            timeout=30.0
        ) as client:

            response = await client.post(
                f"{BACKEND_URL}{endpoint}",
                headers={
                    "Authorization": f"Bearer {self.token}"
                },
                json=data
            )

            result = response.json()

            if response.is_error:

                return {
                    "success": False,
                    "error": result.get(
                        "detail",
                        "Request failed"
                    )
                }

            return {
                "success": True,
                "data": result
            }


    async def handle_message(self, user_message):

        message = user_message.strip().lower()

        message = message.rstrip(".!")

        positive = {
    "yes",
    "confirm",
    "yes confirm",
    "place order",
    "confirm order",
    "yes place the order",
    "yes place my order",
    "confirm again",
    "yes proceed",
    "yes, proceed"
}

        negative = {
            "no",
            "stop",
            "don't place",
            "cancel checkout",
            "do not place the order"
        }

        if self.pending is None:

            return None

        # User rejects the order.

        if message in negative:

            self.reset()

            return {
                "response": (
                    "Order placement cancelled. "
                    "Your items remain in the cart."
                )
            }

        # Only explicit approval is accepted.

        if message not in positive:

            self.reset()

            return None

        confirmation_id = self.pending[
            "confirmation_id"
        ]

        # First confirmation.

        if self.stage == "FIRST_CONFIRMATION":

            result = await self.backend_post(
                "/api/orders/confirm",
                {
                    "confirmation_id": confirmation_id,
                    "approved": True,
                    "approve_over_budget": (
                        self.pending[
                            "requires_budget_approval"
                        ]
                    )
                }
            )

            if not result["success"]:

                self.reset()

                return {
                    "response": (
                        f'Confirmation failed: '
                        f'{result["error"]}. '
                        "Please preview your order again."
                    )
                }

            # Orders above Rs.2000 require
            # a separate second confirmation.

            if self.pending[
                "requires_second_approval"
            ]:

                self.stage = "SECOND_CONFIRMATION"

                total = self.pending["cart"]["total"]

                return {
                    "response": (
                        f"Your order total is Rs.{total}. "
                        "Since it exceeds Rs.2000, "
                        "please confirm once again. "
                        "Type yes to proceed."
                    ),
                    "awaiting_second_confirmation": True
                }

            return await self.place_confirmed_order()


        # Second confirmation.

        if self.stage == "SECOND_CONFIRMATION":

            result = await self.backend_post(
                "/api/orders/confirm-extra",
                {
                    "confirmation_id": confirmation_id,
                    "approved": True
                }
            )

            if not result["success"]:

                self.reset()

                return {
                    "response": (
                        f'Confirmation failed: '
                        f'{result["error"]}. '
                        "Please preview your order again."
                    )
                }

            return await self.place_confirmed_order()

        return None


    async def place_confirmed_order(self):

        confirmation_id = self.pending[
            "confirmation_id"
        ]

        result = await self.mcp.call_tool(
            "place_order",
            {
                "confirmation_id": confirmation_id
            }
        )

        self.reset()

        trace = [{
            "tool": "place_order",
            "arguments": {
                "confirmation_id": confirmation_id
            },
            "result": result
        }]

        if not result["success"]:

            return {
                "response": (
                    f'Order placement failed: '
                    f'{result.get("error")}'
                ),
                "tool_calls": trace
            }

        order = result["data"]

        self.last_order_id = order["order_id"]

        return {
            "response": (
                "Your order has been placed successfully!\n"
                f'Order ID: {order["order_id"]}\n'
                f'Total: Rs.{order["total"]}\n'
                f'Status: {order["status"]}\n'
                f'Estimated delivery: '
                f'{order["eta_minutes"]} minutes'
            ),
            "order": order,
            "tool_calls": trace
        }


    async def track_last_order(self):

        if not self.last_order_id:

            return {
                "response": "No recent order found."
            }

        result = await self.mcp.call_tool(
            "track_order",
            {
                "order_id": self.last_order_id
            }
        )

        if not result["success"]:

            return {
                "response": str(result.get("error"))
            }

        order = result["data"]

        return {
            "response": (
                f'Order ID: {order["order_id"]}\n'
                f'Status: {order["status"]}\n'
                f'Estimated delivery: '
                f'{order["eta_minutes"]} minutes'
            ),
            "tool_calls": [{
                "tool": "track_order",
                "result": result
            }]
        }


    async def cancel_last_order(self):

        if not self.last_order_id:

            return {
                "response": "No recent order found."
            }

        result = await self.mcp.call_tool(
            "cancel_order",
            {
                "order_id": self.last_order_id
            }
        )

        if not result["success"]:

            return {
                "response": (
                    f'Cancellation failed: '
                    f'{result.get("error")}'
                )
            }

        return {
            "response": (
                f"Order {self.last_order_id} "
                "has been cancelled successfully."
            ),
            "tool_calls": [{
                "tool": "cancel_order",
                "result": result
            }]
        }