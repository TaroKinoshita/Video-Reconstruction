"""Publish the seven through-cut vent comparisons and reading notes."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_42'
REPORT = 'FEEDBACK_42_READING.md'
CARD = 'cards/through_cut_motor_vents.md'
MANIFEST = 'evidence/feedback_42_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    controls = data['cases']
    plain, raised, cut = (controls[name] for name in ('plain_panel', 'raised_slots', 'cut_slots'))
    assert plain['panel_center_ray_hits'] == raised['panel_center_ray_hits'] == raised['raised_center_ray_hits'] == 7
    assert cut['panel_center_ray_hits'] == cut['front']['nonmanifold_edges'] == 0
    assert cut['backing_center_ray_hits'] == 7
    assert abs(data['nominal_face_y'] - raised['raised_tip_y'] - 0.00878) < 1e-5
    records = []
    for mode in controls:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'recessed_vents.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_recessed_vents.py'),
        visual_reading='The raised bars project and cast outward shadows; the cut slots read as dark voids with rim highlights.')
    conditions = [
        'Use a closed front plate and closed spaced cutters that extend past both sides.',
        'Cut with Exact Difference, retain the cutters and bevel the evaluated opening edges. Position a separate dark backing.',
        'Verify the evaluated front topology, center rays and target view; confirm editable modifiers survive reopen.',
    ]
    sources = ['modeling/geometry_nodes/mesh/operations/mesh_boolean.html',
               'modeling/modifiers/generate/booleans.html', 'modeling/modifiers/generate/bevel.html']
    recipe = dict(id='through_cut_motor_vents', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['vent slots', 'recessed grilles', 'boolean difference', 'capsule cutter', 'interior baffle'],
        search_phrases=['vent slots stick out', 'vents look like black bars', 'vent slots look raised'],
        japanese_aliases=[], symptoms=['Vent slots stick out', 'Vent grille looks like surface decoration'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Seven slots on one closed front plate with three fixed Cycles CPU views at 640 by 480.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='open-vent-centers',
                statement='The cut plate was manifold and all seven center samples passed through it. The separate baffle remained the deeper visible surface.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/cases',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/visual_reading'])])
    publish(42, data, recipe, reviewed_on='2026-12-08', expected_pages=20, expected_figures=26,
            summary='Twenty Geometry Nodes entries, 26 figures and one editable through-cut vent technique.')


if __name__ == '__main__':
    main()
