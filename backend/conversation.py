import time

from agent import GenieAgent
from confirmation import ConfirmationController


class GenieConversation:

    def __init__(self, token):

        self.agent = GenieAgent(token)

        self.confirmation = ConfirmationController(
            token,
            self.agent.mcp
        )

    async def initialize(self):

        await self.agent.initialize()

    async def chat(self, user_message):

        start_time = time.perf_counter()

        normalized = " ".join(
            user_message.strip().lower().split()
        ).rstrip(".!?")

        confirmation_words = {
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

        checkout_words = {
            "checkout",
            "checkout my cart",
            "check out",
            "check out my cart",
            "preview order",
            "preview my order",
            "show order preview",
            "proceed to checkout"
        }

        result = None

        # Handle an existing pending confirmation

        if self.confirmation.pending is not None:

            result = await self.confirmation.handle_message(
                normalized
            )

        # Handle checkout directly through MCP

        if result is None and normalized in checkout_words:

            preview = await self.agent.mcp.call_tool(
                "preview_order",
                {}
            )

            if not preview.get("success"):

                result = {
                    "response": (
                        "Unable to checkout: "
                        + str(
                            preview.get(
                                "error",
                                "Please check your cart."
                            )
                        )
                    ),
                    "tool_calls": [
                        {
                            "tool": "preview_order",
                            "arguments": {},
                            "result": preview
                        }
                    ]
                }

            else:

                data = preview["data"]

                self.confirmation.set_preview(data)

                cart = data["cart"]

                lines = [
                    "Here is your order preview:",
                    ""
                ]

                for item in cart["items"]:

                    lines.append(
                        f"- {item['dish_name']} "
                        f"x {item['quantity']} "
                        f"= ₹{item['subtotal']}"
                    )

                lines.extend([
                    "",
                    f"Total: ₹{cart['total']}",
                    f"Budget: ₹{cart['budget']}",
                    (
                        "Delivery address: "
                        f"{data['delivery_address']}"
                    ),
                    (
                        "Estimated delivery: "
                        f"{cart['eta_minutes']} minutes"
                    )
                ])

                if data.get("requires_budget_approval"):

                    lines.append(
                        "\nWarning: This order exceeds "
                        "your budget. Typing yes also "
                        "approves the additional amount."
                    )

                if data.get("requires_second_approval"):

                    lines.append(
                        "\nOrders above ₹2000 require "
                        "two confirmations."
                    )

                lines.append(
                    "\nWould you like to confirm "
                    "this order? Type yes or no."
                )

                result = {
                    "response": "\n".join(lines),
                    "tool_calls": [
                        {
                            "tool": "preview_order",
                            "arguments": {},
                            "result": preview
                        }
                    ]
                }

        # Handle confirmation without a pending preview

        if result is None and normalized in confirmation_words:

            result = {
                "response": (
                    "There is no pending order confirmation. "
                    "Please checkout your cart first."
                ),
                "tool_calls": []
            }

        # Handle order tracking

        if result is None and normalized in {
            "track my order",
            "where is my order",
            "track order",
            "order status"
        }:

            result = await self.confirmation.track_last_order()

        # Handle order cancellation

        if result is None and normalized in {
            "cancel my order",
            "cancel my last order",
            "cancel the order"
        }:

            result = await self.confirmation.cancel_last_order()

        # Return controller-generated response

        if result is not None:

            self.agent.messages.append({
                "role": "user",
                "content": user_message
            })

            self.agent.messages.append({
                "role": "assistant",
                "content": result["response"]
            })

            result.setdefault("tool_calls", [])

            result.setdefault(
                "metrics",
                {
                    "tool_call_count": len(
                        result["tool_calls"]
                    ),
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                    "latency_seconds": round(
                        time.perf_counter() - start_time,
                        2
                    )
                }
            )

            return result

        # Normal natural-language requests use the LLM

        result = await self.agent.chat(user_message)

        # Register previews generated by the LLM

        if result.get("pending_confirmation"):

            preview = result["pending_confirmation"]

            self.confirmation.set_preview(preview)

            if preview.get("requires_budget_approval"):

                result["response"] += (
                    "\nBy typing yes, you also approve "
                    "the amount exceeding your budget."
                )

                self.agent.messages[-1]["content"] = (
                    result["response"]
                )

        return result

    def reset(self):

        self.agent.reset_conversation()

        self.confirmation.reset()