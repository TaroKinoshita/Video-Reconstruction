"""Validate the first-surface visibility control and publish its card."""

from math import dist,isclose

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_30'
MANIFEST = 'evidence/feedback_30_geometry_5_2_0.json'
REPORT = 'FEEDBACK_30_READING.md'


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['version'] == '5.2.0 LTS'
    cases = data['cases']
    for key,row in cases.items():
        u,v,depth = row['screen_depth']
        assert 0 < u < 1 and 0 < v < 1 and depth > 0
        assert isclose(row['intended_distance'],dist(data['points'][key],data['origin']),abs_tol=1e-6)
    hidden, visible, miss = (cases[k] for k in ('occluded','visible','miss'))
    assert hidden['hit'] and hidden['surface_id'] == 22 and hidden['hit_distance'] == 3
    assert hidden['intended_distance'] == 5 and hidden['hit_position'] == [0,0,2]
    assert visible['hit'] and visible['surface_id'] == 11 and visible['hit_position'] == data['points']['visible']
    assert isclose(visible['hit_distance'],visible['intended_distance'],abs_tol=1e-6)
    assert not miss['hit'] and miss['hit_distance'] == miss['ray_length']
    unlinked = data['unlinked_source_position']
    assert all(unlinked[key]['hit'] and unlinked[key]['hit_distance']==0 and unlinked[key]['surface_id']==11
               for key in ('occluded','visible'))
    return dict(data,blend_sha256=sha(OUTPUT/'camera_raycast_visibility.blend'),
                script_sha256=sha(ROOT/'src/vrecon/scene/manual_camera_raycast_visibility.py'))


def recipe():
    card = 'cards/camera_raycast_visibility.md'
    checks = [
        'Confirm a forward point in frame, perspective camera, modeled target surfaces and common coordinate space.',
        'Link the camera origin to Source Position and compare ray length with Euclidean distance to the intended point.',
        'Gate outputs with Is Hit, then compare the first surface and distance against the expected result.',
    ]
    sources = ('modeling/geometry_nodes/geometry/sample/raycast.html','modeling/geometry_nodes/utilities/vector/3d_to_screen_space.html')
    return dict(id='camera_raycast_visibility',card=card,card_sha256=sha(RESEARCH/card),
        tags=['camera raycast visibility first surface','camera visibility occlusion','raycast origin hits at zero distance'],
        search_phrases=['camera raycast visibility'],japanese_aliases=[],
        symptoms=['A point is inside the camera frame but may be occluded','Raycast source reports a hit at zero distance'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='NOT_APPLICABLE',tested_device='CPU',
        mechanism_probe_engine_scope='Evaluated Geometry Nodes Raycast on three candidate points and two opaque surfaces from one fixed perspective camera.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in sources},claims=[
            dict(id='first-hit-and-camera-origin',statement='Explicit camera rays separated the foreground hit, visible receiver and miss. An unlinked source produced zero-distance self-hits.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=False,
                evidence_ref=MANIFEST+'#/cases',supporting_evidence_refs=[MANIFEST+'#/unlinked_source_position'])])


if __name__ == '__main__':
    publish(30,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=17,expected_figures=18,rendered=False,
            summary='Seventeen attribute, material and geometry pages, eighteen figures and one camera first-surface recipe.')
