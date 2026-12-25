"""Verify the bundled window sequence through real MCP stdio."""
import asyncio
import json
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from vrecon.knowledge_mcp import ROOT


async def main():
    scope = dict(blender_version='5.2.0', engine='CYCLES')
    params = StdioServerParameters(command=sys.executable,
        args=['-X','utf8','-m','vrecon.knowledge_mcp'],cwd=ROOT)
    samples = []
    async with Client(params) as client:
        tools = await client.list_tools()
        assert len(tools.tools) == 3
        ids = ['window_sun_patch','layered_window_exterior','window_glazing_daylight']
        for query in ('window glass sun patch disappears','ガラスを入れると日差しが消える'):
            args = dict(query=query,scope=scope)
            route = await client.call_tool('blender_knowledge_search',dict(args,include_workflow=True))
            single = await client.call_tool('blender_knowledge_search',dict(args,include_recipe=True))
            assert not route.is_error and not single.is_error
            workflow = route.structured_content['workflow']
            assert workflow['matched_card_id'] == single.structured_content['top_candidate']['id'] == ids[-1]
            assert [unit['id'] for unit in workflow['units']] == ids
            assert workflow['units'][-1] == single.structured_content['top_candidate']
            assert all(unit['mandatory_conditions'] for unit in workflow['units'])
            samples.append(dict(query=query, ordered_cards=ids, workflow_calls=1, plain_search_plus_get_calls=2,
                workflow_text_bytes=len(route.content[0].text.encode('utf-8')),
                single_card_text_bytes=len(single.content[0].text.encode('utf-8'))))
        checked = await client.call_tool('blender_knowledge_evidence',
            dict(reference=workflow['units'][-1]['metadata']['claims'][0]['evidence_ref']))
        assert not checked.is_error and checked.structured_content['value']['cases']['open']['lit_floor']>80
    result = dict(samples=samples, stdio_checks='Discovery, two language queries, complete units and a referenced measurement.',
        scope='Measured protocol payloads only. Claude elapsed time, cost and application behavior were not evaluated.')
    out = ROOT/'scripts/knowledge/research/evidence/feedback_07_delivery.json'
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))


if __name__ == '__main__':
    asyncio.run(main())
