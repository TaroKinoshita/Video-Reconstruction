"""Persist 07C direction, cyclic and straight interval evidence with bounded claims."""
import ast
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE='2026-12-06'
PAGES=['modeling/geometry_nodes/curve/operations/trim_curve.html',
 'modeling/geometry_nodes/curve/operations/reverse_curve.html',
 'modeling/geometry_nodes/curve/read/curve_length.html',
 'modeling/geometry_nodes/curve/read/spline_length.html',
 'modeling/geometry_nodes/curve/read/endpoint_selection.html',
 'modeling/geometry_nodes/curve/read/is_spline_cyclic.html',
 'modeling/geometry_nodes/curve/write/set_spline_cyclic.html']


def near(value,target):assert abs(value-target)<2e-6,(value,target)


def main():
    exp=GENERATED/'experiments/trim_07';ledger=read(RESEARCH/'reading_ledger.json')
    entries={p['page']:p for p in ledger['pages']};prior_path=exp/'prior_review_records.json'
    if not prior_path.exists():write(prior_path,{p:entries[p] for p in PAGES if p in entries})
    assert read(prior_path)=={}
    probe=read(RESEARCH/'evidence/trim_probe_5_2_0.json');cases=probe['cases'];assert len(cases)==21
    for data in cases.values():
        assert data['instance_count']==data['sample_count']
        assert all('cyclic' in row for row in data['samples'])
    near(cases['line_length_raw']['steps_by_y']['0.0'][0],.4)
    for case in ('exact_119','exact_120','exact_121','exact_boundary_below','exact_boundary_above','multi_exact'):
        for steps in cases[case]['steps_by_y'].values():
            for value in steps:near(value,.35)
    assert cases['exact_short']['sample_count']==1
    assert cases['exact_boundary_below']['sample_count']==4 and cases['exact_boundary_above']['sample_count']==5
    assert cases['multi_exact']['sample_count']==7 and cases['multi_global_wrong']['sample_count']==12
    near(cases['multi_global_wrong']['steps_by_y']['0.0'][0],.24)
    near(cases['multi_global_wrong']['steps_by_y']['0.5'][0],.16)
    near(cases['trim_factor']['samples'][0]['position'][0],.3)
    near(cases['trim_length']['samples'][0]['position'][0],.25)
    assert cases['trim_start_after_end']['sample_count']==1
    near(cases['trim_start_after_end']['samples'][0]['position'][0],.96)
    near(cases['trim_length_inactive_socket']['samples'][0]['position'][0],0)
    near(cases['trim_length_inactive_socket']['samples'][-1]['position'][0],1)
    assert all(row['tangent'][0]<-.99999 for row in cases['reverse_line']['samples'])
    assert all(row['cyclic'] for row in cases['cyclic_raw']['samples'])
    assert sum(row['endpoint'] for row in cases['cyclic_raw']['samples'])==2
    assert not any(row['cyclic'] for row in cases['cyclic_trim']['samples'])
    near(cases['cyclic_trim']['samples'][0]['result_length'],2)
    near(cases['open_then_trim']['samples'][0]['result_length'],1.5)
    normal,reverse=(probe['profile_controls'][key] for key in ('False','True'))
    assert normal['positions']==reverse['positions']
    assert normal['signed_volume']>0 and reverse['signed_volume']<0
    assert abs(normal['signed_volume']+reverse['signed_volume'])<1e-12
    assert all(d['boundary_edges']==d['nonmanifold_edges']==0 for d in (normal,reverse))
    summary={'version':probe['version'],'cases':{},'profile_reversal':{
        'positions_exact_match':normal['positions']==reverse['positions'],
        'signed_volume_original':normal['signed_volume'],'signed_volume_reversed':reverse['signed_volume'],
        'boundary_edges':[normal['boundary_edges'],reverse['boundary_edges']],
        'nonmanifold_edges':[normal['nonmanifold_edges'],reverse['nonmanifold_edges']]},
        'interval_policy':{'step':.35,'formula':'N=floor(source per-spline L/d), capture INT on CURVE before trim; Trim LENGTH [0,N*d], then COUNT N+1',
            'tolerance':2e-6,'scope':'Tested straight local-coordinate lengths at unit scale; omit remainder; not analytic arbitrary-curve arc distances.'}}
    for case,data in cases.items():
        rows=data['samples']
        summary['cases'][case]={'sample_count':data['sample_count'],'instance_count':data['instance_count'],
            'positions':[r['position'] for r in rows],'cyclic':[r['cyclic'] for r in rows],
            'endpoint_flags':[r['endpoint'] for r in rows],'steps_by_y':data['steps_by_y'],
            'source_spline_lengths':sorted(set(r['source_length'] for r in rows)),
            'source_total_lengths':sorted(set(r['source_total'] for r in rows)),
            'result_lengths':sorted(set(r['result_length'] for r in rows))}
    final=read(RESEARCH/'evidence/trim_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['research_names'].values())
    figures={}
    for page in PAGES:
        data=read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in data['images']))
        assert not any(n.endswith('.svg') for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entries[page]={'page':page,'sha256':data['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'07C','reviewed_on':DATE,
            'figure_count':len(data['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in data['headings']],
            'notes':'CURVE_TRIM_READING.md','documentation_scope':'Entire text and all eight supplied raster figures inspected.',
            'api_evidence':['evidence/trim_api_5_2_0.json','evidence/trim_probe_5_2_0.json','evidence/trim_summary_5_2_0.json'],
            'render_evidence':'evidence/trim_renders_5_2_0.json',
            'render_validation':'Four straight-interval/cyclic-operation-order controls; reverse/profile/multi-spline/boundary/short cases numeric-only.',
            'pending':['Bezier/NURBS trim type/handles, arbitrary cyclic/seam/wrapped intervals, curved analytic arc spacing, trim-normal continuity, exact integer float thresholds, animation and production endpoint/fitting system.']}
    for page in ('modeling/geometry_nodes/curve/operations/resample_curve.html','modeling/geometry_nodes/curve/operations/curve_to_points.html'):
        entries[page]['follow_up_evidence_07C']='evidence/trim_summary_5_2_0.json: selected straight per-spline trim/count interval policy checked; not arbitrary curved arc or animation proof.'
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values())
    ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert ledger['text_read_pages']==162 and ledger['completed_close_reviews']==149
    ledger['batches']['07C']='complete bounded trim/direction/seam/interval study: 7 entire articles, 8 rasters, 21 numeric cases plus 2 profile controls, 4 final renders, 2 cards; cyclic source warning contradicted by selected runtime case'
    ledger['next_action']='07D: curve primitive/fillet and rounded corner prerequisites for editable pipes/trim/stems; retain arbitrary seams/branches/frames, materials/Cloth/libraries/SVG work pending.'
    path=RESEARCH/'evidence/trim_renders_5_2_0.json';manifest=read(path);assert len(manifest['records'])==4
    for item in manifest['records']:
        assert item['parameters']==cases[item['case']]
        image=Path(item['image']);item['image']=image.relative_to(ROOT).as_posix();item['sha256']=sha(image)
    files=['src/vrecon/scene/manual_curve_trim.py','src/vrecon/scene/manual_curves.py','src/vrecon/scene/manual_construction.py',
           'scripts/knowledge/research/checkpoint_trim.py','scripts/knowledge/research/build_trim_metadata.py']
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    manifest.update(observed_on=DATE,source_sha256={p:sha(ROOT/p) for p in files},
        manual_source_sha256={p:entries[p]['sha256'] for p in PAGES},source_figures_reviewed=figures,
        source_figure_occurrences=8,unique_source_figures_reviewed=8,
        comparisons_reviewed={p.name:sha(p) for p in exp.glob('*comparison.png')},
        probe_sha256=sha(RESEARCH/'evidence/trim_probe_5_2_0.json'),api_sha256=sha(RESEARCH/'evidence/trim_api_5_2_0.json'),
        final_state=final,final_render_invocations=4,physical_renderer_invocations_this_batch=4,excluded_initial_render_trials=0,
        execution='Unchanged ResearchScene/CurveScene/curve/node_tree extracted by AST; full new module submitted directly via Blender MCP, only owned temporary data.',
        limits=['Selected straight POLY lines and cyclic square at unit scale; .35 m interval within float tolerance, no arbitrary analytic arc or world transform proof.',
                'Runtime cyclic trim generated an open part despite source warning; do not generalize to every cyclic path, wrap or seam.',
                'Profile reversal numeric signed-volume/position check only; no generic solid/intersection certificate. Four renders use native guides connecting sampled positions.',
                'Initial cyclic capture and inactive-socket diagnostic corrected; no discarded initial render.'])
    assert sum(map(len,figures.values()))==8 and len(manifest['comparisons_reviewed'])==2
    priority={p['page'] for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()] if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items())
    complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        data=manifest if p==path else read(p);records=data.get('records',data.get('renders',[]))
        counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==55
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    assert sum(counts.values())==153 and pngs==159
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='07C',full_text_articles=162,text_and_figures_articles=149,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,
        initial_priority_reading_percent=round(full/len(priority)*100,2),cards=55,
        original_render_records_by_manifest=counts,actual_render_invocations=153,final_display_png_outputs=159,
        physical_renderer_invocations_this_batch=4,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 24 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    write(RESEARCH/'evidence/trim_summary_5_2_0.json',summary)
    manifest['summary_sha256']=sha(RESEARCH/'evidence/trim_summary_5_2_0.json')
    write(RESEARCH/'reading_ledger.json',ledger);write(path,manifest)
    write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    print(json.dumps({'full_text':162,'text_and_figures':149,'priority_text':full,'priority_figures':complete,
        'priority_percent':progress['initial_priority_reading_percent'],'renders':153,'display_pngs':159,'cards':55}))


if __name__=='__main__':main()
