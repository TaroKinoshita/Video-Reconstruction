"""Publish reviewed wall wear evidence and the seven manual readings."""
import json
from pathlib import Path

import cv2
import numpy as np

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


def main():
    output = ROOT / 'runs/knowledge_pilot/feedback_03'
    evidence_path = 'evidence/feedback_03_renders_5_2_0.json'
    evidence = read(output / 'observations.json')
    parts = evidence['parts']
    assert evidence['saved_file_reopened'] and evidence['reopened_wear_amount'] == .55
    assert (evidence['attribute_type'], evidence['attribute_name']) == ('OBJECT', 'WearAmount')
    assert len(parts) == len({row['mesh'] for row in parts.values()}) == 5
    assert all(row['nonmanifold_edges'] == 0 for row in parts.values())
    images = []
    for row in evidence['records']:
        path = Path(row['image'])
        row.update(image=path.relative_to(ROOT).as_posix(), sha256=sha(path))
        pixels = cv2.imdecode(np.fromfile(path, dtype=np.uint8), 1)
        assert pixels.shape == (600, 800, 3)
        images.append(pixels.astype(np.int16))
    assert [r['wear_amount'] for r in evidence['records']] == [0, .55, 1]
    evidence['mean_absolute_display_rgb_difference'] = {}
    regions = {'lower': [70, 455, 700, 488], 'upper': [70, 115, 700, 215]}
    for label, (x0, y0, x1, y1) in regions.items():
        base = images[0][y0:y1, x0:x1]
        mean = [float(np.abs(a[y0:y1, x0:x1] - base).mean()) for a in images[1:]]
        evidence['mean_absolute_display_rgb_difference'][label] = dict(xyxy=regions[label], local=mean[0], heavy=mean[1])
        assert (mean[0] < mean[1] and mean[0] > 4) if label == 'lower' else max(mean) < .02
    evidence['blend_sha256'] = sha(output / 'wall_wear.blend')
    evidence['source_sha256'] = {name: sha(ROOT / name) for name in [
        'src/vrecon/scene/manual_wall_wear.py', 'src/vrecon/scene/manual_feedback_01.py']}
    ledger_path = RESEARCH / 'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {row['page']: row for row in ledger['pages']}
    source_figures = {}
    source_pages = {}
    readings = read(RESEARCH / 'feedback_03_readings.json')
    assert len({r['page'] for r in readings}) == 7
    for reading in readings:
        page = reading['page']
        extracted = read(GENERATED / 'pages' / Path(page).with_suffix('.json'))
        assert page not in entries or entries[page]['batch'] == 'F03'
        source_pages[page] = sha(SOURCE / page)
        assert source_pages[page] == extracted['source_sha256']
        names = sorted({Path(i['src']).name for i in extracted['images']})
        source_figures.update({name: sha(SOURCE / '_images' / name) for name in names})
        attribute_tested = page.endswith('/attribute.html')
        entries[page] = dict(page=page, sha256=source_pages[page], batch='F03',
            status='documentation_reviewed', text_read='entire article', reviewed_on='2026-12-07',
            figure_count=len(extracted['images']), unique_figure_count=len(names),
            figures_reviewed=names, figures_pending=[],
            sections_read=[h['text'] for h in extracted['headings']], notes='FEEDBACK_03_READING.md',
            documentation_scope='Entire text, captions and supplied figures reviewed.',
            api_evidence=[evidence_path] if attribute_tested else [],
            render_validation='One Object Attribute wall wear control.' if attribute_tested else 'Document review.',
            pending=['Other modes and engine configurations.'])
    assert len(source_figures) == 15
    evidence['manual_figure_sha256'] = source_figures
    evidence['contact_sheet_sha256'] = {p.name: sha(p) for p in sorted(output.glob('figures_*.png'))}
    write(RESEARCH / evidence_path, evidence)
    card = 'cards/local_plaster_wear.md'
    conditions = [
        'Measure the wall base and mesh-local vertical axis before choosing a mask origin and reach.',
        'Verify the scalar WearAmount property and Factor binding. Compare lower and upper wall regions in the same camera.',
        'Check separate skirting and switch meshes and inspect the wear band at the final output size.',
    ]
    entry = dict(id='local_plaster_wear', card=card, card_sha256=sha(RESEARCH / card),
        tags=['plaster', 'wall wear', 'aged wall', 'skirting', 'baseboard', 'switch plate', 'localized stains'],
        japanese_aliases=['壁の汚れ', '古びた壁', '巾木'], symptoms=['Flat uniform plaster wall'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Three matched static renders and Object Attribute persistence on one wall.',
        mandatory_conditions=conditions, application_checks=conditions,
        source_sha256={p: h for p, h in source_pages.items() if p.endswith(('/attribute.html', '/ao.html', '/bevel.html'))},
        detail_notes='FEEDBACK_03_READING.md', pitfalls_and_checks='FEEDBACK_03_READING.md',
        claims=[dict(id='localized-tone-change', statement='Per-object float values 0, 0.55 and 1 produced increasing changes in the lower wall region with the upper region stable.',
            documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
            evidence_ref=evidence_path + '#/mean_absolute_display_rgb_difference',
            supporting_evidence_refs=[evidence_path + '#/parts', evidence_path + '#/reopened_wear_amount'])])
    registry = dict(schema_version='1.0-draft', batch='F03', status='served_by_pilot_0.2',
        coverage='One tested wall-wear recipe.', alias_status='Project vocabulary.', entries=[entry])
    validation = validate(registry, expected_records=1)
    write(RESEARCH / 'feedback_03_recipe_metadata_v1.json', registry)
    write(RESEARCH / 'evidence/feedback_03_metadata_validation_v1.json', validation)
    priority = {row['page'] for row in map(json.loads, (GENERATED / 'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if row['priority'] is not None}
    assert len(priority) == 987 and source_pages.keys() <= priority
    ledger['updated_on'] = '2026-12-07'
    ledger['pages'] = sorted(entries.values(), key=lambda row: row['page'])
    ledger['text_read_pages'] = sum(row['text_read'] == 'entire article' for row in entries.values())
    ledger['completed_close_reviews'] = sum(row['status'] == 'documentation_reviewed' for row in entries.values())
    ledger['batches']['F03'] = 'Seven articles and 15 figures. One wall wear card and three comparison renders.'
    ledger['next_action'] = 'Continue priority reading alongside mood-lighting and exterior-depth controls.'
    full = sum(p in priority and row['text_read'] == 'entire article' for p, row in entries.items())
    complete = sum(p in priority and row['status'] == 'documentation_reviewed' for p, row in entries.items())
    progress = read(RESEARCH / 'evidence/progress_2026_12_06.json')
    progress['original_render_records_by_manifest']['feedback_03_renders_5_2_0'] = 3
    cards = list((RESEARCH / 'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines()) <= 30 for p in cards)
    progress.update(date='2026-12-07', last_batch='F03', full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'], initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete, initial_priority_reading_percent=round(100*full/len(priority), 2),
        cards=len(cards), actual_render_invocations=sum(progress['original_render_records_by_manifest'].values()),
        final_display_png_outputs=204, physical_renderer_invocations_this_batch=3,
        excluded_initial_render_trials_this_batch=0, mcp_delivery='Pilot 0.2 serves the new card and seven reading notes.')
    write(ledger_path, ledger)
    write(RESEARCH / 'evidence/progress_2026_12_07.json', progress)
    print(json.dumps(dict(priority=full, percent=progress['initial_priority_reading_percent'], cards=len(cards), figures_complete=complete)))


if __name__ == '__main__':
    main()
