"""Publish the explicitly read transform articles and viewed figures."""
import json
from pathlib import Path

from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


def main():
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {row['page']:row for row in ledger['pages']}
    priority = {row['page'] for row in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if row['priority'] is not None}
    readings = read(RESEARCH/'feedback_07_readings.json')
    assert len({r['page'] for r in readings})==9
    hashes = {}
    figures = {}
    for r in readings:
        page = r['page']
        assert page in priority and (page not in entries or entries[page]['batch']=='F07')
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        hashes[page] = sha(SOURCE/page)
        assert hashes[page]==source['source_sha256']
        names = sorted({Path(im['src']).name for im in source['images']})
        figures.update({n:sha(SOURCE/'_images'/n) for n in names})
        entries[page] = dict(page=page,sha256=hashes[page],batch='F07',status='documentation_reviewed',
            reviewed_on='2026-12-07',text_read='entire article',figure_count=len(source['images']),unique_figure_count=len(names),
            figures_reviewed=names,figures_pending=[],sections_read=[h['text'] for h in source['headings']],notes='FEEDBACK_07_READING.md',
            documentation_scope='Entire text and supplied figures reviewed.',api_evidence=[],render_validation='Source review.',
            pending=['Independent runtime comparisons of the documented transform tools.'])
    assert len(figures)==13
    output = ROOT/'runs/knowledge_pilot/feedback_07'
    write(RESEARCH/'evidence/feedback_07_reading.json',dict(pages=hashes,figures=figures,
        contact_sheets={p.name:sha(p) for p in sorted(output.glob('manual_*.png'))}))
    ledger['pages'] = sorted(entries.values(),key=lambda row:row['page'])
    ledger['text_read_pages'] = sum(r['text_read']=='entire article' for r in entries.values())
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in entries.values())
    ledger['batches']['F07'] = 'Nine articles and thirteen figures. Curated lookup sequence and delivery checks.'
    ledger['next_action'] = 'Continue priority reading and expand sequences only where tested cards support a clear task.'
    full = sum(p in priority and r['text_read']=='entire article' for p,r in entries.items())
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in entries.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    progress.update(last_batch='F07',full_text_articles=ledger['text_read_pages'],
        text_and_figures_articles=ledger['completed_close_reviews'],initial_priority_full_text_articles=full,
        initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(100*full/len(priority),2),
        physical_renderer_invocations_this_batch=0,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Pilot 0.3 offers a curated window daylight sequence and nine additional reading notes.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority=full,percent=progress['initial_priority_reading_percent'],figures_complete=complete)))


if __name__ == '__main__':
    main()
