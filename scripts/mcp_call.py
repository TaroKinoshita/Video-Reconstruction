"""mcp_call.py TOOL ['JSON args'] : call one tool of the vrecon-build MCP server over the MCP protocol (stdio).
mcp_call.py --list : list the tools with their descriptions.
For agents that cannot have the server attached to their session; the server and protocol are the real ones."""
import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

R = Path(__file__).resolve().parents[1]


async def main():
    env = dict(os.environ, PYTHONPATH=str(R / "src"),
               VRECON_KNOWLEDGE_SNAPSHOT=os.environ.get("VRECON_KNOWLEDGE_SNAPSHOT",
                                                        str(R / "runs/knowledge_pilot/snapshot_1207_50pct")))
    p = StdioServerParameters(command=str(R / ".venv/Scripts/python.exe"), args=["-X", "utf8", "-m", "vrecon.build_mcp"], env=env)
    async with stdio_client(p) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            if sys.argv[1] == "--list":
                print(init.instructions or "")
                for t in (await s.list_tools()).tools:
                    print(f"\n## {t.name}\n{t.description}\nargs: {json.dumps(t.input_schema.get('properties', {}))}")
                return
            res = await s.call_tool(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {})
            for c in res.content:
                print(getattr(c, "text", c))
            if res.is_error:
                sys.exit(1)


asyncio.run(main())
