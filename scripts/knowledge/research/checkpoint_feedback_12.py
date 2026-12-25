"""Record the completed constant-input family review."""

import json
from pathlib import Path

from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


def main():
    batch = 'F12'
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    pages = {row['page']: row for row in ledger['pages']}
    inventory = map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines())
    priority = {row['page'] for row in inventory if row['priority'] is not None}
    readings = read(RESEARCH/'feedback_12_readings.json')
    assert len({row['page'] for row in readings}) == 7
    hashes, figures = {}, {}
    for row in readings:
        page = row['page']
        assert page in priority and (page not in pages or pages[page]['batch'] == batch)
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        hashes[page] = sha(SOURCE/page)
        assert hashes[page] == source['source_sha256']
        names = sorted({Path(image['src']).name for image in source['images']})
        figures.update({name:sha(SOURCE/'_images'/name) for name in names})
        pages[page] = dict(page=page,sha256=hashes[page],batch=batch,status='documentation_reviewed',
            reviewed_on='2026-12-07',text_read='entire article',figure_count=len(source['images']),unique_figure_count=len(names),
            figures_reviewed=names,figures_pending=[],sections_read=[h['text'] for h in source['headings']],
            notes='FEEDBACK_12_READING.md',documentation_scope='Entire text and supplied figures reviewed.',
            api_evidence=[],render_validation=None,pending=['Runtime compatibility across node tree types.'])
    assert len(figures) == 7
    outputs = ROOT/'runs/knowledge_pilot/feedback_12'
    write(RESEARCH/'evidence/feedback_12_reading.json',dict(pages=hashes,figures=figures,
        contact_sheets={path.name:sha(path) for path in sorted(outputs.glob('manual_*.png'))}))
    ledger['pages'] = sorted(pages.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in pages.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in pages.values())
    ledger['batches'][batch] = 'Seven constant-input articles and seven figures. Two-card curtain and lighting workflow.'
    full = sum(p in priority and r['text_read']=='entire article' for p,r in pages.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in pages.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    progress.update(last_batch=batch,full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        physical_renderer_invocations_this_batch=0,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Pilot 0.3 offers a two-card curtained room lighting sequence and seven additional source readings.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],figures_complete=complete)))


if __name__ == '__main__':
    main()
