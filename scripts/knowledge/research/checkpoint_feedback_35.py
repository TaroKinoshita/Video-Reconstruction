"""Publish the clipped curtain study and verified source reading."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_35'
REPORT = 'FEEDBACK_35_READING.md'
CARD = 'cards/gathered_curtain_header.md'
MANIFEST = 'evidence/feedback_35_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    controls = data['cases']
    flat, gathered = controls['flat_header'], controls['gathered_header']
    assert abs(gathered['pin_span_m'] / flat['pin_span_m'] - 0.65) < 1e-5
    assert gathered['mid_row_depth_range_m'] > 2.5 * flat['mid_row_depth_range_m']
    assert all(c['pin_target_error_m'] < 0.001 and c['frozen_error_m'] < 1e-6 for c in controls.values())
    assert all(c['minimum_wall_clearance_m'] > 0.1 for c in controls.values())
    records = []
    for mode in controls:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'gathered_curtain.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_gathered_curtain.py'),
        visual_reading='The reduced header span creates a visibly narrowed top, irregular folds below the clips, and stronger fold shadows in the same camera.')
    conditions = [
        'Use spaced full-weight header pins and indexed Hooks upstream of Cloth; start from an uncompressed, nonpenetrating grid.',
        'Animate each target gradually, hold the pose and evaluate sequentially. Tune object and self-collision against the intended surfaces and folds.',
        'Compare the target view and clearance, then freeze an editable evaluated mesh before display-only subdivision and thickness.',
    ]
    sources = ['physics/cloth/settings/shape.html', 'physics/cloth/examples.html', 'physics/cloth/settings/collisions.html',
               'modeling/modifiers/deform/hooks.html', 'modeling/modifiers/physics/collision.html']
    recipe = dict(id='gathered_curtain_header', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['curtain header', 'moving cloth pins', 'fabric gathers', 'clip rail', 'hook before cloth'],
        search_phrases=['curtain looks like a flat sheet', 'gather a curtain header', 'curtain folds look too uniform'],
        japanese_aliases=[], symptoms=['Curtain looks like a flat sheet', 'Curtain folds look too uniform below the header'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Pinned straight rail and two held cloth poses in Cycles CPU at 640 by 480.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='moving-header-pins', statement='Compressing the pin span to 65 percent increased the measured mid-row depth span from about 0.071 m to 0.191 m. The resulting mesh reopened with its edited geometry.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/cases',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/visual_reading'])])
    publish(35, data, recipe, reviewed_on='2026-12-08', expected_pages=9, expected_figures=4,
            summary='Nine collision, vertex group and curve pages, four supplied figures, and one gathered-curtain technique.')


if __name__ == '__main__':
    main()
