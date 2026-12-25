"""Publish the glazing evidence and seven reviewed manual articles."""
import json
from pathlib import Path

import cv2
import numpy as np

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


def main():
    output = ROOT/'runs/knowledge_pilot/feedback_06'
    path = 'evidence/feedback_06_renders_5_2_0.json'
    data = read(output/'observations.json')
    assert data['reopened'] and data['saved_visible_shadow'] and len(set(data['pane_meshes'])) == 4
    pair = read(output/'caustic_observations.json')
    data['records'].extend(pair['records'])
    data['reopened_shadow_caustic_roles'] = pair['reopened_roles_before']
    # The initial direct Light probe did not access the Cycles property group.
    assert data.pop('sun_shadow_caustics') is None
    assert pair['reopened_roles_before'] == dict(sun=False,floor=False,panes=[False]*4)
    samples = {}
    for row in data['records']:
        p = Path(row['image'])
        row.update(image=p.relative_to(ROOT).as_posix(),sha256=sha(p))
        pixels = cv2.imdecode(np.fromfile(p,dtype=np.uint8),1)
        assert pixels.shape == (480,640,3)
        samples[row['case']] = dict(lit_floor=float(pixels[423:439,300:325].mean()),
                                   dark_floor=float(pixels[408:425,110:145].mean()))
    assert len(samples)==6 and samples['open']['lit_floor']-samples['clear']['lit_floor']>25
    assert samples['clear_shadow_override']['lit_floor']>samples['open']['lit_floor']
    assert samples['flat_slab_roles_off']['lit_floor']-samples['flat_slab_roles_on']['lit_floor']>10
    data['display_rgb_samples'] = dict(regions_xyxy=dict(lit_floor=[300,423,325,439],dark_floor=[110,408,145,425]),cases=samples)
    data['blend_sha256'] = sha(output/'clear_glazing.blend')
    data['source_sha256'] = {p:sha(ROOT/p) for p in [
        'src/vrecon/scene/manual_window_glazing.py','src/vrecon/scene/manual_glazing_caustic.py',
        'src/vrecon/scene/manual_window_exterior.py','src/vrecon/scene/manual_room_light.py',
        'src/vrecon/scene/manual_feedback_01.py']}
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {p['page']:p for p in ledger['pages']}
    priority = {p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p['priority'] is not None}
    readings = read(RESEARCH/'feedback_06_readings.json')
    assert len({r['page'] for r in readings})==7
    figures = {}
    for r in readings:
        page = r['page']
        assert page in priority and (page not in entries or entries[page]['batch']=='F06')
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        assert sha(SOURCE/page)==source['source_sha256']
        names = sorted({Path(im['src']).name for im in source['images']})
        figures.update({n:sha(SOURCE/'_images'/n) for n in names})
        entries[page] = dict(page=page,sha256=source['source_sha256'],batch='F06',status='documentation_reviewed',
            reviewed_on='2026-12-07',text_read='entire article',figure_count=len(source['images']),unique_figure_count=len(names),
            figures_reviewed=names,figures_pending=[],sections_read=[h['text'] for h in source['headings']],notes='FEEDBACK_06_READING.md',
            documentation_scope='Entire text and supplied figures reviewed.',api_evidence=[],render_validation='Related Glass BSDF study.',
            pending=['Independent runtime comparisons of the documented nodes.'])
    assert len(figures)==12
    data['manual_figure_sha256'] = figures
    data['contact_sheet_sha256'] = {p.name:sha(p) for p in sorted(output.glob('manual_*.png'))}
    write(RESEARCH/path,data)
    card = 'cards/window_glazing_daylight.md'
    sources = ['render/shader_nodes/shader/glass.html','render/shader_nodes/input/fresnel.html',
               'render/cycles/light_settings.html','render/cycles/object_settings/object_data.html']
    conditions = [
        'Confirm a floor sun patch before adding measured pane thickness, normal orientation and glass IOR.',
        'Inspect facade detail, reflections and the two floor regions in a fixed-camera render comparison.',
        'Check the Cycles light/caster/receiver roles for physical goals. Evaluate any shadow override as an artistic choice.',
    ]
    entry = dict(id='window_glazing_daylight',card=card,card_sha256=sha(RESEARCH/card),
        tags=['window glass','glazing','daylight disappears','sun patch','shadow caustics','window reflection'],
        japanese_aliases=['窓ガラス','ガラスを入れると日差しが消える','床の日差し'],
        symptoms=['Window glass removes the floor sun patch','Glazing reflection obscures facade detail'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
        mechanism_probe_engine_scope='One static four-pane window at 16 samples with a Sun and fixed interior fill.',
        mandatory_conditions=conditions,application_checks=conditions,source_sha256={p:sha(SOURCE/p) for p in sources},
        detail_notes='FEEDBACK_06_READING.md',pitfalls_and_checks='FEEDBACK_06_READING.md',claims=[
            dict(id='clear-rough-shadow',statement='Clear and rough slabs suppressed the test floor patch. Pane shadow-ray override restored a brighter patch.',
                 documented=False,api_checked=True,numerically_checked=True,visually_checked=True,evidence_ref=path+'#/display_rgb_samples',
                 supporting_evidence_refs=[path+'#/records/1',path+'#/records/2',path+'#/records/3']),
            dict(id='shadow-caustic-roles',statement='The matched flat-slab caustic-role pair did not recover the sharp Sun patch and the floor sample darkened.',
                 documented=False,api_checked=True,numerically_checked=True,visually_checked=True,evidence_ref=path+'#/records/5',
                 supporting_evidence_refs=[path+'#/records/4',path+'#/reopened_shadow_caustic_roles']),
        ])
    registry = dict(schema_version='1.0-draft',batch='F06',status='served_by_pilot_0.2',
                    coverage='One glazing and daylight card.',alias_status='Project vocabulary.',entries=[entry])
    validation = validate(registry,expected_records=1)
    write(RESEARCH/'feedback_06_recipe_metadata_v1.json',registry)
    write(RESEARCH/'evidence/feedback_06_metadata_validation_v1.json',validation)
    ledger['pages'] = sorted(entries.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in entries.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in entries.values())
    ledger['batches']['F06'] = 'Seven articles and twelve figures. One glazing card with six final renders.'
    ledger['next_action'] = 'Continue priority reading and verify how related cards are found and combined for scene construction.'
    full = sum(p in priority and r['text_read']=='entire article' for p,r in entries.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in entries.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    counts = progress['original_render_records_by_manifest']
    counts['feedback_06_renders_5_2_0'] = 6
    cards = list((RESEARCH/'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    progress.update(last_batch='F06',full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        cards=len(cards),actual_render_invocations=sum(counts.values()),final_display_png_outputs=217,
        physical_renderer_invocations_this_batch=6,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Pilot 0.2 serves the new glazing card and seven reading notes.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],cards=len(cards),figures_complete=complete)))


if __name__ == '__main__':
    main()
