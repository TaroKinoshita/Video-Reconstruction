"""Three-tool adapter to the dedicated blend-ai pilot at localhost:19876."""
import importlib.util
import json
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver import Image
from mcp.types import ToolAnnotations

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = (ROOT / 'runs/knowledge_pilot').resolve()
SOURCE = Path('C:/Users/kinos/Claude/blend-ai/src/blend_ai/connection.py')
spec = importlib.util.spec_from_file_location('pilot_connection', SOURCE)
connection_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(connection_module)

server = MCPServer('blender-pilot', instructions='Dedicated factory scene on port 19876. Execute only authorized test code, save artifacts under runs/knowledge_pilot. Inspect runtime and actual postconditions. This adapter does not modify the ordinary Blender session.')


def command(name, params=None):
    connection = connection_module.BlenderConnection(port=19876, timeout=90)
    try:
        result = connection.send_command(name, params or {})
        if result.get('status') != 'ok':
            raise RuntimeError(json.dumps(result, ensure_ascii=False))
        return result
    finally:
        connection.disconnect()


@server.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False))
def blender_pilot_status() -> dict:
    """Query actual Blender version, background mode, file, engine and scene objects."""
    return command('execute_code', {'code': 'import bpy, json\nprint(json.dumps(dict(version=bpy.app.version_string, background=bpy.app.background, filepath=bpy.data.filepath, engine=bpy.context.scene.render.engine, objects=[o.name for o in bpy.context.scene.objects])))'})


@server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False))
def blender_pilot_execute(code: str) -> dict:
    """Execute bpy test code in the dedicated Blender, using the existing addon's restricted import/builtin policy. Print JSON measurements. Save only pilot artifacts. State persists; use distinct names and explicit scene/selection. This is a local execution tool, not a filesystem security boundary."""
    if not code.strip() or len(code) > 100000:
        raise ValueError('Provide nonempty test code under 100000 characters')
    return command('execute_code', {'code': code})


@server.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False))
def blender_pilot_image(path: str) -> Image:
    """Return a generated pilot PNG as MCP image content; absolute paths must stay under runs/knowledge_pilot."""
    candidate = Path(path).resolve()
    if not candidate.is_relative_to(OUTPUT) or candidate.suffix.lower() != '.png' or candidate.stat().st_size > 8_000_000:
        raise ValueError('Expected existing pilot PNG under 8 MB')
    return Image(path=str(candidate))


if __name__ == '__main__':
    server.run()
