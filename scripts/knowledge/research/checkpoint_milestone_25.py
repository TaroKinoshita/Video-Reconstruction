"""Publish the manually read, source-only 25% checkpoint. No execution claims."""
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, RESEARCH, GENERATED, SOURCE


def main():
    readings = read(RESEARCH / 'milestone_25_readings.json')
    ledger = read(RESEARCH / 'reading_ledger.json')
    entries = {p['page']: p for p in ledger['pages']}
    priority = {p['page'] for p in map(json.loads, (GENERATED / 'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p.get('priority') is not None}
    assert len(priority) == 987 and len(readings) == len({r['page'] for r in readings}) == 40
    notes = ['# Priority reading milestone: 25%', '', '2026-12-06. Forty new entire articles read in four bounded groups.', '',
             'Scope: full source text, including warnings, tables and captions. Supplied figures are queued separately; no new API, numeric or rendering validation is claimed. Source statements below are paraphrased; explicit project implications are labeled inference. Local source hashes and headings are in the reading ledger.', '',
             'The milestone is 247/987 initial-priority full-text articles (25.03%), not weighted completion of all research or a model-quality result.', '']
    manifest = []
    for r in readings:
        page = r['page']
        assert page in priority
        assert page not in entries or entries[page].get('batch') == '25A-D', page
        d = read(GENERATED / 'pages' / Path(page).with_suffix('.json'))
        assert sha(SOURCE / page) == d['source_sha256']
        figures = list(dict.fromkeys(Path(im['src']).name for im in d['images']))
        entries[page] = dict(page=page, sha256=d['source_sha256'],
            status='text_reviewed_figures_pending' if figures else 'documentation_reviewed', text_read='entire article',
            batch='25A-D', reviewed_on='2026-12-06', figure_count=len(d['images']), unique_figure_count=len(figures),
            figures_reviewed=[], figures_pending=figures, sections_read=[h['text'] for h in d['headings']],
            notes='MILESTONE_25_READING.md', documentation_scope='Entire text read; supplied images not newly inspected. Source-only, not an executed recipe.',
            api_evidence=[], render_validation='None in this reading milestone.', pending=['Supplied figures, version-specific API and applicable runtime controls remain unverified.'])
        notes += [f"## Group {r['group']}: {d['title']}", '', f"Source: `{page}`", '', r['findings'], '']
        manifest.append(dict(page=page, source_sha256=d['source_sha256'], text_sha256=sha(GENERATED / Path(page).with_suffix('.txt')),
                             figures_pending=figures, group=r['group']))
    ledger['pages'] = sorted(entries.values(), key=lambda p:p['page'])
    ledger['text_read_pages'] = sum(p.get('text_read') == 'entire article' for p in entries.values())
    ledger['completed_close_reviews'] = sum(p['status'] == 'documentation_reviewed' for p in entries.values())
    full = sum(p in priority and e.get('text_read') == 'entire article' for p,e in entries.items())
    complete = sum(p in priority and e['status'] == 'documentation_reviewed' for p,e in entries.items())
    assert full == 247 and ledger['text_read_pages'] == 260
    ledger['batches']['25A-D'] = '40 new priority full-text readings in four groups; figures tracked pending; no new runtime verification.'
    ledger['next_action'] = '25% full-text threshold reached. Build local Claude knowledge MCP and isolated Blender test environment; model-quality benchmark remains unstarted.'
    write(RESEARCH / 'reading_ledger.json', ledger)
    (RESEARCH / 'MILESTONE_25_READING.md').write_text('\n'.join(notes), encoding='utf-8')
    write(RESEARCH / 'evidence/milestone_25_reading.json', dict(date='2026-12-06', pages=manifest, priority_full_text=full, priority_total=987,
        threshold=247, full_text_total=260, text_and_figures=ledger['completed_close_reviews'], priority_text_and_figures=complete,
        new_api_checks=0, new_renders=0, model_calls=0, note_sha256=sha(RESEARCH / 'MILESTONE_25_READING.md')))
    progress = read(RESEARCH / 'evidence/progress_2026_12_06.json')
    progress.update(last_batch='25A-D', full_text_articles=260, text_and_figures_articles=ledger['completed_close_reviews'],
        initial_priority_full_text_articles=full, initial_priority_text_and_figures_articles=complete,
        initial_priority_reading_percent=round(full/987*100,2), physical_renderer_invocations_this_batch=0)
    write(RESEARCH / 'evidence/progress_2026_12_06.json', progress)
    print(json.dumps({k:progress[k] for k in ['full_text_articles','text_and_figures_articles','initial_priority_full_text_articles','initial_priority_reading_percent']}))


if __name__ == '__main__':
    main()
