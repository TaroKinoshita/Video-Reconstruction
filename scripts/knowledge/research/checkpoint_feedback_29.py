"""Validate the bundled screen-space assets and the orthographic control."""

from math import dist,isclose
from pathlib import Path

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_29'
MANIFEST = 'evidence/feedback_29_geometry_5_2_0.json'
REPORT = 'FEEDBACK_29_READING.md'


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['version'] == '5.2.0 LTS'
    records = data['cases']
    front = [key for key in data['points'] if key != 'behind']
    perspective = records['perspective_open']['values']
    clamped = records['perspective_clamped']['values']
    ortho = records['orthographic_open']['values']
    raw = records['translated_probe']['values']
    transformed = records['translated_world_input']['values']
    perspective_error = max(dist(perspective[k]['reconstructed'],data['points'][k]) for k in front)
    translated_error = max(dist(transformed[k]['reconstructed'],data['points'][k]) for k in front)
    python_ortho_error = max(dist(p,data['points'][k]) for k,p in data['orthographic_python_control'].items())
    assert perspective_error < 2e-5 and translated_error < 2e-5
    assert python_ortho_error < 1e-6 and dist(ortho['center']['reconstructed'],(0,0,-4.9)) < 1e-5
    assert perspective['off_frame']['screen'][0] > 2 and perspective['behind']['depth'] == 1
    assert records['perspective_open']['python_world']['behind'][2] == -1
    assert isclose(clamped['before_near']['depth'],.1,abs_tol=1e-6) and clamped['beyond_far']['depth'] == 10
    assert all(dist(clamped[k]['screen'],perspective[k]['screen']) < 1e-6 for k in front)
    assert dist(raw['center']['screen'],perspective['center']['screen']) < 1e-6
    assert dist(transformed['center']['screen'],records['translated_world_input']['python_world']['center'][:2]) < 1e-6
    summary = dict(perspective_front_max_error=perspective_error,translated_world_input_max_error=translated_error,
                   off_frame_x=perspective['off_frame']['screen'][0],behind_asset_depth=perspective['behind']['depth'],
                   behind_signed_depth=records['perspective_open']['python_world']['behind'][2],
                   unclamped_depths=[perspective['before_near']['depth'],perspective['beyond_far']['depth']],
                   clamped_depths=[clamped['before_near']['depth'],clamped['beyond_far']['depth']],
                   ortho_asset_center_z=ortho['center']['reconstructed'][2],ortho_python_max_error=python_ortho_error)
    return dict(data,measurement_summary=summary,asset_library_sha256=sha(Path(data['asset_library'])),
                blend_sha256=sha(OUTPUT/'camera_screen_roundtrip.blend'),
                script_sha256=sha(ROOT/'src/vrecon/scene/manual_camera_screen_roundtrip.py'))


def recipe():
    card = 'cards/camera_screen_depth_roundtrip.md'
    checks = [
        'Use explicit world positions for projection and verify the reconstruction output space against the owner transform.',
        'Check signed axial depth, screen bounds and clipping independently before trusting a reconstructed point.',
        'Round-trip known points for each camera type and use a verified orthographic reconstruction when the bundled group does not match.',
    ]
    sources = ('3d_to_screen_space','screen_space_to_3d','project_with_depth')
    return dict(id='camera_screen_depth_roundtrip',card=card,card_sha256=sha(RESEARCH/card),
        tags=['camera screen depth round trip','3d to screen space coordinate conversion','orthographic screen to 3d wrong depth'],
        search_phrases=['camera screen depth round trip'],japanese_aliases=[],
        symptoms=['A translated mesh projects to the wrong image position','Orthographic reconstructed points are at the wrong depth'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='NOT_APPLICABLE',tested_device='CPU',
        mechanism_probe_engine_scope='Installed Geometry Nodes Essentials camera groups with one fixed camera per projection type and five probes.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={f'modeling/geometry_nodes/utilities/vector/{name}.html':sha(
            SOURCE/f'modeling/geometry_nodes/utilities/vector/{name}.html') for name in sources},claims=[
            dict(id='camera-type-and-coordinate-roundtrip',statement='Unclamped forward perspective points round-tripped with world input. Behind-camera depth lost its sign and the tested orthographic inverse did not reproduce Z.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=False,
                evidence_ref=MANIFEST+'#/measurement_summary',supporting_evidence_refs=[MANIFEST+'#/cases',MANIFEST+'#/orthographic_python_control'])])


if __name__ == '__main__':
    publish(29,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=10,expected_figures=11,rendered=False,
            summary='Ten sampling and selection pages, eleven figures and one camera-screen depth recipe with five runtime probes.')
