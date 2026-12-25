"""Validate the stable-ID transfer measurements and publish the card."""

from math import dist

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_31'
MANIFEST = 'evidence/feedback_31_geometry_5_2_0.json'
REPORT = 'FEEDBACK_31_READING.md'
EXPECTED = dict(StableExisting=(.8,.2,.99,.45),IndexExisting=(.2,.45,.8,.93),StableNew=(.8,.2,0,.45))


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['version'] == '5.2.0 LTS'
    assert data['cases'].keys() == EXPECTED.keys()
    summary = {}
    for name,row in data['cases'].items():
        before, after = row['base'],row['result']
        assert before['points'] == after['points']
        assert all(before['fields'][key] == after['fields'][key] for key in ('stable_id','keep_tag'))
        result = after['fields']['finish_mix']
        assert dist(result,EXPECTED[name]) < 1e-6
        summary[name] = dict(ids=after['fields']['stable_id'],finish_mix=result,points_and_other_fields_preserved=True)
    return dict(data,measurement_summary=summary,blend_sha256=sha(OUTPUT/'transfer_attributes_id_cases.blend'),
                script_sha256=sha(ROOT/'src/vrecon/scene/manual_transfer_attributes_by_id.py'))


def recipe():
    card = 'cards/transfer_attributes_by_stable_id.md'
    checks = [
        'Confirm a stable unique ID on the same intended source and target domain.',
        'Use a names list and verify the connected output and intended names before evaluating transfer.',
        'Check reordered and unmatched IDs and preserve or set defaults intentionally.',
    ]
    sources = ('modeling/geometry_nodes/attribute/transfer_attributes.html','modeling/geometry_nodes/attribute/get_attribute_names.html')
    return dict(id='transfer_attributes_by_stable_id',card=card,card_sha256=sha(RESEARCH/card),
        tags=['transfer attributes by stable id','reordered point attribute transfer','missing point id'],
        search_phrases=['transfer attributes by stable id'],japanese_aliases=[],
        symptoms=['Reordering vertices moves attribute values to the wrong points','An unmatched point has a surprising default'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='NOT_APPLICABLE',tested_device='CPU',
        mechanism_probe_engine_scope='Point-domain transfer of one Float attribute using stable integer IDs and an index control.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in sources},claims=[
            dict(id='stable-id-versus-index',statement='Stable IDs preserved the intended attribute correspondence after reordering. The unmatched point retained its existing value or received zero for the new Float attribute.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=False,
                evidence_ref=MANIFEST+'#/measurement_summary',supporting_evidence_refs=[MANIFEST+'#/cases'])])


if __name__ == '__main__':
    publish(31,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=10,expected_figures=12,rendered=False,
            summary='Ten Geometry Nodes operation pages and twelve figures, plus one stable-ID transfer recipe.')
