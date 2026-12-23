import os
import json
import time

from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from streaming import emit_event

from security import sanitize_tool_result


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

MCP_URL = os.getenv(
    "MCP_URL",
    "http://127.0.0.1:8001/mcp"
)


class TwiggyMCPClient:

    def __init__(self, token):

        self.token = token

    @asynccontextmanager
    async def connect(self):

        headers = {
            "Authorization": f"Bearer {self.token}"
        }

        async with streamablehttp_client(
            MCP_URL,
            headers=headers
        ) as (read, write, _):

            async with ClientSession(
                read,
                write
            ) as session:

                await session.initialize()

                yield session

    async def list_tools(self):

        async with self.connect() as session:

            result = await session.list_tools()

            return result.tools

    async def call_tool(
        self,
        tool_name,
        arguments=None
    ):

        if arguments is None:

            arguments = {}

        start_time = time.perf_counter()

        # Notify frontend before tool execution.

        await emit_event(
            "tool_start",
            {
                "tool": tool_name,
                "arguments": sanitize_tool_result(
                    arguments
                )
            }
        )

        try:

            result = await self.execute_tool(
                tool_name,
                arguments
            )

        except Exception:

            duration = round(
                time.perf_counter() - start_time,
                2
            )

            await emit_event(
                "tool",
                {
                    "tool": tool_name,
                    "arguments": sanitize_tool_result(
                        arguments
                    ),
                    "result": {
                        "success": False,
                        "error": "Tool execution failed"
                    },
                    "duration_seconds": duration
                }
            )

            raise

        duration = round(
            time.perf_counter() - start_time,
            2
        )

        # Notify frontend immediately after execution.

        await emit_event(
            "tool",
            sanitize_tool_result({
                "tool": tool_name,
                "arguments": arguments,
                "result": result,
                "duration_seconds": duration
            })
        )

        return result

    async def execute_tool(
        self,
        tool_name,
        arguments
    ):

        async with self.connect() as session:

            result = await session.call_tool(
                tool_name,
                arguments=arguments
            )

            if result.isError:

                return {
                    "success": False,
                    "error": str(result.content)
                }

            if result.structuredContent is not None:

                return result.structuredContent

            for content in result.content:

                if content.type == "text":

                    try:

                        return json.loads(
                            content.text
                        )

                    except json.JSONDecodeError:

                        return {
                            "message": content.text
                        }

            return {
                "success": False,
                "error": "No response received"
            }