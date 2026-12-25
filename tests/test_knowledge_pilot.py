import json

import pytest
from jsonschema import ValidationError

from vrecon.knowledge_mcp import Knowledge, RESEARCH


@pytest.fixture(scope='module')
def knowledge():
    return Knowledge()


SCOPE = {'blender_version': '5.2.0', 'engine': 'CYCLES'}


def test_lighting_setup_filters_scene_specific_cards(knowledge):
    query = 'window shadow softness and practical lamp pool'
    params = dict(query=query, scope=SCOPE, include_recipe=True, include_workflow=True)
    daylight = knowledge.call('blender_knowledge_search', params)
    assert daylight['workflow']['id'] == 'curtained_window_lighting'
    assert daylight['workflow']['units'][0]['tested_lighting_setups'] == ['window_daylight']
    for setup in ('studio_key_fill', 'practical_only'):
        scope = dict(SCOPE, lighting_setup=setup)
        filtered = knowledge.call('blender_knowledge_search', dict(params, scope=scope))
        assert all(hit['id'] not in knowledge.lighting_setups for hit in filtered['hits'])
        assert filtered['workflow'] is None
        fetched = knowledge.call('blender_knowledge_get', dict(ids=['window_key_practical_balance'], scope=scope))
        assert fetched['units'][0]['usage_gate']['state'] == 'revalidate_lighting_setup'


def test_complete_cards_conditions_and_claims_retained(knowledge):
    assert {'uv_mapped_surface','straight_veneer','broadleaf_houseplant'} <= knowledge.units.keys()
    normalized = [u for u in knowledge.units.values() if u['metadata_status'] == 'normalized']
    assert len(normalized) >= 38
    for unit in normalized:
        fetched = knowledge.call('blender_knowledge_get', {'ids': [unit['id']], 'scope': SCOPE})['units'][0]
        assert fetched['text'] == (RESEARCH / unit['metadata']['card']).read_text(encoding='utf-8')
        assert fetched['mandatory_conditions'] == unit['metadata']['mandatory_conditions']
        assert fetched['metadata']['claims'] == unit['metadata']['claims']
        for claim in fetched['metadata']['claims']:
            for ref in [claim['evidence_ref'], *claim.get('supporting_evidence_refs', [])]:
                assert knowledge.resolve(ref)['reference'] == ref


def test_scope_is_conservative(knowledge):
    unit = knowledge.units['uv_mapped_surface']
    assert knowledge.scope(unit, SCOPE) == 'tested_runtime_engine_only'
    assert knowledge.scope(unit, dict(SCOPE, blender_version='5.2.3')) == 'mismatch'
    assert knowledge.scope(unit, dict(SCOPE, engine='EEVEE')) == 'mismatch'
    assert knowledge.scope(unit, dict(SCOPE, engine='UNKNOWN')) == 'unknown'
    assert knowledge.scope(unit, dict(SCOPE, blender_version=None)) == 'unknown'
    assert knowledge.scope(unit, dict(SCOPE, blender_version='5.2')) == 'unknown'
    for unit in knowledge.units.values():
        if unit['metadata_status'] != 'normalized':
            assert knowledge.scope(unit, SCOPE) == 'unverified'


def test_geometry_recipe_requires_runtime_but_no_render_engine(knowledge):
    id_ = 'mesh_symmetry_repair'
    for engine in ('CYCLES', 'EEVEE', 'UNKNOWN'):
        card = knowledge.get([id_], dict(SCOPE, engine=engine))['units'][0]
        assert card['scope_assessment'] == 'tested_runtime_only'
        assert card['usage_gate']['state'] == 'needs_scene_checks'
    unit = knowledge.units[id_]
    assert knowledge.scope(unit, dict(SCOPE, blender_version='5.2.1')) == 'mismatch'
    assert knowledge.scope(unit, dict(SCOPE, blender_version=None)) == 'unknown'


def test_known_symptom_alias_and_pagination(knowledge):
    result = knowledge.call('blender_knowledge_search', {'query':'模様が伸びる', 'scope':SCOPE})
    assert result['hits'][0]['id'] == 'uv_mapped_surface'
    args = dict(query='mesh', scope=SCOPE, limit=1)
    first = knowledge.search(**args)
    second = knowledge.search(**args, cursor=first['next_cursor'])
    assert first['hits'][0]['id'] != second['hits'][0]['id']
    with pytest.raises(ValueError):
        knowledge.search(**dict(args, query='different'), cursor=first['next_cursor'])


@pytest.mark.parametrize('reference', ['../../CLAUDE.md', 'C:/Users/kinos/.claude.json', 'evidence/uv_policy_summary_5_2_0.json#/cases/not_registered'])
def test_evidence_paths_are_allowlisted(knowledge, reference):
    with pytest.raises(ValueError):
        knowledge.call('blender_knowledge_evidence', {'reference':reference})


def test_bad_ids_and_schema_fail_closed(knowledge):
    with pytest.raises(ValueError):
        knowledge.call('blender_knowledge_get', {'ids':['../secret'], 'scope':SCOPE})
    with pytest.raises(ValidationError):
        knowledge.call('blender_knowledge_search', {'query':'UV', 'scope':SCOPE, 'limit':6})
    with pytest.raises(ValidationError):
        knowledge.call('blender_knowledge_search', {'query':'UV', 'scope':SCOPE, 'path':'private'})


def test_budget_never_silently_truncates(knowledge, monkeypatch):
    monkeypatch.setattr('vrecon.knowledge_mcp.MAX_OUTPUT', 100)
    with pytest.raises(ValueError, match='no conditions were silently removed'):
        knowledge.call('blender_knowledge_get', {'ids':['uv_mapped_surface'], 'scope':SCOPE})


def test_direct_candidate_is_complete_and_requires_checks(knowledge):
    result=knowledge.call('blender_knowledge_search', dict(query='straight furniture veneer',scope=SCOPE,include_recipe=True))
    assert result['top_candidate']['id']=='straight_veneer'
    unit=result['top_candidate']
    assert unit['text']==knowledge.units['straight_veneer']['text']
    assert unit['mandatory_conditions']==knowledge.units['straight_veneer']['mandatory_conditions']
    assert unit['usage_gate']['state']=='needs_scene_checks'
    assert any('dimensions' in c for c in unit['usage_gate']['before_apply'])
    assert 'not execution blocking' in unit['usage_gate']['enforcement']


def test_application_omits_search_metadata_but_retains_evidence(knowledge):
    args=dict(ids=['uv_mapped_surface'],scope=SCOPE)
    app=knowledge.get(**args)['units'][0]
    audit=knowledge.get(**args,detail='audit')['units'][0]
    assert 'tags' not in app['metadata'] and 'tags' in audit['metadata']
    for field in ['claims','source_sha256','tested_runtime','tested_engine']:
        assert app['metadata'][field]==audit['metadata'][field]
    assert app['mandatory_conditions']==audit['mandatory_conditions']
    assert len(json.dumps(app)) < len(json.dumps(audit))


def test_more_than_three_ids_has_actionable_error(knowledge):
    with pytest.raises(ValidationError,match='at most 3 IDs'):
        knowledge.call('blender_knowledge_get',dict(ids=['one','two','three','four'],scope=SCOPE))


def test_evidence_load_is_lazy_and_cached_per_file():
    knowledge=Knowledge()
    assert not knowledge._evidence_cache
    reference='evidence/uv_policy_summary_5_2_0.json#/cases/triangle_ngon'
    first=knowledge.resolve(reference)
    assert len(knowledge._evidence_cache)==1
    second=knowledge.resolve(reference)
    assert first==second and len(knowledge._evidence_cache)==1


def test_source_only_never_inherits_neighbor_runtime_evidence(knowledge):
    unit=knowledge.get(['source:modeling/geometry_nodes/mesh/primitives/grid.html'],SCOPE)['units'][0]
    assert unit['scope_assessment']=='unverified'
    assert not unit['metadata']['api_checked'] and not unit['metadata']['visually_checked']
    assert unit['usage_gate']['state']=='needs_scene_checks'


def test_manual_section_has_exact_boundary(knowledge):
    source = 'source:animation/keyframes/introduction.html'
    reply = knowledge.call('blender_manual_read', {'id': source, 'part': 'section', 'heading': 2})
    assert reply['heading']['text'] == 'Interpolation'
    assert reply['text'].startswith('## Interpolation')
    assert 'Graph Editor' in reply['text']
    assert '## Keyframe Types' not in reply['text']


def test_evidence_projection_stays_inside_registered_reference(knowledge):
    reference = 'evidence/transfer_checks_2026_12_14.json#/uv'
    reply = knowledge.call('blender_knowledge_evidence', {'reference': reference,
                                                         'path': ['stretched', 'peak_ratio']})
    assert reply['value'] == 2.0
    with pytest.raises(ValueError):
        knowledge.call('blender_knowledge_evidence', {'reference': reference, 'path': ['..']})


def test_window_workflow_preserves_order_conditions_and_scope(knowledge):
    query = 'ガラスを入れると日差しが消える'
    plain = knowledge.search(query, SCOPE)
    assert 'workflow' not in plain
    result = knowledge.call('blender_knowledge_search', dict(query=query, scope=dict(SCOPE, engine='EEVEE'),
        include_recipe=True, include_workflow=True))
    workflow = result['workflow']
    assert workflow['matched_card_id'] == 'window_glazing_daylight'
    ids = ['window_sun_patch','layered_window_exterior','window_glazing_daylight']
    assert [step['id'] for step in workflow['steps']] == [unit['id'] for unit in workflow['units']] == ids
    assert all(unit['scope_assessment']=='mismatch' and unit['usage_gate']['state']=='revalidate_runtime_engine'
               for unit in workflow['units'])
    assert all(unit['mandatory_conditions'] and unit['metadata']['claims'] for unit in workflow['units'])
    assert 'top_candidate' not in result


def test_window_workflow_does_not_expand_unrelated_search(knowledge):
    result = knowledge.search('straight furniture veneer', SCOPE, include_recipe=True, include_workflow=True)
    assert result['workflow'] is None
    assert result['top_candidate']['id'] == 'straight_veneer'


def test_curated_phrase_matches_complete_token_sequence(knowledge):
    result = knowledge.search('Window glass and curtain coverage: floor sunlight', SCOPE, include_recipe=True)
    assert result['hits'][0]['why_match'] == 'Matched a curated search phrase.'
    card = result['top_candidate']
    assert card['id'] == 'curtains_and_glazing_daylight'
    assert card['mandatory_conditions']
    assert 'search_phrases' not in card['metadata']
    for query in ('pleated window curtains', 'window glass sun patch disappears', 'curtain coverage'):
        assert all(hit['why_match'] != 'Matched a curated search phrase.'
                   for hit in knowledge.search(query, SCOPE)['hits'])


@pytest.mark.parametrize('query', [
    'weave not visible',
    'throw looks like plain sheet',
    'gingham',
    'woven blanket texture',
    'fabric pattern washed out',
])
def test_woven_textile_symptoms_find_the_appearance_card_first(knowledge, query):
    result = knowledge.search(query, SCOPE, include_recipe=True)
    assert result['hits'][0]['id'] == 'woven_textile_appearance'
    assert result['top_candidate']['id'] == 'woven_textile_appearance'
