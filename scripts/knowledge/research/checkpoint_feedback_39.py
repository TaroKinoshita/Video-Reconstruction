"""Publish the measured scallop-relief controls and reading notes."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_39'
REPORT = 'FEEDBACK_39_READING.md'
CARD = 'cards/scallop_knee_relief_depth.md'
MANIFEST = 'evidence/feedback_39_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    assert data['ribs'] == 7
    controls = data['cases']
    flat, shallow, deep = [controls[mode]['evaluated_max_displacement_m']
                           for mode in ('no_ribs', 'shallow_ribs', 'deep_ribs')]
    assert flat == 0 and abs(8*shallow - deep) < 1e-6
    assert 0.006 < deep < 0.007
    assert all(c['maximum_measurement_error_m'] < 1e-6 for c in controls.values())
    records = []
    for mode in controls:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'shell_relief.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_shell_relief.py'),
        visual_reading='At the locked camera, the shallow case has soft flutes, and the deeper case has more distinct ridge highlights and dark grooves under the same side light.')
    conditions = [
        'Use a distinct curved fan surface with rounded profiles, sampled crests and valleys, and relief tapered at the hub and rim.',
        'Keep Basis, editable relief control and separate backing thickness. Inspect fit against the actual shank.',
        'Compare depth at the intended footprint under matched light. Verify the evaluated geometry and reopen the saved file.',
    ]
    sources = ['modeling/curves/introduction.html', 'modeling/geometry_nodes/mesh/operations/subdivide_mesh.html',
               'animation/shape_keys/introduction.html', 'render/materials/components/displacement.html']
    recipe = dict(id='scallop_knee_relief_depth', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['cabriole leg', 'carved shell', 'fan ribs', 'ornament relief', 'shape key depth'],
        search_phrases=['shell carving is almost invisible', 'shell relief too shallow', 'scallop ribs disappear'],
        japanese_aliases=[], symptoms=['Shell carving is almost invisible', 'Scallop ribs disappear at shot distance'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Fixed Cycles CPU test at 640 by 480 on one curved knee insert.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='shape-key-controlled-ribs',
                statement='The saved editable depth varies the evaluated fan relief. The deeper control separates crests from grooves more clearly in the locked side-lit view.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/cases',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/visual_reading'])])
    publish(39, data, recipe, reviewed_on='2026-12-08', expected_pages=10, expected_figures=10,
            summary='Ten curve and mesh pages, ten figures and one editable scallop relief technique.')


if __name__ == '__main__':
    main()
