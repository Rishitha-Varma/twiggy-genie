import json
import time
from security import (
    sanitize_tool_result,
    is_allowed_tool
)

from llm import generate_response
from mcp_client import TwiggyMCPClient
from prompts import SYSTEM_PROMPT


MAX_TOOL_ROUNDS = 8


class GenieAgent:

    def __init__(self, token):

        self.mcp = TwiggyMCPClient(token)

        self.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        self.tools = []

        self.allowed_tools = set()

        self.total_input_tokens = 0

        self.total_output_tokens = 0


    async def initialize(self):

        mcp_tools = await self.mcp.list_tools()

        self.tools = []

        self.allowed_tools = set()

        for tool in mcp_tools:

            # Order placement and cancellation will be
            # handled by the confirmation controller.

            if not is_allowed_tool(tool.name):

                continue

            self.allowed_tools.add(tool.name)

            self.tools.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.inputSchema
                }
            })

        print(
            f"Genie initialized with "
            f"{len(self.tools)} available tools"
        )


    async def chat(self, user_message):

        start_time = time.perf_counter()

        tool_trace = []

        input_tokens = 0

        output_tokens = 0

        self.messages.append({
            "role": "user",
            "content": user_message
        })

        for round_number in range(MAX_TOOL_ROUNDS):

            response = await generate_response(
                self.messages,
                self.tools
            )

            if response.usage:

                input_tokens += (
                    response.usage.prompt_tokens
                )

                output_tokens += (
                    response.usage.completion_tokens
                )

            message = response.choices[0].message

            # If no tools are required,
            # return the final response.

            if not message.tool_calls:

                final_response = (
                    message.content
                    or "How can I help you?"
                )

                self.messages.append({
                    "role": "assistant",
                    "content": final_response
                })

                self.total_input_tokens += input_tokens

                self.total_output_tokens += output_tokens

                return {
                    "response": final_response,
                    "tool_calls": tool_trace,
                    "metrics": {
                        "tool_call_count": len(tool_trace),
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "total_tokens": (
                            input_tokens + output_tokens
                        ),
                        "latency_seconds": round(
                            time.perf_counter() - start_time,
                            2
                        )
                    }
                }

            # Store the assistant's tool requests.

            assistant_message = {
                "role": "assistant",
                "content": message.content or "",
                "tool_calls": []
            }

            for tool_call in message.tool_calls:

                assistant_message["tool_calls"].append({
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": (
                            tool_call.function.arguments
                        )
                    }
                })

            self.messages.append(assistant_message)

            pending_preview = None

            # Execute requested MCP tools.

            for tool_call in message.tool_calls:

                tool_name = tool_call.function.name

                tool_start = time.perf_counter()

                arguments = {}

                try:

                    arguments = json.loads(
                        tool_call.function.arguments
                    )

                    if tool_name not in self.allowed_tools:

                        result = {
                            "success": False,
                            "error": "Tool is not permitted"
                        }

                    elif pending_preview is not None:

                        result = {
                            "success": False,
                            "error": (
                                "Order preview generated. "
                                "Wait for user confirmation."
                            )
                        }

                    else:

                        result = await self.mcp.call_tool(
                            tool_name,
                            arguments
                        )

                except Exception:

                    result = {
                        "success": False,
                        "error": "Tool execution failed"
                    }

                duration = round(
                    time.perf_counter() - tool_start,
                    2
                )

                tool_trace.append({
                    "tool": tool_name,
                    "arguments": arguments,
                    "result": result,
                    "duration_seconds": duration
                })

                print(f"[MCP TOOL] {tool_name}")

                print(f"[ARGUMENTS] {arguments}")

                print(f"[TIME] {duration} seconds")

                safe_result = sanitize_tool_result(result)

                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(
                        safe_result,
                        ensure_ascii=False
                    )
                })

                if (
                    tool_name == "preview_order"
                    and result.get("success")
                ):

                    pending_preview = result["data"]

            # Stop tool execution after a successful preview.

            if pending_preview is not None:

                cart = pending_preview["cart"]

                lines = ["Here is your order preview:"]

                for item in cart["items"]:

                    lines.append(
                        f'{item["dish_name"]} x '
                        f'{item["quantity"]} - '
                        f'Rs.{item["subtotal"]}'
                    )

                lines.append(
                    f'\nTotal: Rs.{cart["total"]}'
                )

                lines.append(
                    f'Budget: Rs.{cart["budget"]}'
                )

                lines.append(
                    f'Delivery address: '
                    f'{pending_preview["delivery_address"]}'
                )

                lines.append(
                    f'Estimated delivery: '
                    f'{cart["eta_minutes"]} minutes'
                )

                if pending_preview["requires_budget_approval"]:

                    lines.append(
                        "Warning: This order exceeds "
                        "your budget."
                    )

                if pending_preview["requires_second_approval"]:

                    lines.append(
                        "This order exceeds Rs.2000 "
                        "and requires an additional confirmation."
                    )

                lines.append(
                    "\nWould you like to confirm this order?"
                )

                final_response = "\n".join(lines)

                self.messages.append({
                    "role": "assistant",
                    "content": final_response
                })

                self.total_input_tokens += input_tokens

                self.total_output_tokens += output_tokens

                return {
                    "response": final_response,
                    "pending_confirmation": pending_preview,
                    "tool_calls": tool_trace,
                    "metrics": {
                        "tool_call_count": len(tool_trace),
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "total_tokens": (
                            input_tokens + output_tokens
                        ),
                        "latency_seconds": round(
                            time.perf_counter() - start_time,
                            2
                        )
                    }
                }

        final_response = (
            "I couldn't complete your request. "
            "Please try a more specific request."
        )

        self.messages.append({
            "role": "assistant",
            "content": final_response
        })

        self.total_input_tokens += input_tokens

        self.total_output_tokens += output_tokens

        return {
            "response": final_response,
            "tool_calls": tool_trace,
            "metrics": {
                "tool_call_count": len(tool_trace),
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": (
                    input_tokens + output_tokens
                ),
                "latency_seconds": round(
                    time.perf_counter() - start_time,
                    2
                )
            }
        }


    def reset_conversation(self):

        self.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]