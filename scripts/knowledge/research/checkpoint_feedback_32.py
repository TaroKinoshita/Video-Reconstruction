"""Record the inspected figures without recounting already-read text."""

import json
from pathlib import Path

from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_32'
REVIEW = 'FEEDBACK_32_READING.md'
ANIMATED_PAGE = 'modeling/meshes/tools/extrude_manifold.html'
ANIMATION = 'modeling_meshes_tools_extrude-manifold_example.gif'
SHARED_BEVEL_PAGE = 'modeling/meshes/editing/edge/bevel.html'
BEVEL_EVIDENCE = 'evidence/feedback_19_geometry_5_2_0.json'
PENDING_REPLACEMENTS = {
    'Supplied figures, version-specific API and applicable runtime controls remain unverified.':
        'Version-specific API and applicable runtime controls remain unverified.',
    'Figure inspection and broader runtime behavior.': 'Broader runtime behavior.',
    'Figure inspection and execution of these specific functions.': 'Execution of these specific functions.',
}


def main():
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {row['page']:row for row in ledger['pages']}
    inventory = map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines())
    priority = {row['page'] for row in inventory if row['priority'] is not None}
    sheet_plan = read(OUTPUT/'figure_plan.json')
    assets = list(dict.fromkeys(name for row in sheet_plan for name in row['inspect']))
    assert len(assets) == 91 and sum(len(row['inspect']) for row in sheet_plan) == 93
    plan = [row for row in sheet_plan if row['page'] != ANIMATED_PAGE]
    bevel = read(GENERATED/'pages'/Path(SHARED_BEVEL_PAGE).with_suffix('.json'))
    bevel_names = sorted({Path(image['src']).name for image in bevel['images']})
    prior_hashes = read(RESEARCH/BEVEL_EVIDENCE)['manual_figure_sha256']
    assert len(bevel_names) == 26 and all(sha(SOURCE/'_images'/n)==prior_hashes[n] for n in bevel_names)
    plan.append(dict(page=SHARED_BEVEL_PAGE,inspect=bevel_names,reused_figure_evidence=BEVEL_EVIDENCE))
    assert len({row['page'] for row in plan}) == len(plan) == 46
    contact_sheets = {p.name:sha(p) for p in sorted(OUTPUT.glob('review_*.png'))}
    assert len(contact_sheets) == 12
    asset_records = {name:dict(sha256=sha(SOURCE/'_images'/name),sheet=f'review_{index//8:02}.png')
                     for index,name in enumerate(assets) if name != ANIMATION}
    asset_records.update({name:dict(sha256=prior_hashes[name],reused_figure_evidence=BEVEL_EVIDENCE) for name in bevel_names})
    animation = entries[ANIMATED_PAGE]
    animation.pop('figure_review',None)
    animation.update(status='text_read_figure_review_incomplete',figures_reviewed=[],figures_pending=[ANIMATION])
    animation['figures_partially_reviewed'][ANIMATION] = 'Inspected earlier frames and an F32 sequence at two-second intervals. Full playback remains pending.'
    sampled_animation = dict(page=ANIMATED_PAGE,asset=ANIMATION,sequence_sha256=sha(OUTPUT/'manifold.gif_tiles.png'))
    page_records = []
    for row in plan:
        page = row['page']
        entry = entries[page]
        source = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        assert page in priority and entry['text_read'] == 'entire article'
        assert sha(SOURCE/page) == entry['sha256'] == source['source_sha256']
        supplied = {Path(image['src']).name for image in source['images']}
        earlier = set(entry.get('figures_reviewed',[]))
        if entry.get('figure_review',{}).get('batch') != 'F32':
            assert supplied-earlier == set(row['inspect'])
            entry['figure_review'] = dict(batch='F32',notes=REVIEW,figures=row['inspect'])
            if 'reused_figure_evidence' in row:
                entry['figure_review']['reused_figure_evidence'] = row['reused_figure_evidence']
        assert supplied == earlier|set(row['inspect'])
        entry.update(status='documentation_reviewed',figure_count=len(source['images']),
                     unique_figure_count=len(supplied),figures_reviewed=sorted(supplied),figures_pending=[],
                     documentation_scope='Entire text and supplied figures reviewed. Prior runtime and external resource scopes remain as recorded.')
        entry['pending'] = [PENDING_REPLACEMENTS.get(item,item) for item in entry.get('pending',[])
                            if item != 'Remaining figure review' and not item.startswith('Visual review of ')]
        page_records.append(dict(row,sha256=entry['sha256']))

    write(RESEARCH/'evidence/feedback_32_figures.json',dict(pages=page_records,assets=asset_records,sheets=contact_sheets,
        sampled_animation=sampled_animation))
    ledger['completed_close_reviews'] = sum(r['status']=='documentation_reviewed' for r in ledger['pages'])
    ledger['batches']['F32'] = 'Completed pending figure reviews on 46 priority pages with 90 newly viewed assets and 26 identical previously reviewed assets.'
    complete = sum(p in priority and r['status']=='documentation_reviewed' for p,r in entries.items())
    progress_path = RESEARCH/'evidence/progress_2026_12_07.json'
    progress = read(progress_path)
    assert progress['last_batch'] in ('F31','F32') and complete == 494
    progress.update(last_batch='F32',text_and_figures_articles=ledger['completed_close_reviews'],
        initial_priority_text_and_figures_articles=complete,physical_renderer_invocations_this_batch=0,
        excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Pilot 0.3 serves the stable-ID card and updated figure review status.')
    write(ledger_path,ledger)
    write(progress_path,progress)
    print(json.dumps(dict(priority_text=progress['initial_priority_full_text_articles'],
        priority_text_and_figures=complete,priority_text_and_figures_percent=round(100*complete/len(priority),2))))


if __name__ == '__main__':
    main()
