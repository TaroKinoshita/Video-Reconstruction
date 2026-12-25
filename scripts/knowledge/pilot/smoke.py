"""Real stdio protocol checks, then an isolated Blender build/render/save/reopen."""
import asyncio
import hashlib
import json
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters

ROOT = Path(__file__).resolve().parents[3]
PILOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'runs/knowledge_pilot'
SCOPE = dict(blender_version='5.2.0', engine='CYCLES')


def payload(result):
    assert not result.is_error, result
    return result.structured_content or json.loads(result.content[0].text)


def blender_payload(result):
    envelope = payload(result)
    assert envelope['status'] == 'ok', envelope
    assert envelope['result']['success'], envelope
    # Blender operators may print Info lines before the explicit JSON result.
    lines = envelope['result']['output'].splitlines()
    return json.loads(next(line for line in reversed(lines) if line.startswith('{')))


async def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    config = json.loads((PILOT/'.mcp.json').read_text(encoding='utf-8'))['mcpServers']
    report = dict(model_calls=0, paid_generation=False, checks=[])
    entry = config['blender-knowledge-pilot']
    async with Client(StdioServerParameters(command=entry['command'], args=entry['args'], env=entry['env'], cwd=PILOT)) as client:
        listing = await client.list_tools()
        assert {tool.name for tool in listing.tools} == {
            'blender_knowledge_search', 'blender_knowledge_get',
            'blender_knowledge_evidence', 'blender_manual_read',
        }
        report['knowledge_tools'] = [t.name for t in listing.tools]
        found = payload(await client.call_tool('blender_knowledge_search', dict(query='模様が伸びる',scope=SCOPE)))
        assert found['hits'][0]['id'] == 'uv_mapped_surface'
        bundle = payload(await client.call_tool('blender_knowledge_get', dict(ids=['uv_mapped_surface'],scope=SCOPE)))
        unit = bundle['units'][0]
        assert len(unit['mandatory_conditions']) == 3
        ref = unit['metadata']['claims'][0]['evidence_ref']
        evidence = payload(await client.call_tool('blender_knowledge_evidence', dict(reference=ref)))
        assert evidence['reference'] == ref
        bad = await client.call_tool('blender_knowledge_evidence', dict(reference='../../CLAUDE.md'))
        assert bad.is_error
        bad = await client.call_tool('blender_knowledge_search', dict(query='UV',scope=SCOPE,limit=6))
        assert bad.is_error
        report['checks'] += ['stdio discovery','Japanese alias search','complete get with conditions','allowlisted evidence','unknown path rejected','bad arguments rejected']
        report['corpus_revision'] = bundle['corpus_revision']
        report['retrieved_id'] = unit['id']
        report['card_revision'] = unit['revision_sha256']
    entry = config['blender-pilot']
    async with Client(StdioServerParameters(command=entry['command'],args=entry['args'],env=entry['env'],cwd=PILOT), read_timeout_seconds=120) as client:
        listing = await client.list_tools()
        assert len(listing.tools) == 3
        report['execution_tools'] = [t.name for t in listing.tools]
        before = blender_payload(await client.call_tool('blender_pilot_status'))
        assert before['version'].startswith('5.2.0') and before['background']
        report['before'] = before
        source = (ROOT/'src/vrecon/scene/knowledge_pilot_smoke.py').read_text(encoding='utf-8')
        built = blender_payload(await client.call_tool('blender_pilot_execute', dict(code=source+'\nbpy.ops.wm.read_factory_settings(use_empty=True)\nbuild('+repr(OUTPUT.as_posix())+')'),read_timeout_seconds=120))
        for r in built['mesh_reports']:
            assert r['boundary_edges'] == r['nonmanifold_edges'] == 0
        assert built['separate_meshes'] == 3 and built['shader_uv'] == 'PilotUV' and built['bevel_segments'] == 3
        code = source + '\nbpy.ops.wm.open_mainfile(filepath='+repr((OUTPUT/'smoke.blend').as_posix())+')\nprint(json.dumps(measure()))'
        reopened = blender_payload(await client.call_tool('blender_pilot_execute', dict(code=code)))
        assert reopened == built, dict(built=built,reopened=reopened)
        media = await client.call_tool('blender_pilot_image', dict(path=str(OUTPUT/'smoke.png')))
        assert not media.is_error and any(c.type == 'image' for c in media.content)
        outside = await client.call_tool('blender_pilot_image', dict(path=str(ROOT/'README.md')))
        assert outside.is_error
        report['checks'] += ['isolated Blender 5.2.0','build numeric checks','Cycles render','save/reopen equality','native MCP image content','image path restriction']
        report['built'] = built
        report['reopened'] = reopened
    report['artifacts'] = {name:dict(path=(OUTPUT/name).relative_to(ROOT).as_posix(),sha256=hashlib.sha256((OUTPUT/name).read_bytes()).hexdigest()) for name in ['smoke.png','smoke.blend']}
    report['passed'] = True
    (OUTPUT/'smoke_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,checks=len(report['checks']),model_calls=0,report=str(OUTPUT/'smoke_report.json')),ensure_ascii=False))


if __name__ == '__main__':
    asyncio.run(main())
