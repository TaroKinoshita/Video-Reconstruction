"""Publish the inspected spine-lettering controls and source review."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_45'
REPORT = 'FEEDBACK_45_READING.md'
CARD = 'cards/book_spine_lettering_fit.md'
MANIFEST = 'evidence/feedback_45_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    controls = data['cases']
    summaries = {}
    for mode, labels in controls.items():
        assert len(labels) == 6 and all(item['closest_ink_offset_m'] > 0.0003 for item in labels)
        heights = [item['projected_height_per_line_proxy_px'] for item in labels]
        margins = [item['spine_lateral_margin_m'] for item in labels]
        summaries[mode] = dict(titles_outside=sum(m<0 for m in margins),
            projected_px_per_line_range=[min(heights),max(heights)], min_side_margin_m=min(margins))
    assert summaries['oversize']['titles_outside'] == 6
    assert summaries['fitted']['titles_outside'] == summaries['undersized']['titles_outside'] == 0
    assert summaries['fitted']['min_side_margin_m'] > 0.005
    assert summaries['fitted']['projected_px_per_line_range'][0] > 2*summaries['undersized']['projected_px_per_line_range'][0]
    records = []
    for mode in controls:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'book_spine_typography.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_book_spine_typography.py'),
        comparison=summaries, visual_reading='Fitted editable titles stay inside the spines and are easier to distinguish at the fixed camera than the undersized control.')
    conditions = [
        'Use separate parented Text objects on a flat spine with intentional line breaks.',
        'Set the size from the actual evaluated text bounds and preserve font proportions and a small face offset.',
        'Judge rendered type at the intended pixels with fixed scene settings. Recompute bounds and fit after editing copy.',
    ]
    sources = ['modeling/texts/properties.html', 'modeling/geometry_nodes/utilities/text/string_length.html',
               'modeling/geometry_nodes/utilities/text/string_to_curves.html']
    recipe = dict(id='book_spine_lettering_fit', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['book spine text', 'editable lettering', 'title sizing', 'measured glyph bounds', 'type legibility'],
        search_phrases=['book spine lettering is unreadable', 'titles spill across neighboring books', 'fit book spine lettering'],
        japanese_aliases=[], symptoms=['Book spine lettering is unreadable', 'Book titles spill over the spine'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Fixed Cycles CPU comparison of six flat-spine titles at 640 by 480.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='fit-evaluated-font-bounds',
                statement='Fitting the evaluated glyph bounds kept all six titles inside the spines and raised the minimum projected height per line compared with the small control.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/comparison',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/cases'])])
    publish(45, data, recipe, reviewed_on='2026-12-08', expected_pages=23, expected_figures=18,
            summary='Twenty-three priority text, scene and geometry entries, eighteen figures and one editable title-fitting technique.')


if __name__ == '__main__':
    main()
