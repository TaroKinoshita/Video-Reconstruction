"""Publish the inset stitch path comparison and reviewed source pages."""

import struct

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_48'
REPORT = 'FEEDBACK_48_READING.md'
CARD = 'cards/cloth_inset_stitch_path.md'
MANIFEST = 'evidence/feedback_48_renders_5_2_0.json'
SOURCES = ['modeling/geometry_nodes/mesh/read/edge_neighbors.html',
           'modeling/geometry_nodes/mesh/operations/mesh_to_curve.html',
           'modeling/geometry_nodes/curve/operations/curve_to_mesh.html']


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert (data['version'], data['engine']) == ('5.2.0 LTS', 'CYCLES')
    results = data['results']
    assert data['expected_path_edges'] == {'perimeter': 160, 'inset': 144}
    for mode, counts in results.items():
        expected = data['expected_path_edges'].get(mode, 0) * data['profile_resolution']
        assert counts['profile_faces'] == counts['profile_vertices'] == expected
    assert results['perimeter']['x_span_m'] - results['inset']['x_span_m'] > 0.05
    assert data['flat_inset']['profile_faces'] == results['inset']['profile_faces']
    assert data['flat_inset']['z_span_m'] < 0.005 and results['inset']['z_span_m'] > 0.14
    assert data['restored'] == results['inset']
    records = []
    for case in results:
        image = OUTPUT / f'{case}.png'
        with image.open('rb') as png:
            assert struct.unpack('>II', png.read(24)[16:24]) == (640, 480)
        records.append(dict(case=case, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'cloth_stitch_path.blend'),
                script_sha256=sha(ROOT / 'src/vrecon/scene/manual_cloth_stitch_path.py'),
                visual_reading='The selected inset edge loop retains a visible cloth margin and follows the deformed surface.')
    conditions = [
        'Author the inset loop as a Boolean Edge attribute before deformation and keep the edge topology through deformation.',
        'Evaluate Mesh to Curve after deformation, using the attribute for the interior path or one-face edges for a perimeter.',
        'Check the cut edge, the exposed seam and a strong fold at the shot camera. This fixture uses continuous thread.',
    ]
    recipe = dict(id='cloth_inset_stitch_path', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['cloth stitch line', 'napkin hem', 'edge attribute', 'mesh to curve', 'inset seam'],
        search_phrases=['cloth stitch line hugs the cut edge', 'napkin hem needs an inset stitch line', 'stitch line slides off cloth folds'],
        japanese_aliases=[], symptoms=['Cloth stitch line hugs the cut edge', 'Stitch line slides off cloth folds'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Evaluated Geometry Nodes paths and three Cycles CPU renders on a shape-key-draped cloth.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={key: sha(SOURCE / key) for key in SOURCES}, claims=[
            dict(id='marked-inset-edges-follow-deformation',
                statement='Selecting marked inset edges produced the interior thread path and preserved its topology across the drape change.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/results',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/flat_inset'])])
    publish(48, data, recipe, reviewed_on='2026-12-08', expected_pages=29, expected_figures=30,
            summary='Twenty-nine priority topology, mesh writing and field articles, 30 figures and an inset cloth stitch path technique.')


if __name__ == '__main__':
    main()
