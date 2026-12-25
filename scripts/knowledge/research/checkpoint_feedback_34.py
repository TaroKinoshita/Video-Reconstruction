"""Publish the visually inspected painted-metal controls."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_34'
REPORT = 'FEEDBACK_34_READING.md'
CARD = 'cards/painted_metal_edge_chips.md'
MANIFEST = 'evidence/feedback_34_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    controls = data['cases']
    patches = {name: case['center_loaded_png_rgb'] for name, case in controls.items()}
    blown = patches['blown_mask']
    assert max(blown) - min(blown) < 0.002
    paint, chips = patches['intact_paint'], patches['edge_chips']
    assert all(rgb[1] - max(rgb[0], rgb[2]) > 0.17 for rgb in (paint, chips))
    assert max(abs(a - b) for a, b in zip(paint, chips)) < 0.001
    records = []
    for mode in controls:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'painted_metal.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_painted_metal_wear.py'),
        visual_reading='Edge chips are visible as broken neutral highlights over a green housing. The misconfigured mask makes the housing neutral metallic.')
    conditions = [
        'Use dielectric paint at factor zero and exposed metal at factor one. Verify the intended base color with the wear disabled.',
        'Assign the second slot only to bevel faces. Multiply thresholded noise with the eligibility gate before mixing closures.',
        'Judge the same face and edited edges at the target camera. Adapt bevel width and coordinate scale to asset size.',
    ]
    sources = ['modeling/modifiers/generate/bevel.html', 'render/materials/assignment.html',
               'render/shader_nodes/shader/principled.html', 'render/shader_nodes/textures/noise.html']
    recipe = dict(id='painted_metal_edge_chips', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['painted metal', 'wear mask', 'green paint', 'chipped enamel', 'bevel material'],
        search_phrases=['paint looks like bare metal', 'worn green paint looks grey', 'keep the base color'],
        japanese_aliases=[], symptoms=['Worn paint looks like bare metal', 'Painted fan body turns grey'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Fixed Cycles CPU comparison of three masks on one bevelled green motor housing.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='bounded-wear', statement='Restricting chip eligibility to the bevel and fixing the threshold preserved the front-face green patch while revealing intermittent metal at the edge.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/cases',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/visual_reading'])])
    publish(34, data, recipe, reviewed_on='2026-12-08', expected_pages=10, expected_figures=22,
            summary='Ten material and node pages and 22 figures, plus one measured edge-chip masking technique.')


if __name__ == '__main__':
    main()
