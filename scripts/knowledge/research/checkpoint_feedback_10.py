"""Publish the curtain comparison and reviewed mesh-editing sources."""
import json
from pathlib import Path

import cv2
import numpy as np

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


def main():
    output = ROOT/'runs/knowledge_pilot/feedback_10'
    path = 'evidence/feedback_10_renders_5_2_0.json'
    data = read(output/'observations.json')
    assert data['reopened'] and len({p['mesh'] for p in data['panels']})==2
    assert all((p['vertices'],p['faces'])==(1533,1440) for p in data['panels'])
    samples = {}
    regions = dict(aperture=[212,166,273,194],floor_patch=[275,358,302,369],lamp_wall=[490,220,506,235])
    for row in data['records']:
        p = Path(row['image'])
        row.update(image=p.relative_to(ROOT).as_posix(),sha256=sha(p))
        pixels = cv2.imdecode(np.fromfile(p,dtype=np.uint8),1)
        assert pixels.shape == (480,640,3)
        samples[row['case']] = {name:float(pixels[y0:y1,x0:x1].mean())
                                for name,(x0,y0,x1,y1) in regions.items()}
    assert len(samples)==4
    assert samples['drawn_diffuse']['aperture']-samples['drawn_opaque']['aperture']>40
    assert min(samples[name]['floor_patch'] for name in ('open_opaque','open_diffuse'))>80
    assert max(samples[name]['floor_patch'] for name in ('drawn_opaque','drawn_diffuse'))<36
    data['display_rgb_samples'] = dict(regions_xyxy=regions,cases=samples)
    data['blend_sha256'] = sha(output/'reading_room_curtains.blend')
    data['inputs_sha256'] = {p:sha(ROOT/p) for p in ('src/vrecon/scene/manual_reading_room_curtains.py',
        'src/vrecon/scene/manual_feedback_01.py','runs/knowledge_pilot/feedback_09/final/reading_room.blend')}
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {p['page']:p for p in ledger['pages']}
    priority = {p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p['priority'] is not None}
    readings = read(RESEARCH/'feedback_10_readings.json')
    assert len({r['page'] for r in readings})==7
    figures = {}
    for reading in readings:
        page = reading['page']
        assert page in priority and (page not in entries or entries[page]['batch']=='F10')
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        assert sha(SOURCE/page)==source['source_sha256']
        names = sorted({Path(im['src']).name for im in source['images']})
        figures.update({n:sha(SOURCE/'_images'/n) for n in names})
        entries[page] = dict(page=page,sha256=source['source_sha256'],batch='F10',status='documentation_reviewed',
            reviewed_on='2026-12-07',text_read='entire article',figure_count=len(source['images']),unique_figure_count=len(names),
            figures_reviewed=names,figures_pending=[],sections_read=[h['text'] for h in source['headings']],notes='FEEDBACK_10_READING.md',
            documentation_scope='Entire text and supplied figures reviewed.',api_evidence=[],render_validation='Related analytic panel study.',
            pending=['Independent runtime comparisons of the documented mesh operators.'])
    assert len(figures)==14
    data['manual_figure_sha256'] = figures
    data['manual_contact_sheets'] = {p.name:sha(p) for p in sorted(output.glob('manual_*.png'))}
    write(RESEARCH/path,data)
    card = 'cards/pleated_window_curtains.md'
    sources = ['render/shader_nodes/shader/translucent.html','render/shader_nodes/shader/mix.html',
               'modeling/meshes/editing/mesh/transform/space_edge_loops_evenly.html']
    checks = [
        'Confirm aperture coverage and an open-window render before choosing the drape shape.',
        'Compare light on the fabric and the floor in matched images, and verify exterior readability separately.',
        'Inspect fold silhouette, floor clearance and separate panel editability on reopen.',
    ]
    entry = dict(id='pleated_window_curtains',card=card,card_sha256=sha(RESEARCH/card),
        tags=['curtain','pleated drape','drawn curtains','window fabric','backlit curtains','floor sun patch'],
        japanese_aliases=['カーテン','カーテンのひだ','カーテン越しの日差し'],
        symptoms=['Curtains block the desired floor light','Window fabric looks stiff or dark'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
        mechanism_probe_engine_scope='Static two-panel single-surface curtain. Four matched conditions in one unglazed room.',
        mandatory_conditions=checks,application_checks=checks,source_sha256={p:sha(SOURCE/p) for p in sources},
        detail_notes='FEEDBACK_10_READING.md',pitfalls_and_checks='FEEDBACK_10_READING.md',claims=[
            dict(id='coverage-and-diffuse-light',statement='Opening the curtain retained the floor patch. Diffuse scatter visibly lit drawn fabric without restoring a sharp floor patch.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=True,evidence_ref=path+'#/display_rgb_samples',
                supporting_evidence_refs=[path+'#/records/0',path+'#/records/1',path+'#/records/2',path+'#/records/3',path+'#/panels']),
        ])
    registry = dict(schema_version='1.0-draft',batch='F10',status='served_by_pilot_0.3',
                    coverage='One curtain room study.',alias_status='Project vocabulary.',entries=[entry])
    validation = validate(registry,expected_records=1)
    write(RESEARCH/'feedback_10_recipe_metadata_v1.json',registry)
    write(RESEARCH/'evidence/feedback_10_metadata_validation_v1.json',validation)
    ledger['pages'] = sorted(entries.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in entries.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in entries.values())
    ledger['batches']['F10'] = 'Seven articles and fourteen figures. One pleated curtain card and four matched renders.'
    ledger['next_action'] = 'Continue priority reading and verify recipe application across room variants.'
    full = sum(p in priority and r['text_read']=='entire article' for p,r in entries.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in entries.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    counts = progress['original_render_records_by_manifest']
    counts['feedback_10_renders_5_2_0'] = 4
    cards = list((RESEARCH/'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    progress.update(last_batch='F10',full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        cards=len(cards),actual_render_invocations=sum(counts.values()),final_display_png_outputs=227,
        physical_renderer_invocations_this_batch=4,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Pilot 0.3 serves the new curtain card and seven reading notes.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],cards=len(cards),figures_complete=complete)))


if __name__ == '__main__':
    main()
