"""Publish the shelf placement comparison and scene layout reading."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_44'
REPORT = 'FEEDBACK_44_READING.md'
CARD = 'cards/book_stack_supported_clearance.md'
MANIFEST = 'evidence/feedback_44_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    controls = data['cases']
    overlap, lifted, supported = (controls[name] for name in ('overlap', 'lifted', 'supported'))
    assert overlap['upright_stack_overlap_pairs'] == 4
    assert supported['upright_stack_overlap_pairs'] == lifted['upright_stack_overlap_pairs'] == 0
    assert lifted['vertical_support_gaps_m'][0] > 0.29
    assert supported['min_upright_stack_axis_margin_m'] >= data['target_axis_margin_m']
    assert max(map(abs,supported['vertical_support_gaps_m'])) < 1e-6
    assert min(supported['upper_center_support_margins_m']) > 0
    records = []
    for mode in controls:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'book_stack_clearance.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_book_stack_clearance.py'),
        visual_reading='The left side of the bad stack intersects the upright row. Lifting leaves a clear air gap. Lateral translation preserves the stack and gives a visible narrow gap beside the upright book.')
    conditions = [
        'Use the actual transformed rectangular bounds in a common frame and preserve independent editable objects.',
        'Keep the stack at its support height and translate laterally with a verified clearance between upright and stacked boxes.',
        'Check the base footprint, contact heights and upper center projection. Inspect the shot for visually floating books.',
    ]
    sources = ['scene_layout/object/introduction.html', 'scene_layout/object/tools/tool_settings.html',
               'modeling/geometry_nodes/geometry/operations/bounding_box.html',
               'modeling/geometry_nodes/geometry/read/position.html']
    recipe = dict(id='book_stack_supported_clearance', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['book stack', 'upright books', 'shelf placement', 'oriented bounds', 'support clearance'],
        search_phrases=['stacked books intersect the upright row', 'horizontal stack intersects upright books', 'books float above the shelf'],
        japanese_aliases=[], symptoms=['Stacked books intersect the upright row', 'Stack floats above the shelf'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Fixed Cycles CPU renders of a shelf with rotated rectangular volumes at 640 by 480.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='support-and-separation',
                statement='Lateral translation removed four overlapping bound pairs and kept all three intended support heights. The lifted control cleared the books but lost shelf support.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/cases',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/visual_reading'])])
    publish(44, data, recipe, reviewed_on='2026-12-08', expected_pages=12, expected_figures=7,
            summary='Twelve scene layout and geometry entries, seven figures and one supported shelf placement technique.')


if __name__ == '__main__':
    main()
