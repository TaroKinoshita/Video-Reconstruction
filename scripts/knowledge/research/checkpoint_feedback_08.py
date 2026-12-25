"""Publish the bookshelf comparison, reading ledger and searchable card."""
import json
from pathlib import Path

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


def main():
    output = ROOT/'runs/knowledge_pilot/feedback_08'
    path = 'evidence/feedback_08_renders_5_2_0.json'
    evidence = read(output/'observations.json')
    assert evidence['reopened_counts'] == dict(books=80,mesh_datablocks=5,object_colors=6)
    assert evidence['isolated_edit']['copy_preserved_sibling']
    assert len(evidence['records']) == 3
    bounds = evidence['placement']
    assert len({row['name'] for row in bounds}) == 80
    for level in range(4):
        shelf = sorted((r for r in bounds if r['row']==level),key=lambda r:r['interval'][0])
        assert all(-.75 <= r['interval'][0] < r['interval'][1] <= .75 and r['height'] < .365 for r in shelf)
        assert all(a['interval'][1] < b['interval'][0] for a,b in zip(shelf,shelf[1:]))
    for row in evidence['records']:
        artifact = Path(row['image'])
        row.update(image=artifact.relative_to(ROOT).as_posix(),sha256=sha(artifact))
    evidence['blend_sha256'] = sha(output/'bookshelf.blend')
    evidence['source_sha256'] = {name:sha(ROOT/name) for name in [
        'src/vrecon/scene/manual_bookshelf.py','src/vrecon/scene/manual_feedback_01.py']}
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {p['page']:p for p in ledger['pages']}
    priority = {p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p['priority'] is not None}
    readings = read(RESEARCH/'feedback_08_readings.json')
    assert len({r['page'] for r in readings})==7
    figures = {}
    for reading in readings:
        page = reading['page']
        assert page in priority and (page not in entries or entries[page]['batch']=='F08')
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        assert sha(SOURCE/page)==source['source_sha256']
        names = sorted({Path(im['src']).name for im in source['images']})
        figures.update({n:sha(SOURCE/'_images'/n) for n in names})
        entries[page] = dict(page=page,sha256=source['source_sha256'],batch='F08',status='documentation_reviewed',
            reviewed_on='2026-12-07',text_read='entire article',figure_count=len(source['images']),unique_figure_count=len(names),
            figures_reviewed=names,figures_pending=[],sections_read=[h['text'] for h in source['headings']],notes='FEEDBACK_08_READING.md',
            documentation_scope='Entire text and supplied figures reviewed.',api_evidence=[],render_validation='Independent linked-mesh bookshelf test.',
            pending=['Independent runtime comparisons of the documented instancing and transform tools.'])
    assert len(figures)==17
    evidence['manual_figure_sha256'] = figures
    evidence['contact_sheet_sha256'] = {p.name:sha(p) for p in sorted(output.glob('manual_*.png'))}
    write(RESEARCH/path,evidence)
    card = 'cards/editable_bookshelf_arrangement.md'
    sources = ['scene_layout/object/editing/duplicate_linked.html','render/shader_nodes/input/object_info.html',
               'scene_layout/object/editing/transform/randomize.html']
    conditions = [
        'Use measured shelf bounds and each prototype bottom plane. Check spacing, support and clearance at selected rotation.',
        'Verify the Object Info Color connection and count separate Objects versus shared meshes after reopening.',
        'Copy the mesh before a selective geometry edit and verify that the other book stays unchanged.',
    ]
    entry = dict(id='editable_bookshelf_arrangement',card=card,card_sha256=sha(RESEARCH/card),
        tags=['bookshelf','bookcase','books','shelf clutter','grouped books','separate props','linked mesh'],
        japanese_aliases=['本棚','本の並べ方','本棚が単調'],symptoms=['Books look like an identical row','Books need editable shapes'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
        mechanism_probe_engine_scope='One static four-row shelf with upright books, compared in three images.',
        mandatory_conditions=conditions,application_checks=conditions,source_sha256={p:sha(SOURCE/p) for p in sources},
        detail_notes='FEEDBACK_08_READING.md',pitfalls_and_checks='FEEDBACK_08_READING.md',claims=[
            dict(id='editable-shared-books',statement='80 Objects and five source meshes reopened. Copying one mesh isolated the subsequent vertex edit.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=False,evidence_ref=path+'#/reopened_counts',
                supporting_evidence_refs=[path+'#/isolated_edit']),
            dict(id='grouping-appearance',statement='Grouped sizes, palette, count and accents changed together, producing visibly varied groups and gaps.',
                documented=False,api_checked=True,numerically_checked=False,visually_checked=True,evidence_ref=path+'#/records/1',
                supporting_evidence_refs=[path+'#/records/0',path+'#/records/2']),
        ])
    registry = dict(schema_version='1.0-draft',batch='F08',status='served_by_pilot_0.3',
                    coverage='One editable bookshelf card.',alias_status='Project vocabulary.',entries=[entry])
    validation = validate(registry,expected_records=1)
    write(RESEARCH/'feedback_08_recipe_metadata_v1.json',registry)
    write(RESEARCH/'evidence/feedback_08_metadata_validation_v1.json',validation)
    ledger['pages'] = sorted(entries.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in entries.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in entries.values())
    ledger['batches']['F08'] = 'Seven articles and seventeen figures. One linked-mesh bookshelf card and three comparison renders.'
    ledger['next_action'] = 'Continue priority reading and develop measured prop placement and cross-card application checks.'
    full = sum(p in priority and r['text_read']=='entire article' for p,r in entries.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in entries.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    counts = progress['original_render_records_by_manifest']
    counts['feedback_08_renders_5_2_0'] = 3
    cards = list((RESEARCH/'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    progress.update(last_batch='F08',full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        cards=len(cards),actual_render_invocations=sum(counts.values()),final_display_png_outputs=220,
        physical_renderer_invocations_this_batch=3,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Pilot 0.3 serves the bookshelf card and seven reading notes.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],cards=len(cards),figures_complete=complete)))


if __name__ == '__main__':
    main()
