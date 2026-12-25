"""Audit local manual coverage, individual MCP payloads and English retrieval probes."""

import json
from collections import Counter

from vrecon.knowledge_mcp import Knowledge, RESEARCH, ROOT, read


PROBES = {
    'texture pattern stretches on mesh': 'uv_mapped_surface',
    'stretched UV texture coordinates': 'uv_mapped_surface',
    'through-cut motor vents': 'through_cut_motor_vents',
    'green paint worn through on fan vent edges': 'painted_metal_edge_chips',
    'weave not visible': 'woven_textile_appearance',
    'gingham': 'woven_textile_appearance',
    'woven throw looks like a plain sheet': 'woven_textile_appearance',
    'tablecloth floats like a board': 'tablecloth_drape',
    'chair throw slides off the arm': 'armrest_throw_collision',
    'Mirror Modifier': 'source:modeling/modifiers/generate/mirror.html',
    'plaid cloth has no thread detail': 'woven_textile_appearance',
    'blanket slips down the chair': 'armrest_throw_collision',
    'openings on the fan look painted on': 'through_cut_motor_vents',
    'paint chipped at the casing rim': 'painted_metal_edge_chips',
    'checker squares turn into rectangles on my object': 'uv_mapped_surface',
    'table cover is sticking straight out': 'tablecloth_drape',
    'scarf looks plastic in a railway station': 'woven_textile_appearance',
    'quilt slips off a couch on a ferry': 'armrest_throw_collision',
    'the ventilation slots are blocked on the kiln': 'through_cut_motor_vents',
    'flaking lacquer on a shipping container': 'painted_metal_edge_chips',
    'a decal looks squashed on a surfboard': 'uv_mapped_surface',
    'linen runner floating over a stone countertop': 'tablecloth_drape',
}


def main():
    knowledge = Knowledge()
    scope = dict(blender_version='5.2.0', engine='CYCLES')
    inventory = ROOT / 'runs/manual_5_2/inventory.jsonl'
    pages = [json.loads(line) for line in inventory.read_text(encoding='utf-8').splitlines()]
    formats = Counter()
    for page in pages:
        meta = knowledge.units['source:' + page['page']]['metadata']
        assert page['sha256'] == meta['source_sha256'], page['page']
        assert not meta['figures_pending'], page['page']
        assert (RESEARCH / meta['study_note']).is_file(), meta['study_note']
        formats[meta['reading_format']] += 1

    flags = Counter()
    for key, unit in knowledge.units.items():
        knowledge.call('blender_knowledge_get', dict(ids=[key], scope=scope, detail='audit'))
        for claim in (unit['metadata'] or {}).get('claims', []):
            flags['total'] += 1
            for name in ('api_checked', 'numerically_checked', 'visually_checked', 'documented'):
                flags[name] += int(claim[name])
    for ref in sorted(knowledge.refs):
        knowledge.call('blender_knowledge_evidence', dict(reference=ref))

    ranks = {}
    for query, expected in PROBES.items():
        result = knowledge.call('blender_knowledge_search', dict(
            query=query, scope=scope, include_recipe=True, include_workflow=True))
        ids = [hit['id'] for hit in result['hits']]
        ranks[query] = ids.index(expected) + 1 if expected in ids else None
        if result['workflow']:
            workflow = result['workflow']
            assert [u['id'] for u in workflow['units']] == [s['id'] for s in workflow['steps']]
    for query, workflow_id in [('chair throw slides off the arm', 'chair_throw'),
                               ('through-cut motor vents', 'painted_housing'),
                               ('gingham', None), ('quartz pendulum xyzzy', None),
                               ('scarf looks plastic in a railway station', None),
                               ('the ventilation slots are blocked on the kiln', None)]:
        result = knowledge.search(query, scope, include_workflow=True)
        assert (result['workflow'] or {}).get('id') == workflow_id, query
        if workflow_id is None:
            assert result['transfer_check'], query
    report = dict(corpus_revision=knowledge.revision, page_formats=formats,
                  single_unit_fetches=len(knowledge.units), evidence_fetches=len(knowledge.refs),
                  claims=flags, english_probe_ranks=ranks)
    print(json.dumps(report, indent=2))
    if any(rank != 1 for rank in ranks.values()):
        raise SystemExit('Inspect English retrieval misses above.')


if __name__ == '__main__':
    main()
