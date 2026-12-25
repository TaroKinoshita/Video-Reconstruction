"""Validate the cleanup geometry and index compact application evidence."""

from math import isclose

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_19'
MANIFEST = 'evidence/feedback_19_geometry_5_2_0.json'
REPORT = 'FEEDBACK_19_READING.md'
EXPECTED = dict(below_seams=(12,0),joins_target_seam=(10,1),closes_intentional_gap=(8,2),
                unapplied_x_scale=(10,1),degenerate_dissolve=(12,0))


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['version'] == '5.2.0 LTS'
    assert data['cases'].keys() == EXPECTED.keys()
    summary = {}
    for name,row in data['cases'].items():
        before, after = row['before'], row['after']
        assert before['shared_edges'] == 0 and len(before['vertices']) == 12
        assert before['scale'] == after['scale']
        assert (len(after['vertices']),after['shared_edges']) == EXPECTED[name]
        assert list(map(len,after['faces'])) == [4,4,4] and before['face_uvs'] == after['face_uvs']
        first_gap = before['vertices'][4][0]-before['vertices'][1][0]
        assert isclose(first_gap,.002,abs_tol=1e-6)
        summary[name] = dict(threshold=row['threshold'],operator=row['operator'],vertices=len(after['vertices']),
            shared_edges=after['shared_edges'],faces=len(after['faces']),face_uvs_preserved=True,
            target_gap_world=first_gap*before['scale'][0],object_scale=before['scale'])
    assert isclose(summary['unapplied_x_scale']['target_gap_world'],.02,abs_tol=1e-6)
    return dict(data,measurement_summary=summary,blend_sha256=sha(OUTPUT/'cleanup_seam_cases.blend'),
                inputs_sha256={p:sha(ROOT/p) for p in ('src/vrecon/scene/manual_mesh_cleanup_seams.py',
                    'src/vrecon/scene/manual_mesh_symmetry_repair.py')})


def recipe():
    card = 'cards/mesh_weld_preserve_panel_gaps.md'
    source = 'modeling/meshes/editing/mesh/cleanup.html'
    checks = [
        'Confirm which boundaries should join and measure the smallest intentional gap in local coordinates.',
        'Restrict cleanup to the intended selection and test with the actual object scale.',
        'Verify the resulting shared edges, remaining gaps and per-corner UV values independently.',
    ]
    return dict(id='mesh_weld_preserve_panel_gaps',card=card,card_sha256=sha(RESEARCH/card),
        tags=['merge by distance preserve panel gaps','mesh weld threshold','local merge distance','preserve loop UVs'],
        search_phrases=['merge by distance preserve panel gaps'],japanese_aliases=[],
        symptoms=['Mesh cleanup removes an intentional panel gap','Close disconnected panel edges need to become shared'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='NOT_APPLICABLE',tested_device='CPU',
        mechanism_probe_engine_scope='Native Edit Mode cleanup on three planar quads with separated loop UVs. No renderer involved.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={source:sha(SOURCE/source)},claims=[
            dict(id='threshold-and-uv-boundary',statement='A local threshold between the two tested gap widths joined only the intended boundary and retained face-corner UVs.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=False,
                evidence_ref=MANIFEST+'#/measurement_summary',supporting_evidence_refs=[MANIFEST+'#/cases'])])


if __name__ == '__main__':
    publish(19,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=7,expected_figures=37,rendered=False,
            summary='Seven mesh editing pages, 37 figures and one distance-weld recipe with five native Blender cases.')
