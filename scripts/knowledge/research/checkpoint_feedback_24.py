"""Validate the native shape-key operation results and publish the recipe."""

from math import isclose

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_24'
MANIFEST = 'evidence/feedback_24_geometry_5_2_0.json'
REPORT = 'FEEDBACK_24_READING.md'
EXPECTED = dict(absolute_blend=.10,relative_delta=-.05,propagate_positions=-.20)


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['version'] == '5.2.0 LTS'
    assert data['cases'].keys() == EXPECTED.keys()
    summary = {}
    for name,row in data['cases'].items():
        before, after = row['before'],row['after']
        assert before['Source']['reference'] == 'Reference'
        assert all(before[key]['points'][1:] == after[key]['points'][1:] for key in after)
        assert all(before[key]['reference'] == after[key]['reference'] for key in after)
        assert isclose(after['Target']['points'][0][2],EXPECTED[name],abs_tol=1e-6)
        if name == 'propagate_positions':
            assert all(value['points'][0] == before['Target']['points'][0] for value in after.values())
        else:
            assert all(before[key] == after[key] for key in before if key != 'Target')
        summary[name] = dict(operator=row['operator'],selected_z_before={k:v['points'][0][2] for k,v in before.items()},
            selected_z_after={k:v['points'][0][2] for k,v in after.items()},unselected_preserved=True,
            source_relative_to=after['Source']['reference'])
    return dict(data,measurement_summary=summary,blend_sha256=sha(OUTPUT/'shape_correction_cases.blend'),
                script_sha256=sha(ROOT/'src/vrecon/scene/manual_shape_correction_transfer.py'))


def recipe():
    card = 'cards/shape_key_transfer_preserve_variation.md'
    checks = [
        'Confirm the destination key, selected vertices, source shape and source Relative To key.',
        'Choose absolute interpolation, relative offset or shared coordinates based on intended variation.',
        'Verify the edited selected coordinates, unchanged control points and key links before checking playback.',
    ]
    sources = ('modeling/meshes/editing/vertex/blend_shape.html','modeling/meshes/editing/vertex/propagate_shapes.html',
               'animation/shape_keys/shape_keys_panel.html')
    return dict(id='shape_key_transfer_preserve_variation',card=card,card_sha256=sha(RESEARCH/card),
        tags=['shape key transfer preserve variation','blend from shape relative delta','propagate to shapes overwrite'],
        search_phrases=['shape key transfer preserve variation'],japanese_aliases=[],
        symptoms=['A shape correction replaces the existing expression','Propagating a vertex edit erases shape differences'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='NOT_APPLICABLE',tested_device='CPU',
        mechanism_probe_engine_scope='Native Edit Mode on one selected quad vertex and four relative shape keys.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in sources},claims=[
            dict(id='three-shape-edit-outcomes',statement='Absolute interpolation, additive reference delta and propagation produced different selected positions while preserving unselected coordinates.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=False,
                evidence_ref=MANIFEST+'#/measurement_summary',supporting_evidence_refs=[MANIFEST+'#/cases'])])


if __name__ == '__main__':
    publish(24,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=7,expected_figures=2,rendered=False,
            summary='Seven modifier and cache pages, two figures and one shape-key recipe with three native Blender cases.')
