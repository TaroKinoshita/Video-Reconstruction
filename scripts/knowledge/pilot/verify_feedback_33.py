"""Verify the armrest recipe and lighting constraint over local MCP stdio."""

import asyncio
import json
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from vrecon.knowledge_mcp import Knowledge, ROOT


async def main():
    scope = dict(blender_version='5.2.0', engine='CYCLES')
    params = StdioServerParameters(command=sys.executable, args=['-X', 'utf8', '-m', 'vrecon.knowledge_mcp'], cwd=ROOT)
    knowledge = Knowledge()
    async with Client(params) as client:
        catalog = await client.list_tools()
        assert len(catalog.tools) == 3

        async def call(tool, **arguments):
            result = await client.call_tool('blender_knowledge_' + tool, arguments)
            assert not result.is_error, result.content
            return result.structured_content

        recipe = await call('search', query='cloth clips through chair arm', scope=scope, include_recipe=True)
        candidate = recipe['top_candidate']
        assert candidate['id'] == 'armrest_throw_collision'
        reference = candidate['metadata']['claims'][0]['evidence_ref']
        measurements = await call('evidence', reference=reference)
        tablecloth = await call('search', query='tablecloth looks like a flat sheet', scope=scope, include_recipe=True)
        assert tablecloth['top_candidate']['id'] == 'tablecloth_drape'
        query = 'window shadow softness and practical lamp pool'
        daylight = await call('search', query=query, scope=scope, include_workflow=True)
        assert daylight['workflow']['id'] == 'curtained_window_lighting'
        studio_scope = dict(scope, lighting_setup='studio_key_fill')
        studio = await call('search', query=query, scope=studio_scope, include_workflow=True)
        assert studio['workflow'] is None
        assert all(hit['id'] not in knowledge.lighting_setups for hit in studio['hits'])
        direct = await call('get', ids=['window_key_practical_balance'], scope=studio_scope)
        assert direct['units'][0]['usage_gate']['state'] == 'revalidate_lighting_setup'
    print(json.dumps(dict(corpus_revision=recipe['corpus_revision'], units=len(knowledge.units),
        card=candidate['id'], tablecloth_card=tablecloth['top_candidate']['id'],
        reference=reference, evidence_resolved=bool(measurements),
        legacy_workflow=daylight['workflow']['id'], studio_conflicting_cards=0,
        direct_usage_gate=direct['units'][0]['usage_gate']['state'], transport='local MCP stdio'), indent=2))


if __name__ == '__main__':
    asyncio.run(main())
