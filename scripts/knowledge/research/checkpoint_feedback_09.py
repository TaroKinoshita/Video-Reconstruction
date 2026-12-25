"""Publish the reading-room composition and the reviewed Object articles."""
import json
from pathlib import Path

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


def main():
    initial = ROOT/'runs/knowledge_pilot/feedback_09'
    output = initial/'final'
    path = 'evidence/feedback_09_renders_5_2_0.json'
    data = read(output/'observations.json')
    assert data['reopened'] and data['books']==80 and data['book_meshes']==5 and data['leaves']==24
    assert data['rug_packed'] and 'MotifUV' in data['rug_uvs']
    assert all(abs(info['bounds'][0][2])<1e-5 for info in data['groups'].values())
    assert tuple(row['case'] for row in data['records']) == ('base','assembled','alternate')
    for row in data['records']:
        p = Path(row['image'])
        row.update(image=p.relative_to(ROOT).as_posix(),sha256=sha(p))
    data['preliminary_images'] = {p.name:sha(p) for p in initial.glob('*.png') if p.name!='manual_figures.png'}
    assert len(data['preliminary_images'])==3
    data['blend_sha256'] = sha(output/'reading_room.blend')
    data['inputs_sha256'] = {p:sha(ROOT/p) for p in [
        'src/vrecon/scene/manual_reading_room.py','src/vrecon/scene/manual_room_light.py',
        'src/vrecon/scene/manual_window_exterior.py','src/vrecon/scene/manual_feedback_01.py',
        'runs/knowledge_pilot/feedback_08/bookshelf.blend','runs/knowledge_pilot/feedback_02/pattern_study.blend',
        'runs/knowledge_pilot/feedback_01/leaf_plant.blend']}
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {p['page']:p for p in ledger['pages']}
    priority = {p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p['priority'] is not None}
    readings = read(RESEARCH/'feedback_09_readings.json')
    assert len({r['page'] for r in readings})==7
    figures = {}
    for reading in readings:
        page = reading['page']
        assert page in priority and (page not in entries or entries[page]['batch']=='F09')
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        assert sha(SOURCE/page)==source['source_sha256']
        names = sorted({Path(im['src']).name for im in source['images']})
        figures.update({n:sha(SOURCE/'_images'/n) for n in names})
        entries[page] = dict(page=page,sha256=source['source_sha256'],batch='F09',status='documentation_reviewed',
            reviewed_on='2026-12-07',text_read='entire article',figure_count=len(source['images']),unique_figure_count=len(names),
            figures_reviewed=names,figures_pending=[],sections_read=[h['text'] for h in source['headings']],notes='FEEDBACK_09_READING.md',
            documentation_scope='Entire text and supplied figures reviewed.',api_evidence=[],render_validation='Related assembly study.',
            pending=['Independent runtime comparisons of the documented editing operators.'])
    assert len(figures)==4
    data['manual_figure_sha256'] = figures
    data['manual_contact_sheet_sha256'] = sha(initial/'manual_figures.png')
    write(RESEARCH/path,data)
    card = 'cards/assemble_reading_room_props.md'
    sources = ['files/linked_libraries/link_append.html','scene_layout/object/editing/join.html',
               'scene_layout/object/editing/snap.html','scene_layout/collections/collections.html']
    conditions = [
        'Inspect each asset file for unit scale, existing parenting, datablock dependencies and the objects to append.',
        'Keep the camera and lighting fixed for the primary comparison. Inspect framing and spatial relationships in a second view.',
        'Reopen and verify each group, shared and independent mesh counts, and named packed rug texture.',
    ]
    entry = dict(id='assemble_reading_room_props',card=card,card_sha256=sha(RESEARCH/card),
        tags=['reading room','combine props','append assets','furnish room','asset collections','bookcase rug plant'],
        japanese_aliases=['読書コーナー','小物を組み合わせる','部屋に家具を置く'],symptoms=['Props look good alone but crop or overlap in the room'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
        mechanism_probe_engine_scope='One unglazed diagnostic room appending three original asset groups.',
        mandatory_conditions=conditions,application_checks=conditions,source_sha256={p:sha(SOURCE/p) for p in sources},
        detail_notes='FEEDBACK_09_READING.md',pitfalls_and_checks='FEEDBACK_09_READING.md',claims=[
            dict(id='local-append-assembly',statement='Three locally appended assemblies retained their parts, book/leaf data ownership and packed rug image after reopening.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=True,evidence_ref=path+'#/groups',
                supporting_evidence_refs=[path+'#/books',path+'#/leaves',path+'#/rug_uvs',path+'#/records/1',path+'#/records/2']),
        ])
    registry = dict(schema_version='1.0-draft',batch='F09',status='served_by_pilot_0.3',
                    coverage='One three-prop composition card.',alias_status='Project vocabulary.',entries=[entry])
    validation = validate(registry,expected_records=1)
    write(RESEARCH/'feedback_09_recipe_metadata_v1.json',registry)
    write(RESEARCH/'evidence/feedback_09_metadata_validation_v1.json',validation)
    ledger['pages'] = sorted(entries.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in entries.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in entries.values())
    ledger['batches']['F09'] = 'Seven articles and four figures. Local reading-room composition and three final renders.'
    ledger['next_action'] = 'Continue priority reading and check remaining scene composition and retrieval gaps.'
    full = sum(p in priority and r['text_read']=='entire article' for p,r in entries.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in entries.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    counts = progress['original_render_records_by_manifest']
    counts['feedback_09_renders_5_2_0'] = 3
    cards = list((RESEARCH/'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    progress.update(last_batch='F09',full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        cards=len(cards),actual_render_invocations=sum(counts.values()),final_display_png_outputs=223,
        physical_renderer_invocations_this_batch=6,excluded_initial_render_trials_this_batch=3,
        mcp_delivery='Pilot 0.3 serves the reading-room assembly card and seven reading notes.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],cards=len(cards),figures_complete=complete)))


if __name__ == '__main__':
    main()
