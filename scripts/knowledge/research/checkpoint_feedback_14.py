"""Publish the exposure exports, reused fill control and shader source reviews."""

import json
from pathlib import Path

import cv2
import numpy as np

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


BATCH = 'F14'
REPORT = 'FEEDBACK_14_READING.md'
MANIFEST = 'evidence/feedback_14_renders_5_2_0.json'
OUTPUT = ROOT/'runs/knowledge_pilot/feedback_14'
PREVIOUS = 'evidence/feedback_13_renders_5_2_0.json'


def load_pixels(path):
    pixels = cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
    assert pixels.shape == (480,640,3)
    return pixels


def build_evidence():
    data = read(OUTPUT/'observations.json')
    previous = read(RESEARCH/PREVIOUS)
    regions = dict(previous['display_rgb_samples']['regions_xyxy'],shade=[505,232,518,246])
    controls = {row['case']: row for row in previous['records']}
    baseline_path = ROOT/controls['baseline']['image']
    fill_path = ROOT/controls['stronger_room_fill']['image']
    assert sha(baseline_path) == controls['baseline']['sha256']
    assert sha(fill_path) == controls['stronger_room_fill']['sha256']
    baseline_delta = np.abs(load_pixels(baseline_path).astype(np.int16)-load_pixels(OUTPUT/'exposure_0.png'))
    assert baseline_delta.max() <= 1
    cases = {}
    for row in data['exports']:
        path = OUTPUT/row['image']
        row.update(image=path.relative_to(ROOT).as_posix(),sha256=sha(path))
        cases[f"exposure_{row['exposure']:g}"] = load_pixels(path)
    cases['stronger_room_fill'] = load_pixels(fill_path)
    means = {case:{k:float(pixels[y0:y1,x0:x1].mean()) for k,(x0,y0,x1,y1) in regions.items()}
             for case,pixels in cases.items()}
    for values in means.values():
        values['lamp_wall_contrast'] = values['lamp_wall'] - values['far_wall']
    target = means['stronger_room_fill']
    closest = min((key for key in means if key.startswith('exposure_')),key=lambda key:abs(means[key]['chair']-target['chair']))
    assert closest == 'exposure_1' and abs(means[closest]['chair']-target['chair']) < 3
    assert means[closest]['shade']-target['shade'] > 15 and means[closest]['lamp_wall_contrast']-target['lamp_wall_contrast'] > 30
    data.update(display_rgb_samples=dict(regions_xyxy=regions,cases=means,closest_export=closest),
                reused_control=controls['stronger_room_fill'],baseline_pixel_check=dict(
                    max_channel_difference=int(baseline_delta.max()),changed_channels=int(np.count_nonzero(baseline_delta))),
                inputs_sha256={p:sha(ROOT/p) for p in ('src/vrecon/scene/manual_reading_room_exposure.py',
                    'runs/knowledge_pilot/feedback_11/reading_room_light_balance.blend')})
    return data


def record_readings(pages, priority):
    figures = {}
    readings = read(RESEARCH/'feedback_14_readings.json')
    assert len({r['page'] for r in readings}) == 7
    for row in readings:
        page = row['page']
        assert page in priority and (page not in pages or pages[page]['batch'] == BATCH)
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        source_hash = sha(SOURCE/page)
        assert source_hash == source['source_sha256']
        names = sorted({Path(im['src']).name for im in source['images']})
        figures.update({n:sha(SOURCE/'_images'/n) for n in names})
        pages[page] = dict(page=page,sha256=source_hash,batch=BATCH,status='documentation_reviewed',
            reviewed_on='2026-12-07',text_read='entire article',figure_count=len(source['images']),unique_figure_count=len(names),
            figures_reviewed=names,figures_pending=[],sections_read=[h['text'] for h in source['headings']],
            notes=REPORT,documentation_scope='Entire text and supplied figures reviewed.',api_evidence=[],render_validation=None,
            pending=['Independent runtime comparisons of the documented shader closures.'] if names else [])
    assert len(figures) == 31
    return figures


def write_registry():
    card = 'cards/room_exposure_vs_fill.md'
    checks = [
        'Use the same render result for the exposure sweep and capture separate renders for changes to light power.',
        'Hold the camera and view transform fixed and match the subject sample approximately before comparing highlights.',
        'Check the exterior and practical shade plus near and far wall samples before applying the setting to the shot.',
    ]
    source = 'render/color_management/displays_views.html'
    entry = dict(id='room_exposure_vs_fill',card=card,card_sha256=sha(RESEARCH/card),
        tags=['view exposure versus local fill','room exposure','match subject brightness','practical shade highlight'],
        japanese_aliases=[],symptoms=['Raising exposure brightens the lamp shade too much','Furniture needs more light without lifting the whole frame'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
        mechanism_probe_engine_scope='Fixed AgX room with open curtains, unglazed aperture and approximate chair match.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={source:sha(SOURCE/source)},claims=[
            dict(id='similar-chair-different-lighting',statement='At comparable chair sample values, the view-exposure case gave a brighter shade and facade and a stronger wall contrast than the local Area fill case.',
                 documented=False,api_checked=True,numerically_checked=True,visually_checked=True,
                 evidence_ref=MANIFEST+'#/display_rgb_samples',
                 supporting_evidence_refs=[MANIFEST+'#/exports/2',MANIFEST+'#/reused_control'])])
    registry = dict(schema_version='1.0-draft',batch=BATCH,status='served_by_pilot_0.3',coverage='One AgX room exposure study.',
                    alias_status='English vocabulary.',entries=[entry])
    verification = validate(registry,expected_records=1)
    write(RESEARCH/'feedback_14_recipe_metadata_v1.json',registry)
    write(RESEARCH/'evidence/feedback_14_metadata_validation_v1.json',verification)


def main():
    data = build_evidence()
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    pages = {row['page']:row for row in ledger['pages']}
    inventory = map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines())
    priority = {row['page'] for row in inventory if row['priority'] is not None}
    data['manual_figure_sha256'] = record_readings(pages,priority)
    data['manual_contact_sheets'] = {p.name:sha(p) for p in sorted(OUTPUT.glob('manual_*.png'))}
    write(RESEARCH/MANIFEST,data)
    write_registry()
    ledger['pages'] = sorted(pages.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in pages.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in pages.values())
    ledger['batches'][BATCH] = 'Seven shader entries and 31 figures. One exposure card, one render and four PNG exports.'
    full = sum(p in priority and r['text_read']=='entire article' for p,r in pages.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in pages.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    counts = progress['original_render_records_by_manifest']
    new_exports = len(data['exports']) if Path(MANIFEST).stem not in counts else 0
    counts[Path(MANIFEST).stem] = data['render_invocations']
    cards = list((RESEARCH/'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines()) <= 30 for p in cards)
    progress.update(last_batch=BATCH,full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        cards=len(cards),actual_render_invocations=sum(counts.values()),
        final_display_png_outputs=progress['final_display_png_outputs']+new_exports,
        physical_renderer_invocations_this_batch=data['render_invocations'],excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Pilot 0.3 serves the new exposure comparison card and seven shader readings.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],cards=len(cards),figures_complete=complete)))


if __name__ == '__main__':
    main()
