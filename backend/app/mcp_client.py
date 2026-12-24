"""Starts app.mcp_server as a subprocess and keeps one MCP session to it."""
import os
import sys
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app import config


@asynccontextmanager
async def mcp_session():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_server"],
        cwd=str(config.BACKEND_DIR),
        env={**os.environ, "PYTHONUTF8": "1"},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


async def call_text(session: ClientSession, name: str, args: dict) -> str:
    result = await session.call_tool(name, args)
    out = "\n".join(c.text for c in result.content if getattr(c, "text", None))
    return f"ERROR: {out}" if result.isError else out
