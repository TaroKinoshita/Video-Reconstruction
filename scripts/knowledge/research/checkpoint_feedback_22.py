"""Validate evaluated attachment poses and publish the Hook recipe."""

from math import acos, degrees, dist, isclose

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_22'
MANIFEST = 'evidence/feedback_22_geometry_5_2_0.json'
REPORT = 'FEEDBACK_22_READING.md'


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['version'] == '5.2.0 LTS'
    rest, moved = data['rest'],data['moved']
    vertices = moved['evaluated_world']
    assert rest['base_local'] == moved['base_local'] and rest['evaluated_world'][3] == vertices[3]
    assert all(dist(a,b) > .1 for a,b in zip(rest['evaluated_world'][:3],vertices[:3]))
    summary = {}
    for name,after in moved['children'].items():
        before = rest['children'][name]
        dot = abs(sum(a*b for a,b in zip(before['rotation'],after['rotation'])))
        summary[name] = dict(parent_type=after['parent_type'],location=after['location'],
            movement=dist(before['location'],after['location']),turn_degrees=2*degrees(acos(min(1,dot))))
    point, triangle = summary['PointChild'],summary['TriangleChild']
    assert summary['ObjectChild']['movement'] == 0 and summary['ObjectChild']['turn_degrees'] == 0
    assert dist(point['location'],vertices[0]) < 1e-6 and point['turn_degrees'] == 0
    centroid = [sum(axis)/3 for axis in zip(*vertices[:3])]
    assert dist(centroid,triangle['location']) < 1e-6 and isclose(triangle['turn_degrees'],45,abs_tol=1e-4)
    return dict(data,measurement_summary=summary,blend_sha256=sha(OUTPUT/'hook_vertex_parent_cases.blend'),
                script_sha256=sha(ROOT/'src/vrecon/scene/manual_hook_vertex_parent.py'))


def recipe():
    card = 'cards/hook_and_vertex_parent_attachment.md'
    checks = [
        'Identify whether the controller should deform vertices or a child should follow evaluated vertices.',
        'Verify original indices, rest transforms and a noncollinear triangle before attaching a rotating child.',
        'Inspect evaluated vertex and child transforms in at least two poses before applying to the target shot.',
    ]
    sources = ('modeling/meshes/editing/vertex/make_vertex_parent.html','modeling/modifiers/deform/hooks.html')
    return dict(id='hook_and_vertex_parent_attachment',card=card,card_sha256=sha(RESEARCH/card),
        tags=['hook versus vertex parenting','attachment follows mesh deformation','three vertex parent rotation'],
        search_phrases=['hook versus vertex parenting'],japanese_aliases=[],
        symptoms=['An attached object does not follow a vertex deformation','A child moves but does not rotate with the deformed patch'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='NOT_APPLICABLE',tested_device='CPU',
        mechanism_probe_engine_scope='Evaluated Hook and vertex parenting transforms on one noncollinear planar triangle. No renderer involved.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in sources},claims=[
            dict(id='attachment-transform-by-parent-mode',statement='The Hook moved the three bound vertices. The one-vertex child followed position, while the three-vertex child followed centroid and 45 degrees of rotation.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=False,
                evidence_ref=MANIFEST+'#/measurement_summary',supporting_evidence_refs=[MANIFEST+'#/rest',MANIFEST+'#/moved'])])


if __name__ == '__main__':
    publish(22,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=7,expected_figures=33,rendered=False,
            summary='Seven deform modifier pages, 33 figures and one Hook and attachment card with two evaluated poses.')
