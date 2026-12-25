"""Persist 08B self-contact evidence without treating partial checks as certification."""
import ast
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE='2026-12-06'
REVIEWS={
 'modeling/meshes/properties/vertex_groups/introduction.html':['Lattice/other consumers and armature-role behavior beyond local mesh groups'],
 'modeling/meshes/properties/vertex_groups/vertex_groups.html':['Actual UI/operators/mirror/copy/filter/normalization and locked editing modes'],
 'modeling/meshes/properties/vertex_groups/assigning_vertex_group.html':['UI additive selection/assignment operators and inter-object group copying'],
 'modeling/meshes/properties/vertex_groups/vertex_weights.html':['Deform-only normalization, filtered/UI/clipboard behavior and arbitrary locked operations'],
 'physics/cloth/settings/collisions.html':['Other topologies/animation/high-speed/full-surface contact, partial/zero exclusions, friction/clamp/quality/distance/scale sweeps'],
}


def main():
    ledger=read(RESEARCH/'reading_ledger.json');entries={p['page']:p for p in ledger['pages']}
    root=GENERATED/'experiments/selfcontact_08';prior=read(root/'prior_review_records.json')
    assert len(prior)==1
    figures={}
    for page,pending in REVIEWS.items():
        extracted=read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
        assert not any(n.endswith('.svg') for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entry={'page':page,'sha256':extracted['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'08B','reviewed_on':DATE,
            'figure_count':len(extracted['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in extracted['headings']],
            'notes':'SELF_CONTACT_READING.md','documentation_scope':'Entire text and all supplied rasters inspected; no linked regression files or character assets downloaded.',
            'api_evidence':['evidence/selfcontact_rna_5_2_0.json','evidence/selfcontact_probe_5_2_0.json'],
            'render_evidence':'evidence/selfcontact_renders_5_2_0.json',
            'render_validation':'Selected connected-fold on/off/distance/quality/full-exclusion and data-API group controls only; raw plane/edge checks are not a universal collision certificate.',
            'pending':pending}
        if page in prior:entry['prior_review_record']=prior[page]
        entries[page]=entry
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews']=sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['08B']='complete bounded connected-fold self-contact/group study: 4 new full text/figure reviews + 1 revisit, 16 unique rasters, 7 numeric settings plus repeat/group probes, 8 final renders + 1 retained framing trial, 2 cards; advanced/full-surface/animated contact pending'
    ledger['next_action']='08C: closed cushion/pressure/internal-spring prerequisites with bounded local static fixtures; retain animated pins/characters, disk persistence, asset libraries and advanced GN/Cycles/SVG tasks pending.'
    assert ledger['text_read_pages']==134 and ledger['completed_close_reviews']==121
    sources=['src/vrecon/scene/manual_selfcontact.py','src/vrecon/scene/manual_drape.py',
             'src/vrecon/scene/manual_layout.py','src/vrecon/scene/manual_construction.py']
    hashes={p:sha(ROOT/p) for p in sources}
    path=RESEARCH/'evidence/selfcontact_renders_5_2_0.json';manifest=read(path)
    probe=read(RESEARCH/'evidence/selfcontact_probe_5_2_0.json')
    manifest['source_sha256']=hashes
    manifest['execution']='Unchanged owned-scene/Cloth sampling/advance/cache/static extraction helpers extracted by AST; new module project imports removed; submitted directly to Blender MCP.'
    manifest['source_figures_reviewed']=figures
    manifest['unique_source_figures_reviewed']=len({n for names in figures.values() for n in names})
    manifest['comparisons_reviewed']={p.name:sha(p) for p in root.glob('*comparison.png')}
    manifest['final_state']=read(RESEARCH/'evidence/selfcontact_final_state_5_2_0.json')
    for record in manifest['records']:
        p=Path(record['image']);p=p if p.is_absolute() else ROOT/p
        record['image'],record['sha256']=p.relative_to(ROOT).as_posix(),sha(p)
        assert record['parameters']['metrics']['36']==probe['cases'][record['case']]['metrics']['36']
        assert record['parameters']['settings']==probe['cases'][record['case']]['settings']
    trial=root/'initial_framing'
    issue={'version':'5.2.0 LTS','observed_on':DATE,'trial_render_invocations':1,
        'issue':'Initial wide-distance oblique view clipped the lifted fold.',
        'repair':'Matched wider overview renders for both regular and wide-distance cases show the full shape.',
        'image':(trial/'self_wide_front.png').relative_to(ROOT).as_posix(),'image_sha256':sha(trial/'self_wide_front.png'),
        'initial_source':(trial/'manual_selfcontact.py').relative_to(ROOT).as_posix(),'initial_source_sha256':sha(trial/'manual_selfcontact.py'),
        'included_in_final_diagnostic_render_counts':False}
    manifest['retained_initial_trial_issue']='evidence/selfcontact_initial_framing_issue_5_2_0.json'
    manifest['physical_renderer_invocations_this_batch']=9
    manifest['final_diagnostic_render_invocations_this_batch']=8
    manifest['limits']=['One connected 333-vertex/288-quad strip with fully pinned lower panel; no external collider; object collisions off, selected self-contact controls only.',
        'Raw conditional upper-vertex vertical gaps and known lower-plane edge intersections are not general all-triangle/continuous-time/closest-surface certificates. Sample populations differ.',
        'No global collision guarantee follows from zero sampled failures, repeat equality or a plausible image.',
        'Isolated low-step/low-iteration cases are numeric only; joint low-budget and distance/exclusion controls were rendered as evaluated static snapshots.',
        'Eight final CPU/Cycles renders, 4 threads/32 fixed samples/seed 0/CPU OIDN/AgX/480x400; .003 display Solidify, no display Subsurf. One initial framing trial retained/excluded.',
        'No material calibration, convergence/performance, partial/zero exclusion semantics, friction/clamp sweep, rig/animation/library/cross-version certification.']
    assert len(manifest['records'])==8 and len(manifest['comparisons_reviewed'])==4
    assert manifest['unique_source_figures_reviewed']==16 and sum(len(v) for v in figures.values())==18
    final=manifest['final_state']
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['owned_research_blocks'].values())
    assert probe['repeat_max_vertex_error']==0 and probe['exclude_vs_off_max_vertex_error']==0
    assert probe['cases']['self_low_quality']['metrics']['36']['upper_edges_crossing_pinned_panel_interior']==13
    probe.update(observed_on=DATE,source_sha256=hashes,final_state=final)
    inventory={p['page']:p for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()]}
    priority={p for p,data in inventory.items() if data.get('priority') is not None}
    full=sum(p['page'] in priority and p.get('text_read')=='entire article' for p in ledger['pages'])
    complete=sum(p['page'] in priority and p['status']=='documentation_reviewed' for p in ledger['pages'])
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        d=manifest if p==path else read(p);records=d.get('records',d.get('renders',[]))
        counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    cards=list((RESEARCH/'cards').glob('*.md'))
    assert len(cards)==42 and sum(counts.values())==132 and pngs==138
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    for p in [ROOT/sources[0],Path(__file__)]:ast.parse(p.read_text(encoding='utf-8'))
    progress={'date':DATE,'last_batch':'08B','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],'initial_priority_full_text_articles':full,
        'initial_priority_text_and_figures_articles':complete,'initial_priority_reading_percent':round(full/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'actual_render_invocations':sum(counts.values()),
        'final_display_png_outputs':pngs,'cards':len(cards),'overall_completion_percent':None,
        'physical_renderer_invocations_this_batch':9,'excluded_initial_render_trials_this_batch':1,
        'mcp_delivery':'Official-source design/static contract plus 11 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.',
        'reason':'Page coverage is not weighted work completion; final-diagnostic counts exclude separately retained framing/context trials; broader verification/recipes/production retrieval remain unfinished.'}
    write(RESEARCH/'reading_ledger.json',ledger);write(path,manifest)
    write(RESEARCH/'evidence/selfcontact_probe_5_2_0.json',probe)
    write(RESEARCH/'evidence/selfcontact_initial_framing_issue_5_2_0.json',issue)
    write(RESEARCH/f'evidence/progress_{DATE.replace("-","_")}.json',progress)
    print(json.dumps(progress,indent=2))


if __name__=='__main__':main()
