"""Validate named attribute outputs from the Geometry Nodes matrix probe."""

from math import dist,isclose

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_27'
MANIFEST = 'evidence/feedback_27_geometry_5_2_0.json'
REPORT = 'FEEDBACK_27_READING.md'


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['version'] == '5.2.0 LTS'
    regular = data['cases']['RegularMatrix']['values']
    singular = data['cases']['SingularMatrix']['values']
    assert regular['invertible'] and not singular['invertible']
    assert isclose(regular['determinant'],24,abs_tol=1e-5) and singular['determinant'] == 0
    assert dist(regular['forward_point'],(4,22,26)) < 1e-5
    assert dist(regular['forward_direction'],(-6,2,-4)) < 1e-5
    assert dist(regular['inverse_result'],data['input']) < 1e-5
    assert singular['inverse_result'] == singular['forward_point'] and dist(singular['forward_point'],(10,22,26)) < 1e-5
    assert all(value['project_negative_w'] == [.5,1,-.5] for value in (regular,singular))
    return dict(data,measurement_summary=dict(input=data['input'],regular=regular,singular=singular),
                blend_sha256=sha(OUTPUT/'matrix_point_direction_cases.blend'),
                script_sha256=sha(ROOT/'src/vrecon/scene/manual_matrix_point_direction.py'))


def recipe():
    card = 'cards/matrix_point_direction_inverse.md'
    checks = [
        'Confirm whether each input represents a point, direction or projected point.',
        'Check the Invertible output before using the inverse and verify a round trip on known coordinates.',
        'Check coordinate space, axis conventions and projective W separately before using a camera matrix.',
    ]
    nodes = ('transform_point','transform_direction','invert_matrix','project_point')
    return dict(id='matrix_point_direction_inverse',card=card,card_sha256=sha(RESEARCH/card),
        tags=['transform point versus direction','invert matrix singular fallback','project point negative w'],
        search_phrases=['transform point versus direction'],japanese_aliases=[],
        symptoms=['A transformed direction unexpectedly moves or changes length','A singular inverse appears to leave a point unchanged'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='NOT_APPLICABLE',tested_device='CPU',
        mechanism_probe_engine_scope='Evaluated Geometry Nodes named attributes on one point, two TRS cases and one projective control.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={f'modeling/geometry_nodes/utilities/matrix/{name}.html':sha(
            SOURCE/f'modeling/geometry_nodes/utilities/matrix/{name}.html') for name in nodes},claims=[
            dict(id='point-direction-inversion-and-w',statement='Point and direction differ by translation. The zero-scale inverse returned a fallback, and Project Point divided by absolute W for the negative-W control.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=False,
                evidence_ref=MANIFEST+'#/measurement_summary',supporting_evidence_refs=[MANIFEST+'#/cases'])])


if __name__ == '__main__':
    publish(27,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=12,expected_figures=11,rendered=False,
            summary='The Rotation Utilities family review with twelve pages and eleven figures, plus one evaluated matrix recipe.')
