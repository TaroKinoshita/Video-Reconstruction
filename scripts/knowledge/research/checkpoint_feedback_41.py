"""Publish the inspected half-drop controls and source notes."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_41'
REPORT = 'FEEDBACK_41_READING.md'
CARD = 'cards/half_drop_floral_repeat.md'
MANIFEST = 'evidence/feedback_41_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    assert data['packed_atlas_max_sample_error'] < 0.006
    controls = data['cases']
    grid, dropped, varied = (controls[name] for name in ('aligned', 'half_drop', 'varied_half_drop'))
    assert grid['odd_column_vertical_shift_m'] == 0
    assert dropped['odd_column_vertical_shift_m'] == varied['odd_column_vertical_shift_m'] == data['repeat_pitch_m']/2
    assert all(c['sampled_cell_edge_ink'] == 0 and 0.105 < c['ink_fraction'] < 0.115 for c in controls.values())
    records = []
    for mode in controls:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'half_drop_chintz.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_half_drop_chintz.py'),
        input_cloth_sha256=sha(OUTPUT.parent / 'feedback_35/gathered_curtain.blend'),
        visual_reading='Half-drop breaks horizontal ranks. Vertical and diagonal repetition remain visible. Seeded variation changes the look of individual sprigs without shifting the staggered centers.')
    conditions = [
        'Use rest-cloth UV with physical pitch and an asymmetric motif with margin inside the local tile.',
        'Assign cells by floor and drop odd columns by half the pitch. Keep any rotation and scale within the tile margin.',
        'Compare in the actual frame, inspect tile boundaries, and verify packed color data after reopening.',
    ]
    sources = ['modeling/geometry_nodes/utilities/math/integer_math.html',
               'modeling/geometry_nodes/utilities/math/float_to_integer.html',
               'render/shader_nodes/input/uv_map.html', 'render/shader_nodes/textures/image.html']
    recipe = dict(id='half_drop_floral_repeat', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['floral chintz', 'half drop repeat', 'staggered fabric motif', 'rest cloth uv', 'packed print'],
        search_phrases=['floral curtain reads as a rigid grid', 'flower pattern looks like a grid', 'half drop floral repeat'],
        japanese_aliases=[], symptoms=['Floral curtain reads as a rigid grid', 'Repeated flower motifs all face the same way'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Fixed Cycles CPU comparison of three generated prints on one draped panel at 640 by 480.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='staggered-cell-layout',
                statement='Half-drop broke the horizontal ranks at fixed pitch. The final variant changed angles and scale, retained cell-edge padding and reopened with matching sampled packed colors.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/cases',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/visual_reading'])])
    publish(41, data, recipe, reviewed_on='2026-12-08', expected_pages=9, expected_figures=10,
            summary='Nine priority grid and math pages, ten figures and one procedural half-drop floral technique.')


if __name__ == '__main__':
    main()
