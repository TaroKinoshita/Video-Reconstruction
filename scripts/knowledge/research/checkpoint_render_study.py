"""Publish a reviewed batch and its available recipe and evidence."""

import json
from pathlib import Path

from build_layout_metadata import validate
from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


def publish(batch_number, data, recipe, *, reviewed_on, expected_pages, expected_figures, summary, rendered=True,
            registry_number=None):
    batch = f'F{batch_number:02d}'
    stem = f'feedback_{batch_number:02d}'
    report = f'{stem.upper()}_READING.md'
    output = ROOT/'runs/knowledge_pilot'/stem
    kind = 'renders' if rendered else 'geometry' if recipe is not None else 'figures'
    manifest = f'evidence/{stem}_{kind}_5_2_0.json'
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    pages = {row['page']: row for row in ledger['pages']}
    inventory = {row['page']: row for row in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines())}
    priority = {page for page, row in inventory.items() if row['priority'] is not None}
    readings = read(RESEARCH/f'{stem}_readings.json')
    assert len({r['page'] for r in readings}) == len(readings) == expected_pages
    figures = {}
    for row in readings:
        page = row['page']
        assert page in inventory and (page not in pages or pages[page]['batch'] == batch)
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        source_hash = sha(SOURCE/page)
        assert source_hash == source['source_sha256']
        names = sorted({Path(image['src']).name for image in source['images']})
        pending = set(row.get('figures_pending', []))
        assert pending <= set(names)
        reviewed = sorted(set(names) - pending)
        figures.update({name:sha(SOURCE/'_images'/name) for name in reviewed})
        pages[page] = dict(page=page,sha256=source_hash,batch=batch,
            status='text_read_figure_review_incomplete' if pending else 'documentation_reviewed',
            reviewed_on=reviewed_on,text_read='entire article',figure_count=len(source['images']),unique_figure_count=len(names),
            figures_reviewed=reviewed,figures_pending=sorted(pending),sections_read=[h['text'] for h in source['headings']],
            notes=report,documentation_scope='Entire text reviewed. Figure review is incomplete.' if pending else
                'Entire text and supplied figures reviewed.',api_evidence=[],render_validation=None,
            pending=['Independent runtime comparisons of the documented tools.'] if names else [])
    assert len(figures) == expected_figures
    data.update(manual_figure_sha256=figures,
                manual_contact_sheets={path.name:sha(path) for path in sorted(output.glob('manual_*.png'))})
    write(RESEARCH/manifest,data)
    if recipe is not None:
        registry_stem = stem if registry_number is None else f'feedback_{registry_number:02d}'
        registry_path = RESEARCH/f'{registry_stem}_recipe_metadata_v1.json'
        if registry_number is None:
            registry = dict(schema_version='1.0-draft',batch=batch,status='served_by_pilot_0.3',coverage=summary,
                            alias_status='English vocabulary.',entries=[recipe])
        else:
            registry = read(registry_path)
            assert [entry['id'] for entry in registry['entries']] == [recipe['id']]
            registry['entries'] = [recipe]
        verification = validate(registry,expected_records=1)
        write(registry_path,registry)
        write(RESEARCH/f'evidence/{registry_stem}_metadata_validation_v1.json',verification)

    ledger['pages'] = sorted(pages.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in pages.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in pages.values())
    ledger['batches'][batch] = summary
    full = sum(p in priority and r['text_read']=='entire article' for p,r in pages.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in pages.items())
    progress_path = RESEARCH/'evidence'/f"progress_{reviewed_on.replace('-','_')}.json"
    if progress_path.exists():
        progress = read(progress_path)
    else:
        prior = max(p for p in progress_path.parent.glob('progress_????_??_??.json') if p.name < progress_path.name)
        progress = read(prior)
        progress['date'] = reviewed_on
    counts = progress['original_render_records_by_manifest']
    manifest_key = Path(manifest).stem
    records_added = render_count = 0
    if rendered:
        records = data['records']
        records_added = len(records) if manifest_key not in counts else 0
        render_count = sum(row['render_invocations'] for row in records)
        counts[manifest_key] = render_count
    cards = list((RESEARCH/'cards').glob('*.md'))
    assert all(len(p.read_text(encoding='utf-8').splitlines()) <= 30 for p in cards)
    delivery = f'Pilot 0.3 serves {expected_pages} additional source readings.'
    if recipe is not None:
        delivery = f"Pilot 0.3 serves {recipe['id']} and {expected_pages} additional source readings."
    progress.update(last_batch=batch,full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        cards=len(cards),actual_render_invocations=sum(counts.values()),final_display_png_outputs=progress['final_display_png_outputs']+records_added,
        physical_renderer_invocations_this_batch=render_count,excluded_initial_render_trials_this_batch=0,
        mcp_delivery=delivery)
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],cards=len(cards),figures_complete=complete)))
