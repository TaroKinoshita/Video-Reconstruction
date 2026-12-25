"""Validate the rotation and two-axis alignment probe."""

from math import dist,sqrt

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_28'
MANIFEST = 'evidence/feedback_28_geometry_5_2_0.json'
REPORT = 'FEEDBACK_28_READING.md'
DIAGONAL = 1/sqrt(2)
EXPECTED = dict(local_x=(0,0,1),local_z=(0,-1,0),global_x=(0,1,0),global_z=(1,0,0),
                aligned_x=(1,0,0),aligned_z=(0,DIAGONAL,DIAGONAL))


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['version'] == '5.2.0 LTS'
    assert data['directions'].keys() == EXPECTED.keys()
    max_error = max(dist(data['directions'][name],expected) for name,expected in EXPECTED.items())
    assert max_error < 1e-6
    return dict(data,expected_directions=EXPECTED,max_direction_error=max_error,
                blend_sha256=sha(OUTPUT/'rotation_composition_cases.blend'),
                script_sha256=sha(ROOT/'src/vrecon/scene/manual_rotation_local_global.py'))


def recipe():
    card = 'cards/rotation_space_and_axis_alignment.md'
    checks = [
        'Confirm the initial orientation, node evaluation space and the asset axes that should face forward and up.',
        'Verify the chosen Local or Global composition by checking where two known basis vectors land.',
        'For surface placement, confirm the normal and secondary direction are usable and check the evaluated roll.',
    ]
    sources = ('rotate_rotation','rotate_vector','axes_to_rotation')
    return dict(id='rotation_space_and_axis_alignment',card=card,card_sha256=sha(RESEARCH/card),
        tags=['local versus global rotation composition','two axis alignment','axes to rotation normal and tangent'],
        search_phrases=['local versus global rotation composition'],japanese_aliases=[],
        symptoms=['An additional turn uses the wrong axis','A surface instance faces outward but has the wrong roll'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='NOT_APPLICABLE',tested_device='CPU',
        mechanism_probe_engine_scope='Evaluated Geometry Nodes on one point, two 90-degree compositions and one tilted axis pair.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={f'modeling/geometry_nodes/utilities/rotation/{name}.html':sha(
            SOURCE/f'modeling/geometry_nodes/utilities/rotation/{name}.html') for name in sources},claims=[
            dict(id='rotation-space-and-axis-priority',statement='The two composition spaces send the basis axes to different directions. In the tested nonorthogonal pair Axes to Rotation aligned its primary axis and corrected the secondary axis.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=False,
                evidence_ref=MANIFEST+'#/directions',supporting_evidence_refs=[MANIFEST+'#/expected_directions'])])


if __name__ == '__main__':
    publish(28,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=16,expected_figures=41,rendered=False,
            summary='The Vector Utilities family review with sixteen pages and 41 figures, plus one evaluated rotation recipe.')
