"""Publish the seven explicitly read articles and the inspected pattern controls."""
import json
from pathlib import Path

import cv2
import numpy as np

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


def main():
    output = ROOT / 'runs/knowledge_pilot/feedback_02'
    observations = read(output / 'observations.json')
    assert observations['saved_file_reopened']
    assert set(observations['surfaces']) == {'Rug', 'PrintedPaper'}
    assert all(r['packed'] and r['uv'] == 'MotifUV' for r in observations['surfaces'].values())
    images = []
    for name in ('detail_weave', 'detail_print_only'):
        pixels = cv2.imdecode(np.fromfile(output / (name + '.png'), dtype=np.uint8), 1)
        assert pixels.shape == (600, 800, 3)
        images.append(pixels.astype(np.int16))
    diff = np.abs(images[0] - images[1])
    observations['matched_detail_difference'] = {
        'mean_absolute_rgb_8bit': float(diff.mean()),
        'p95_absolute_channel_8bit': float(np.quantile(diff, .95)),
        'max_absolute_channel_8bit': int(diff.max()),
        'fraction_pixels_max_channel_gt_3': float((diff.max(axis=2) > 3).mean()),
    }
    script = ROOT / 'src/vrecon/scene/manual_pattern_feedback.py'
    observations['source_sha256'] = {
        p.relative_to(ROOT).as_posix(): sha(p)
        for p in (script, script.with_name('manual_feedback_01.py'))
    }
    observations['blend_sha256'] = sha(output / 'pattern_study.blend')
    for row in observations['records']:
        path = Path(row['image'])
        row.update(image=path.relative_to(ROOT).as_posix(), sha256=sha(path))
    evidence_path = 'evidence/feedback_02_renders_5_2_0.json'
    write(RESEARCH / evidence_path, observations)
    ledger_path = RESEARCH / 'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {p['page']: p for p in ledger['pages']}
    readings = read(RESEARCH / 'feedback_02_readings.json')
    assert len({r['page'] for r in readings}) == 7
    for reading in readings:
        page = reading['page']
        assert page not in entries or entries[page]['batch'] == 'F02'
        extracted = read(GENERATED / 'pages' / Path(page).with_suffix('.json'))
        assert sha(SOURCE / page) == extracted['source_sha256']
        figures = sorted({Path(i['src']).name for i in extracted['images']})
        entries[page] = dict(page=page, sha256=extracted['source_sha256'], batch='F02',
            status='text_reviewed_figures_pending' if figures else 'documentation_reviewed',
            text_read='entire article', reviewed_on='2026-12-06', figure_count=len(extracted['images']),
            unique_figure_count=len(figures), figures_reviewed=[], figures_pending=figures,
            sections_read=[h['text'] for h in extracted['headings']], notes='FEEDBACK_02_READING.md',
            documentation_scope='Entire text and captions read. Figures pending.',
            api_evidence=[], render_validation='Independent pattern study uses other nodes.',
            pending=['Figure inspection and execution of these specific functions.'])
    specs = [
        ('ornamental_rug', 'Rug', ['rug', 'carpet', 'woven cloth', 'ornamental rosette', 'border', 'weave bump'],
         ['ラグの柄', '絨毯', '織り目'],
         ['Rug looks like dots or a blank medallion.'],
         ['Match the motif pitch to measured rug dimensions and inspect border cropping in the final camera.',
          'Use named UV binding and pack the original color atlas. Check fine bump with a matched view.']),
        ('printed_wallpaper', 'PrintedPaper', ['wallpaper', 'printed repeat', 'floral motif', 'wall pattern', 'physical pitch'],
         ['壁紙', '壁の柄'],
         ['Wall pattern stretches or dominates the room.'],
         ['Match horizontal and vertical physical scale. Set motif phase for the intended visible corners.',
          'Inspect actual wall dimensions, UV binding and joins. The fixture covers a single panel.']),
    ]
    source_pages = ['render/shader_nodes/textures/image.html', 'render/shader_nodes/input/uv_map.html']
    source_hashes = {p: sha(SOURCE / p) for p in source_pages}
    metadata = []
    for key, surface, tags, aliases, symptoms, conditions in specs:
        card = f'cards/{key}.md'
        metadata.append(dict(id=key, card=card, card_sha256=sha(RESEARCH / card), tags=tags,
            japanese_aliases=aliases, symptoms=symptoms, target_manual_version='5.2',
            tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
            mechanism_probe_engine_scope='One original procedural atlas study at 800 × 600.',
            mandatory_conditions=conditions, application_checks=conditions,
            source_sha256=source_hashes, detail_notes='FEEDBACK_02_READING.md',
            pitfalls_and_checks='FEEDBACK_02_READING.md',
            claims=[dict(id='packed-physical-pitch-fixture',
                statement='The motif repeated visibly in the scene and the packed atlas and named UV map survived reopening.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=f'{evidence_path}#/surfaces/{surface}',
                supporting_evidence_refs=[f'{evidence_path}#/records/0'] +
                    ([f'{evidence_path}#/matched_detail_difference'] if surface == 'Rug' else []))]))
    registry = dict(schema_version='1.0-draft', batch='F02', status='served_by_pilot_0.2',
        coverage='Two cards from one controlled pattern study.', alias_status='Project vocabulary.', entries=metadata)
    validation = validate(registry, expected_records=2)
    write(RESEARCH / 'feedback_02_recipe_metadata_v1.json', registry)
    write(RESEARCH / 'evidence/feedback_02_metadata_validation_v1.json', validation)
    ledger['pages'] = sorted(entries.values(), key=lambda p: p['page'])
    ledger['text_read_pages'] = sum(p['text_read'] == 'entire article' for p in entries.values())
    ledger['completed_close_reviews'] = sum(p['status'] == 'documentation_reviewed' for p in entries.values())
    ledger['batches']['F02'] = 'Seven priority articles read, figures pending. Two cards and three pattern renders.'
    ledger['next_action'] = 'Continue priority reading and develop aged-surface, mood-lighting and exterior-depth cards.'
    priority = {p['page'] for p in map(json.loads, (GENERATED / 'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p['priority'] is not None}
    assert all(r['page'] in priority for r in readings)
    full = sum(p in priority and row['text_read'] == 'entire article' for p, row in entries.items())
    complete = sum(p in priority and row['status'] == 'documentation_reviewed' for p, row in entries.items())
    progress_path = RESEARCH / 'evidence/progress_2026_12_06.json'
    progress = read(progress_path)
    progress['original_render_records_by_manifest']['feedback_02_renders_5_2_0'] = 3
    cards = list((RESEARCH / 'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines()) <= 30 for p in cards)
    progress.update(last_batch='F02', full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'], initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete, initial_priority_reading_percent=round(100*full/len(priority), 2),
        cards=len(cards), actual_render_invocations=sum(progress['original_render_records_by_manifest'].values()),
        final_display_png_outputs=201, physical_renderer_invocations_this_batch=3,
        excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Pilot 0.2 serves the two new cards and seven source notes. No model evaluation in F02.')
    write(ledger_path, ledger)
    write(progress_path, progress)
    print(json.dumps(dict(priority=full, percent=progress['initial_priority_reading_percent'], cards=len(cards), figures_complete=complete)))


if __name__ == '__main__':
    main()
