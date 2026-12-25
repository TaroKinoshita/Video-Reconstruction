"""Publish the exterior study, observed pixels and reviewed source pages."""
import json
from pathlib import Path

import cv2
import numpy as np

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


def main():
    initial = ROOT/'runs/knowledge_pilot/feedback_05'
    output = initial/'final'
    path = 'evidence/feedback_05_renders_5_2_0.json'
    data = read(output/'observations.json')
    assert data['reopened'] and len(data['records']) == 3
    assert min(data['facade_children'].values()) > 0
    assert len(data['aperture_ray_samples']) == 16 and all(not row['blocker'] for row in data['aperture_ray_samples'])
    near, middle, far = map(abs, data['horizontal_pixel_shifts'])
    assert near > middle > far > 10
    images = {}
    for row in data['records']:
        image = Path(row['image'])
        row.update(image=image.relative_to(ROOT).as_posix(),sha256=sha(image))
        pixels = cv2.imdecode(np.fromfile(image,dtype=np.uint8),1)
        assert pixels.shape == (480,640,3)
        images[row['case']] = pixels.astype(np.float64)
    regions = dict(lit_floor=[300,423,325,439], dark_floor=[110,408,145,425])
    means = {case:{name:float(images[case][y0:y1,x0:x1].mean())
                   for name,(x0,y0,x1,y1) in regions.items()}
             for case in ('empty_exterior','layered_exterior')}
    assert abs(means['empty_exterior']['lit_floor']-means['layered_exterior']['lit_floor']) < 2
    assert means['layered_exterior']['lit_floor']-means['layered_exterior']['dark_floor'] > 40
    data['fixed_camera_comparison'] = dict(regions_xyxy=regions,display_rgb_means=means)
    data['preliminary_images'] = {p.name:sha(p) for p in initial.glob('*.png') if p.name!='manual_figures.png'}
    assert len(data['preliminary_images']) == 3
    data['source_sha256'] = {p:sha(ROOT/p) for p in ('src/vrecon/scene/manual_window_exterior.py',
        'src/vrecon/scene/manual_room_light.py','src/vrecon/scene/manual_feedback_01.py')}
    data['blend_sha256'] = sha(output/'window_exterior.blend')
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {p['page']:p for p in ledger['pages']}
    priority = {p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p['priority'] is not None}
    readings = read(RESEARCH/'feedback_05_readings.json')
    assert len({r['page'] for r in readings}) == 7
    figures = {}
    for r in readings:
        page = r['page']
        assert page in priority and (page not in entries or entries[page]['batch']=='F05')
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        assert sha(SOURCE/page)==source['source_sha256']
        names = sorted({Path(im['src']).name for im in source['images']})
        figures.update({n:sha(SOURCE/'_images'/n) for n in names})
        entries[page] = dict(page=page,sha256=source['source_sha256'],batch='F05',status='documentation_reviewed',
            text_read='entire article',reviewed_on='2026-12-07',figure_count=len(source['images']),unique_figure_count=len(names),
            figures_reviewed=names,figures_pending=[],sections_read=[h['text'] for h in source['headings']],notes='FEEDBACK_05_READING.md',
            documentation_scope='Entire text and supplied figures reviewed.',api_evidence=[],
            render_validation='Independent exterior Object assembly and camera study.',
            pending=['Geometry Nodes implementation and nested instance behavior.'])
    assert len(figures) == 5
    data['manual_figure_sha256'] = figures
    data['manual_contact_sheet_sha256'] = sha(initial/'manual_figures.png')
    write(RESEARCH/path,data)
    card = 'cards/layered_window_exterior.md'
    sources = ['scene_layout/object/properties/visibility.html','scene_layout/object/properties/relations.html','render/cameras.html']
    checks = [
        'Set world-space aperture and facade depths. Inspect two camera positions for overlap and independent editability.',
        'Trace the incoming Sun direction from the aperture and compare lit and dark floor samples in the fixed camera.',
        'Inspect coplanar trim joints, window panel treatment and apparent detail at final resolution.',
    ]
    entry = dict(id='layered_window_exterior',card=card,card_sha256=sha(RESEARCH/card),
        tags=['window exterior','facade','outdoor windows','parallax','background depth','sun clearance'],
        japanese_aliases=['窓の外','窓外の奥行き','向かいの建物'],symptoms=['Blank block outside window','Exterior facade blocks sunlight'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
        mechanism_probe_engine_scope='Static two-facade aperture with one camera shift and one Sun setting.',
        mandatory_conditions=checks,application_checks=checks,source_sha256={p:sha(SOURCE/p) for p in sources},
        detail_notes='FEEDBACK_05_READING.md',pitfalls_and_checks='FEEDBACK_05_READING.md',claims=[
            dict(id='depth-parallax',statement='Projected points at increasing depths moved approximately 38, 24 and 17 pixels with a 0.38 m lateral camera shift.',
                 documented=False,api_checked=True,numerically_checked=True,visually_checked=True,evidence_ref=path+'#/horizontal_pixel_shifts',
                 supporting_evidence_refs=[path+'#/facade_children',path+'#/records/2']),
            dict(id='daylight-clearance',statement='Sixteen sampled center-direction aperture rays were clear and the fixed-camera floor contrast stayed visible.',
                 documented=False,api_checked=True,numerically_checked=True,visually_checked=True,evidence_ref=path+'#/aperture_ray_samples',
                 supporting_evidence_refs=[path+'#/fixed_camera_comparison']),
        ])
    registry = dict(schema_version='1.0-draft',batch='F05',status='served_by_pilot_0.2',coverage='One exterior study card.',
                    alias_status='Project vocabulary.',entries=[entry])
    checks = validate(registry,expected_records=1)
    write(RESEARCH/'feedback_05_recipe_metadata_v1.json',registry)
    write(RESEARCH/'evidence/feedback_05_metadata_validation_v1.json',checks)
    ledger['pages'] = sorted(entries.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in entries.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in entries.values())
    ledger['batches']['F05'] = 'Seven articles and five figures reviewed. Two facade depths, one card and three final comparisons.'
    ledger['next_action'] = 'Continue priority reading and work through figure gaps and cross-card application checks.'
    full = sum(p in priority and r['text_read']=='entire article' for p,r in entries.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in entries.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    counts = progress['original_render_records_by_manifest']
    counts['feedback_05_renders_5_2_0'] = 3
    cards = list((RESEARCH/'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    progress.update(last_batch='F05',full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        cards=len(cards),actual_render_invocations=sum(counts.values()),final_display_png_outputs=211,
        physical_renderer_invocations_this_batch=6,excluded_initial_render_trials_this_batch=3,
        mcp_delivery='Pilot 0.2 serves the exterior card and seven new readings.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],cards=len(cards),figures_complete=complete)))


if __name__ == '__main__':
    main()
