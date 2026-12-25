"""Check Blender geometry readback and index the symmetry card."""

from math import isclose

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_18'
MANIFEST = 'evidence/feedback_18_geometry_5_2_0.json'
REPORT = 'FEEDBACK_18_READING.md'


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['version'] == '5.2.0 LTS'
    cases = data['cases']
    assert len(cases) == 4
    for name,row in cases.items():
        before, after = row['before'], row['after']
        assert before['location'] == after['location'] and before['rotation'] == after['rotation']
        if name.startswith('snap_'):
            assert len(after['vertices']) == 7 and after['vertices'][6] == before['vertices'][6]
            assert all(before[key] == after[key] for key in ('edges','faces','face_uvs'))
    negative = cases['snap_from_negative']
    assert negative['before']['vertices'][:4] == negative['after']['vertices'][:4]
    assert negative['after']['vertices'][4:6] == [[1,0,0],[1,1,0]]
    averaged = cases['snap_average']['after']['vertices']
    assert all(isclose(a,b,abs_tol=1e-6) for a,b in zip(averaged[0],(-1.02,.01,0)))
    assert all(isclose(a,b,abs_tol=1e-6) for a,b in zip(averaged[4],(1.02,.01,0)))
    tight = cases['snap_tight']
    assert tight['before'] == tight['after']
    symmetrical = cases['symmetrize_from_negative']['after']
    assert len(symmetrical['vertices']) == 6 and list(map(len,symmetrical['faces'])) == [4,4]
    assert all(u == .25 for face in symmetrical['face_uvs'] for u,_ in face)
    return dict(data,blend_sha256=sha(OUTPUT/'mesh_symmetry_cases.blend'),
                script_sha256=sha(ROOT/'src/vrecon/scene/manual_mesh_symmetry_repair.py'))


def recipe():
    card = 'cards/mesh_symmetry_repair.md'
    checks = [
        'Confirm the local mirror plane, source direction and whether the destination topology should be preserved.',
        'For positional snapping, inspect pairing tolerance and verify unmatched vertices after the operator returns.',
        'Before replacing one half, preserve a copy and compare the resulting geometry, loop UVs and intentional asymmetry.',
    ]
    return dict(id='mesh_symmetry_repair',card=card,card_sha256=sha(RESEARCH/card),
        tags=['snap to symmetry versus symmetrize','mesh symmetry repair','preserve existing UVs','symmetry_snap'],
        search_phrases=['snap to symmetry versus symmetrize'],japanese_aliases=[],
        symptoms=['A nearly symmetrical mesh has drifted on one side','Symmetry repair must preserve topology and UVs'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='NOT_APPLICABLE',tested_device='CPU',
        mechanism_probe_engine_scope='Native Edit Mode mesh operators on a planar fixture. No renderer involved.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in ('modeling/meshes/editing/mesh/snap_symmetry.html','modeling/meshes/editing/mesh/symmetrize.html')},
        claims=[dict(id='repair-versus-replace',statement='Positional snapping preserved the tested connectivity and UVs while Symmetrize replaced the destination face, vertex and UV data.',
            documented=False,api_checked=True,numerically_checked=True,visually_checked=False,
            evidence_ref=MANIFEST+'#/cases')])


if __name__ == '__main__':
    publish(18,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=7,expected_figures=22,rendered=False,
            summary='Seven vertex editing pages, 22 unique figures and one native symmetry repair card with four Blender cases.')
