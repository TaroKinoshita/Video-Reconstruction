"""Publish the lighting comparison and reviewed shader color sources."""

import json
from pathlib import Path

import cv2
import numpy as np

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


BATCH = 'F11'
REPORT = 'FEEDBACK_11_READING.md'
MANIFEST = 'evidence/feedback_11_renders_5_2_0.json'
OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_11'
REGIONS = dict(edge_inside=[258,358,274,364], edge_outside=[236,358,246,364],
               lamp_wall=[558,253,583,285], shade=[505,232,518,246], far_wall=[353,144,373,164])


def build_evidence():
    data = read(OUTPUT/'observations.json')
    assert data['settings']['engine'] == 'CYCLES'
    assert abs(data['reopened']['sun_angle_degrees'] - 9) < 1e-5
    assert data['reopened']['lamp_energy'] == 32
    samples = {}
    for row in data['records']:
        path = Path(row['image'])
        pixels = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
        assert pixels.shape == (480,640,3)
        row.update(image=path.relative_to(ROOT).as_posix(), sha256=sha(path))
        means = {name:float(pixels[y0:y1,x0:x1].mean()) for name,(x0,y0,x1,y1) in REGIONS.items()}
        means['floor_edge_contrast'] = means['edge_inside'] - means['edge_outside']
        samples[row['case']] = means
    for angle in ('narrow','wide'):
        lit, unlit = samples[angle+'_lamp'], samples[angle+'_no_lamp']
        assert lit['lamp_wall'] - unlit['lamp_wall'] > 85
        assert abs(lit['shade'] - unlit['shade']) < 1
        assert abs(lit['far_wall'] - unlit['far_wall']) < 4
    for state in ('lamp','no_lamp'):
        assert samples['narrow_'+state]['floor_edge_contrast'] - samples['wide_'+state]['floor_edge_contrast'] > 20
    data.update(display_rgb_samples=dict(regions_xyxy=REGIONS,cases=samples),
                blend_sha256=sha(OUTPUT/'reading_room_light_balance.blend'),
                inputs_sha256={p:sha(ROOT/p) for p in (
                    'src/vrecon/scene/manual_reading_room_light_balance.py',
                    'runs/knowledge_pilot/feedback_10/reading_room_curtains.blend')})
    return data


def record_readings(entries, priority):
    figures = {}
    readings = read(RESEARCH/'feedback_11_readings.json')
    assert len({r['page'] for r in readings}) == 7
    for reading in readings:
        page = reading['page']
        assert page in priority and (page not in entries or entries[page]['batch'] == BATCH)
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        assert sha(SOURCE/page) == source['source_sha256']
        names = sorted({Path(im['src']).name for im in source['images']})
        figures.update({n:sha(SOURCE/'_images'/n) for n in names})
        entries[page] = dict(page=page,sha256=source['source_sha256'],batch=BATCH,status='documentation_reviewed',
            reviewed_on='2026-12-07',text_read='entire article',figure_count=len(source['images']),unique_figure_count=len(names),
            figures_reviewed=names,figures_pending=[],sections_read=[h['text'] for h in source['headings']],notes=REPORT,
            documentation_scope='Entire text and supplied figures reviewed.',api_evidence=[],render_validation=None,
            pending=['Independent runtime comparisons of the documented color nodes.'])
    assert len(figures) == 13
    return figures


def write_registry():
    card = 'cards/window_key_practical_balance.md'
    checks = [
        'Confirm a clear window path and lock direction, energy, camera and view transform before comparing angle.',
        'Check floor edge contrast and visible mullion shadows against the reference.',
        'With the shade fixed, compare the nearby and distant wall with the practical enabled and disabled.',
    ]
    entry = dict(id='window_key_practical_balance',card=card,card_sha256=sha(RESEARCH/card),
        tags=['window shadow softness','soft window shadows','sun angular diameter','practical lamp pool','practical lighting'],
        japanese_aliases=['窓影の柔らかさ','窓の影を柔らかくする','ランプの光だまり'],
        symptoms=['Window shadows look too sharp','The lamp shade is bright but the nearby wall is dark'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
        mechanism_probe_engine_scope='Fixed room with open curtains, unglazed aperture and independent practical.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in ['render/lights/light_object.html']},claims=[
            dict(id='angle-and-local-pool',statement='Increasing Sun Angle softened window shadows. Enabling the separate Point raised the local wall sample while the shade remained bright.',
                 documented=False,api_checked=True,numerically_checked=True,visually_checked=True,
                 evidence_ref=MANIFEST+'#/display_rgb_samples',
                 supporting_evidence_refs=[MANIFEST+f'#/records/{i}' for i in range(4)] + [MANIFEST+'#/reopened'])])
    registry = dict(schema_version='1.0-draft',batch=BATCH,status='served_by_pilot_0.3',
                    coverage='One room lighting study.',alias_status='Project vocabulary.',entries=[entry])
    validation = validate(registry,expected_records=1)
    write(RESEARCH/'feedback_11_recipe_metadata_v1.json',registry)
    write(RESEARCH/'evidence/feedback_11_metadata_validation_v1.json',validation)


def main():
    data = build_evidence()
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {row['page']:row for row in ledger['pages']}
    inventory = map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines())
    priority = {row['page'] for row in inventory if row['priority'] is not None}
    data['manual_figure_sha256'] = record_readings(entries,priority)
    data['manual_contact_sheets'] = {p.name:sha(p) for p in sorted(OUTPUT.glob('manual_*.png'))}
    write(RESEARCH/MANIFEST,data)
    write_registry()
    ledger['pages'] = sorted(entries.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in entries.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in entries.values())
    ledger['batches'][BATCH] = 'Seven articles and thirteen figures. One window key and practical lamp card and four matched renders.'
    ledger['next_action'] = 'Continue priority reading and verify recipe application across room variants.'
    full = sum(p in priority and r['text_read']=='entire article' for p,r in entries.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in entries.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    counts = progress['original_render_records_by_manifest']
    new_renders = sum(row['render_invocations'] for row in data['records'])
    existing_render_total = sum(counts.values())
    counts['feedback_11_renders_5_2_0'] = new_renders
    render_total = sum(counts.values())
    cards = list((RESEARCH/'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines()) <= 30 for p in cards)
    progress.update(last_batch=BATCH,full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        cards=len(cards),actual_render_invocations=render_total,
        final_display_png_outputs=progress['final_display_png_outputs'] + render_total - existing_render_total,
        physical_renderer_invocations_this_batch=new_renders,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Pilot 0.3 serves the new lighting card and seven reading notes.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],cards=len(cards),figures_complete=complete)))


if __name__ == '__main__':
    main()
