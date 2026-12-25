"""Dedicated factory-startup Blender process; existing addon, no user file loaded."""
import importlib.util
import json
from pathlib import Path
import sys
import time

import bpy

args = sys.argv[sys.argv.index('--') + 1:]
addon_path, state_dir, port = Path(args[0]), Path(args[1]), int(args[2])
spec = importlib.util.spec_from_file_location('knowledge_pilot_addon', addon_path / '__init__.py', submodule_search_locations=[str(addon_path)])
addon = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = addon
spec.loader.exec_module(addon)
addon.register()
from knowledge_pilot_addon import server, thread_safety

server.start_server(host='127.0.0.1', port=port)
state_dir.mkdir(parents=True, exist_ok=True)
(state_dir / 'ready.json').write_text(json.dumps(dict(version=bpy.app.version_string, binary=bpy.app.binary_path,
    port=port, background=bpy.app.background, initial_filepath=bpy.data.filepath)), encoding='utf-8')
try:
    # Background Blender does not drive UI timers. Pump the existing addon queue
    # explicitly on its MAIN thread; never execute bpy in a network thread.
    while not (state_dir / 'stop').exists():
        thread_safety._process_queue()
        time.sleep(0.01)
finally:
    server.stop_server()
    addon.unregister()
