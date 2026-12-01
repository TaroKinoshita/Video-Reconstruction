"""The agent's scene tools (src/vrecon/agent/tools_mcp.py) from the command line, for an agent that cannot be given
the MCP server (e.g. a sub-agent of a Claude Code session, which only has a shell). Same functions, same run state.

  python scripts/agent_tool.py RUN_DIR TOOL '{"arg": value, ...}'
  python scripts/agent_tool.py RUN_DIR help
"""
from __future__ import annotations

import inspect
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

TOOLS = ["overview", "structures", "points_in_box", "ground_height", "pixel_to_world", "person", "list_primitives",
         "edit", "set_human_scale", "remove_track", "restore_track", "verify", "render", "justify", "submit"]


def main() -> int:
    # Concurrent agents can share one shell (cwd, variables): a relative path or a variable may point at another
    # agent's run. Accept only an absolute path to a run folder, written out in full.
    if not Path(sys.argv[1]).is_absolute() or not (Path(sys.argv[1]) / "run.json").is_file():
        raise SystemExit("RUN_DIR must be the full absolute run folder path from your task, written out literally")
    run, name = Path(sys.argv[1]).resolve(), sys.argv[2]
    os.environ["VRECON_AGENT_RUN"] = str(run)
    from vrecon.agent import tools_mcp as t
    if name == "help":
        for n in TOOLS:
            f = getattr(t, n)
            f = getattr(f, "fn", f)
            print(f"{n}{inspect.signature(f)}: {(inspect.getdoc(f) or '').strip()}\n")
        return 0
    if name not in TOOLS:
        raise SystemExit(f"unknown tool {name}; one of {TOOLS}")
    f = getattr(t, name)
    f = getattr(f, "fn", f)
    kw = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
    print(json.dumps(f(**kw), indent=1, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
