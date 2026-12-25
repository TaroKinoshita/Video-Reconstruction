"""Persist bounded 08C closed-shell pressure/internal-spring research."""
import ast
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE='2026-12-06'
REVIEWS={
 'physics/cloth/settings/physical_properties.html':['Pressure/internal-group masks, nonzero/negative fluid density or force, holes/leaks, solver-reference volume internals, long-run/material/performance calibration'],
 'modeling/meshes/editing/edge/subdivide.html':['UI operator full selection/corner/ngon/smoothing/fractal option matrix; only all-edge BMesh cube subdivision exercised'],
 'modeling/meshes/editing/face/grid_fill.html':['Actual Grid Fill operator/span/offset/blending and arbitrary boundary patching'],
 'modeling/meshes/editing/face/fill.html':['Actual Fill operator and watertight cap/hole-repair validation'],
}


def main():
    ledger=read(RESEARCH/'reading_ledger.json');entries={p['page']:p for p in ledger['pages']}
    root=GENERATED/'experiments/cushion_08';prior=read(root/'prior_review_records.json')
    assert len(prior)==1
    figures={}
    for page,pending in REVIEWS.items():
        extracted=read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
        assert not any(n.endswith('.svg') for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entry={'page':page,'sha256':extracted['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'08C','reviewed_on':DATE,
            'figure_count':len(extracted['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in extracted['headings']],
            'notes':'CUSHION_READING.md','documentation_scope':'Entire text and supplied rasters inspected; no external assets/scripts downloaded.',
            'api_evidence':['evidence/cushion_rna_5_2_0.json','evidence/cushion_probe_5_2_0.json'],
            'render_evidence':'evidence/cushion_renders_5_2_0.json',
            'render_validation':'Selected seam-pinned zero-gravity closed-shell pressure/internal-spring controls; no fluid/foam/contact/calibration/full-intersection certificate.',
            'pending':pending}
        if page in prior:entry['prior_review_record']=prior[page]
        entries[page]=entry
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews']=sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['08C']='complete bounded closed-cushion pressure/internal-spring study: 3 new full text/figure reviews + 1 revisit, 34 unique rasters, 8 numeric settings plus repeat, 7 final renders, 2 cards; weighted/leak/fluid/physical calibration pending'
    ledger['next_action']='09A: asset/library reuse prerequisites: marking/asset metadata, append vs link, overrides and editable dependencies; retain advanced Cloth/disk/animated/GN/Cycles/SVG tasks pending.'
    assert ledger['text_read_pages']==137 and ledger['completed_close_reviews']==124
    sources=['src/vrecon/scene/manual_cushion.py','src/vrecon/scene/manual_drape.py',
             'src/vrecon/scene/manual_layout.py','src/vrecon/scene/manual_construction.py']
    hashes={p:sha(ROOT/p) for p in sources}
    path=RESEARCH/'evidence/cushion_renders_5_2_0.json';manifest=read(path)
    probe=read(RESEARCH/'evidence/cushion_probe_5_2_0.json')
    manifest['source_sha256']=hashes
    manifest['execution']='Unchanged ownership, sampling, sequential frame/cache and static-extraction helpers extracted by AST; new module project imports removed; directly submitted to Blender MCP.'
    manifest['source_figures_reviewed']=figures
    manifest['unique_source_figures_reviewed']=len({n for names in figures.values() for n in names})
    manifest['source_figure_occurrences']=sum(len(read(GENERATED/'pages'/Path(p).with_suffix('.json'))['images']) for p in REVIEWS)
    manifest['comparisons_reviewed']={p.name:sha(p) for p in root.glob('*comparison.png')}
    manifest['final_state']=read(RESEARCH/'evidence/cushion_final_state_5_2_0.json')
    order=read(RESEARCH/'evidence/cushion_input_order_5_2_0.json')
    assert order['exact_input_order_match'] and all(v==0 for v in order['maximum_initial_coordinate_difference_by_case'].values())
    order.update(observed_on=DATE,source_sha256=hashes)
    manifest['initial_coordinate_order_evidence']='evidence/cushion_input_order_5_2_0.json'
    for record in manifest['records']:
        p=Path(record['image']);p=p if p.is_absolute() else ROOT/p
        record['image'],record['sha256']=p.relative_to(ROOT).as_posix(),sha(p)
        reference=probe['cases'][record['case']]
        assert record['parameters']['metrics']==reference['metrics']
        assert record['parameters']['settings']==reference['settings']
        assert record['parameters']['cache']['is_frame_skip'] is False
    summary={}
    for case,data in probe['cases'].items():
        initial=data['initial_topology']['signed_volume'];end=data['metrics']['24']
        summary[case]={'initial_signed_volume':initial,'final_signed_volume':end['signed_volume'],
            'signed_volume_change_percent':(end['signed_volume']/initial-1)*100,
            'raw_bounding_height':end['dimensions'][2],'pin_max_error':end['pin_max_error']}
    manifest['numeric_case_summary']=summary
    manifest['physical_renderer_invocations_this_batch']=7
    manifest['final_diagnostic_render_invocations_this_batch']=7
    manifest['limits']=['One closed 386-vertex/384-quad cube-derived shell, equatorial 32-vertex pins, zero gravity, frames 1..24 at 24 fps.',
        'No object/self collisions, actual fluid/foam stuffing, pressure masks, holes/leaks, negative force/density or material calibration.',
        'Signed volume/topology are not a full geometric-solid/self-intersection certificate. Snapshots do not establish equilibrium or conserved volume.',
        'Automatic/custom targets are distinct modes; custom BMesh initial target did not exactly reproduce solver-auto geometry. Internal spring count/connectivity not inspected.',
        'Seven Cycles CPU renders: four threads/32 fixed samples/seed 0/CPU OIDN/AgX/480x400; frozen snapshots, display Subsurf 1, no Solidify.',
        'Rigid display placement offsets use raw bounds; floor contact is not simulated. Numeric geometry metrics precede display subdivision.']
    assert len(manifest['records'])==7 and len(manifest['comparisons_reviewed'])==4
    assert manifest['unique_source_figures_reviewed']==34 and manifest['source_figure_occurrences']==39
    final=manifest['final_state']
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['owned_research_blocks'].values())
    assert len(probe['cases'])==8 and probe['repeat_max_vertex_error']==0
    assert probe['short_springs_vs_no_springs_max_vertex_error']==0 and probe['inactive_target_change_max_vertex_error']==0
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
    assert len(cards)==44 and sum(counts.values())==139 and pngs==145
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    for p in [ROOT/sources[0],Path(__file__)]:ast.parse(p.read_text(encoding='utf-8'))
    progress={'date':DATE,'last_batch':'08C','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],'initial_priority_full_text_articles':full,
        'initial_priority_text_and_figures_articles':complete,'initial_priority_reading_percent':round(full/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'actual_render_invocations':sum(counts.values()),
        'final_display_png_outputs':pngs,'cards':len(cards),'overall_completion_percent':None,
        'physical_renderer_invocations_this_batch':7,'excluded_initial_render_trials_this_batch':0,
        'mcp_delivery':'Official-source design/static contract plus 13 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.',
        'reason':'Page coverage is not weighted work completion; final-diagnostic counts exclude separately retained earlier framing/context trials; broader verification/recipes/production retrieval remain unfinished.'}
    write(RESEARCH/'reading_ledger.json',ledger);write(path,manifest)
    write(RESEARCH/'evidence/cushion_probe_5_2_0.json',probe)
    write(RESEARCH/'evidence/cushion_input_order_5_2_0.json',order)
    write(RESEARCH/f'evidence/progress_{DATE.replace("-","_")}.json',progress)
    print(json.dumps(progress,indent=2))


if __name__=='__main__':main()
