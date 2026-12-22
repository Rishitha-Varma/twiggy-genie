import os
import json

from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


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

    async def call_tool(self, tool_name, arguments=None):

        if arguments is None:
            arguments = {}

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

                        return json.loads(content.text)

                    except json.JSONDecodeError:

                        return {
                            "message": content.text
                        }

            return {
                "success": False,
                "error": "No response received"
            }