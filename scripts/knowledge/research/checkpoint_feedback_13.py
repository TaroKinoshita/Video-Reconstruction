"""Publish the room fill comparison and its source reviews."""

import json
from pathlib import Path

import cv2
import numpy as np

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


BATCH = 'F13'
REPORT = 'FEEDBACK_13_READING.md'
MANIFEST = 'evidence/feedback_13_renders_5_2_0.json'
OUTPUT = ROOT/'runs/knowledge_pilot/feedback_13'
REGIONS = dict(facade=[262,207,280,231], chair=[395,241,430,264], bookshelf=[69,200,87,245],
               lamp_wall=[558,253,583,285], far_wall=[353,144,373,164],
               floor_lit=[258,358,274,364], floor_dark=[236,358,246,364])


def build_evidence():
    data = read(OUTPUT/'observations.json')
    assert data['settings']['engine'] == 'CYCLES'
    assert abs(data['reopened']['world_strength'] - .30) < 1e-6 and data['reopened']['area_energy'] == 105
    cases = {}
    for row in data['records']:
        path = Path(row['image'])
        pixels = cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
        assert pixels.shape == (480,640,3)
        row.update(image=path.relative_to(ROOT).as_posix(),sha256=sha(path))
        means = {k:float(pixels[y0:y1,x0:x1].mean()) for k,(x0,y0,x1,y1) in REGIONS.items()}
        means['lamp_wall_contrast'] = means['lamp_wall'] - means['far_wall']
        means['floor_edge_contrast'] = means['floor_lit'] - means['floor_dark']
        cases[row['case']] = means
    baseline, world, area = (cases[k] for k in ('baseline','brighter_world','stronger_room_fill'))
    assert world['facade'] - baseline['facade'] > 50 and abs(world['chair'] - baseline['chair']) < 1
    assert area['chair'] - baseline['chair'] > 20 and baseline['lamp_wall_contrast'] - area['lamp_wall_contrast'] > 25
    data.update(display_rgb_samples=dict(regions_xyxy=REGIONS,cases=cases),
                blend_sha256=sha(OUTPUT/'reading_room_fill_sources.blend'),inputs_sha256={p:sha(ROOT/p) for p in (
                    'src/vrecon/scene/manual_reading_room_fill_sources.py',
                    'runs/knowledge_pilot/feedback_11/reading_room_light_balance.blend')})
    return data


def record_readings(pages, priority):
    figures = {}
    readings = read(RESEARCH/'feedback_13_readings.json')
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
            pending=['Independent runtime comparisons of IES profiles and optimization cases.'] if names or '/nodes.' in page else [])
    assert len(figures) == 3
    return figures


def write_registry():
    card = 'cards/room_world_vs_local_fill.md'
    checks = [
        'Use the actual aperture and exterior. Fix the camera, view transform, Sun, practical and exposure.',
        'Compare the exterior, an underlit interior prop and the wall near the practical against a baseline.',
        'Reset the World before testing Area power and recheck the lamp wall against a distant wall.',
    ]
    entry = dict(id='room_world_vs_local_fill',card=card,card_sha256=sha(RESEARCH/card),
        tags=['world strength versus local fill','interior fill','dark furniture','ambient room light','exterior brightness'],
        japanese_aliases=[],symptoms=['Exterior is dark but room brightness is right','Interior fill washes out the practical lamp pool'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
        mechanism_probe_engine_scope='Fixed enclosed room, unglazed aperture, open curtains and chosen unequal fill levels.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in ('render/lights/world.html','render/lights/light_object.html')},claims=[
            dict(id='exterior-versus-room-fill',statement='Increasing World strength predominantly brightened the visible facade in the fixture. The stronger interior Area lifted the chair and reduced the lamp-wall contrast.',
                 documented=False,api_checked=True,numerically_checked=True,visually_checked=True,
                 evidence_ref=MANIFEST+'#/display_rgb_samples',
                 supporting_evidence_refs=[MANIFEST+f'#/records/{i}' for i in range(3)]+[MANIFEST+'#/reopened'])])
    registry = dict(schema_version='1.0-draft',batch=BATCH,status='served_by_pilot_0.3',
                    coverage='One room fill study.',alias_status='English vocabulary.',entries=[entry])
    verification = validate(registry,expected_records=1)
    write(RESEARCH/'feedback_13_recipe_metadata_v1.json',registry)
    write(RESEARCH/'evidence/feedback_13_metadata_validation_v1.json',verification)


def main():
    data = build_evidence()
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    pages = {row['page']:row for row in ledger['pages']}
    inventory = map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines())
    priority = {row['page'] for row in inventory if row['priority'] is not None}
    data['manual_figure_sha256'] = record_readings(pages,priority)
    data['manual_contact_sheets'] = {'manual_0.png':sha(OUTPUT/'manual_0.png')}
    write(RESEARCH/MANIFEST,data)
    write_registry()
    ledger['pages'] = sorted(pages.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in pages.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in pages.values())
    ledger['batches'][BATCH] = 'Seven lighting and Cycles entries and three figures. One room fill card and three matched renders.'
    full = sum(p in priority and r['text_read']=='entire article' for p,r in pages.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in pages.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    counts = progress['original_render_records_by_manifest']
    previous_total = sum(counts.values())
    batch_renders = sum(row['render_invocations'] for row in data['records'])
    counts[Path(MANIFEST).stem] = batch_renders
    render_total = sum(counts.values())
    cards = list((RESEARCH/'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines()) <= 30 for p in cards)
    progress.update(last_batch=BATCH,full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        cards=len(cards),actual_render_invocations=render_total,
        final_display_png_outputs=progress['final_display_png_outputs']+render_total-previous_total,
        physical_renderer_invocations_this_batch=batch_renders,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Pilot 0.3 serves the new room fill card and seven reading notes.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],cards=len(cards),figures_complete=complete)))


if __name__ == '__main__':
    main()
