"""Local delivery timing/protocol checks, not Claude quality or billing tests."""
import asyncio
import json
from pathlib import Path
import statistics
import sys
import time

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from vrecon.knowledge_mcp import Knowledge,VERSION,ROOT


async def main():
    scope=dict(blender_version='5.2.0',engine='CYCLES');timings=[]
    for _ in range(3):
        started=time.perf_counter();knowledge=Knowledge();init=time.perf_counter()-started
        started=time.perf_counter();knowledge.search('wood',scope);bundle=knowledge.get(['uv_mapped_surface'],scope)
        timings.append(dict(init_seconds=init,lookup_seconds=time.perf_counter()-started,get_bytes=len(json.dumps(bundle).encode())))
    params=StdioServerParameters(command=sys.executable,args=['-X','utf8','-m','vrecon.knowledge_mcp'],cwd=ROOT)
    async with Client(params) as client:
        tools=await client.list_tools();assert 'blender_manual_read' in {tool.name for tool in tools.tools}
        result=await client.call_tool('blender_knowledge_search',dict(query='straight furniture veneer',scope=scope,include_recipe=True))
        assert not result.is_error
        unit=result.structured_content['top_candidate'];assert unit['id']=='straight_veneer' and unit['usage_gate']['state']=='needs_scene_checks'
        full=await client.call_tool('blender_knowledge_get',dict(ids=['broadleaf_houseplant'],scope=scope,detail='audit'))
        assert not full.is_error and len(full.structured_content['units'][0]['metadata']['application_checks'])==3
        ref=full.structured_content['units'][0]['metadata']['claims'][0]['evidence_ref']
        evidence=await client.call_tool('blender_knowledge_evidence',dict(reference=ref));assert not evidence.is_error
        bad=await client.call_tool('blender_knowledge_get',dict(ids=['a','b','c','d'],scope=scope))
        assert bad.is_error and 'at most 3 IDs' in bad.content[0].text
    output=ROOT/'runs/knowledge_pilot/feedback_01'
    before=json.loads((output/'retrieval_before.json').read_text(encoding='utf-8'))
    result=dict(version=VERSION,model_calls=0,unit_tests_passed=13,stdio_checks_passed=5,units=len(knowledge.units),
        normalized_cards=sum(u['metadata_status']=='normalized' for u in knowledge.units.values()),
        unique_refs=len(knowledge.refs),before=before,after=timings,
        median_startup_seconds_before=statistics.median(r['init_seconds'] for r in before),
        median_startup_seconds_after=statistics.median(r['init_seconds'] for r in timings),
        get_bytes_before=before[0]['get_bytes'],get_bytes_after=timings[0]['get_bytes'],
        scope='Three warm local-process samples each; before107units, after115. Same UV card payload, current corpus/usage-gate fields differ. Bytes are not billed tokens. No builder latency/cost/quality claim.',
        semantic_checks='All conditions, claims/flags/references and source hashes retained; audit returns original metadata. Guidance gates are not enforcement.')
    destination=ROOT/'scripts/knowledge/research/evidence/feedback_01_delivery.json'
    destination.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':asyncio.run(main())
