"""Persist 07D primitive/fillet checks, including the observed limiter repair."""
import ast
import json
import math
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE='2026-12-06'
PAGES=['modeling/geometry_nodes/curve/primitives/arc.html',
 'modeling/geometry_nodes/curve/operations/fillet_curve.html',
 'modeling/geometry_nodes/curve/primitives/bezier_segment.html',
 'modeling/geometry_nodes/curve/primitives/quadratic_bezier.html']


def sub(a,b):return [x-y for x,y in zip(a,b)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def norm(v):return math.sqrt(dot(v,v))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]


def main():
    exp=GENERATED/'experiments/bends_07';ledger=read(RESEARCH/'reading_ledger.json')
    entries={p['page']:p for p in ledger['pages']};prior_path=exp/'prior_review_records.json'
    if not prior_path.exists():write(prior_path,{p:entries[p] for p in PAGES if p in entries})
    assert read(prior_path)=={}
    probe=read(RESEARCH/'evidence/bends_probe_5_2_0.json');cases=probe['cases'];assert len(cases)==21
    assert cases['arc_quarter_low']['vertex_count']==4 and cases['arc_quarter_low']['edge_count']==3
    assert cases['arc_quarter_high']['vertex_count']==16 and cases['arc_quarter_high']['edge_count']==15
    assert cases['arc_center']['vertex_count']==cases['arc_center']['edge_count']==17
    assert cases['arc_center']['samples'][0]['probe_cyclic']
    assert abs(cases['arc_radius_two']['samples'][0]['probe_length']/cases['arc_quarter_high']['samples'][0]['probe_length']-2)<1e-6
    assert probe['position_offset_max_difference']==0
    assert cases['bezier_offset_wrong']['bounds'][1][0]>1.27
    assert cases['quadratic_low']['edge_count']==5 and cases['quadratic_high']['edge_count']==17
    assert cases['fillet_bezier_low']['vertex_count']==5 and cases['fillet_bezier_high']['vertex_count']==19
    assert cases['fillet_poly_source_bezier_mode']['vertex_count']==4
    summary={'version':probe['version'],'cases':{},'analytic_checks':{},'scope':probe['scope']}
    for case,data in cases.items():
        positions=[row['position'] for row in data['samples']]
        lengths=[norm(sub(positions[a],positions[b])) for a,b in data['edges']]
        summary['cases'][case]={'vertex_count':data['vertex_count'],'edge_count':data['edge_count'],
            'source_input_spline_type':data['source_input_spline_type'],
            'control_point_count':data['samples'][0]['probe_control_count'],
            'evaluated_path_length':data['samples'][0]['probe_length'],
            'cyclic':data['samples'][0]['probe_cyclic'],'bounds':data['bounds'],
            'first_position':positions[0],'last_position':positions[-1],
            'minimum_edge_length':min(lengths) if lengths else None,
            'zero_length_edges':sum(value<1e-7 for value in lengths),
            'backward_vertical_segments':data['backward_vertical_segments']}
    analytic=summary['analytic_checks']
    analytic['position_offset_max_difference']=probe['position_offset_max_difference']
    cubic=[row['position'] for row in cases['bezier_position']['samples']]
    analytic['cubic_midpoint']=cubic[len(cubic)//2]
    analytic['cubic_max_formula_error']=max(norm(sub(p,[3*t*t-2*t*t*t,3*t*(1-t),t*t*t])) for i,p in enumerate(cubic) for t in [i/(len(cubic)-1)])
    normal=cross(sub(cubic[len(cubic)//2],cubic[0]),sub(cubic[-1],cubic[0]))
    analytic['cubic_max_distance_from_start_mid_end_plane']=max(abs(dot(sub(p,cubic[0]),normal))/norm(normal) for p in cubic)
    analytic['quadratic_max_formula_error']={}
    for case in ('quadratic_low','quadratic_high'):
        points=[row['position'] for row in cases[case]['samples']]
        analytic['quadratic_max_formula_error'][case]=max(norm(sub(p,[t,2*t*(1-t),0])) for i,p in enumerate(points) for t in [i/(len(points)-1)])
    middle=[math.cos(.4),math.sin(.4),0]
    analytic['arc_middle_nearest_low_resolution_vertex_distance']=min(norm(sub(row['position'],middle)) for row in cases['arc_points_low']['samples'])
    analytic['fillet_corner_max_radius_error']={}
    for case in ('fillet_poly_high','fillet_bezier_high'):
        points=[row['position'] for row in cases[case]['samples']]
        corner=[p for p in points if -.250001<=p[0]<=.000001 and -.000001<=p[1]<=.250001]
        analytic['fillet_corner_max_radius_error'][case]=max(abs(math.hypot(p[0]+.25,p[1]-.25)-.25) for p in corner)
    assert analytic['cubic_max_formula_error']<1e-6
    assert analytic['cubic_max_distance_from_start_mid_end_plane']>.09
    assert all(v<1e-6 for v in analytic['quadratic_max_formula_error'].values())
    assert summary['cases']['fillet_limit_off']['backward_vertical_segments']==1
    assert summary['cases']['fillet_limit_on']['backward_vertical_segments']==0
    assert summary['cases']['fillet_limit_on']['zero_length_edges']==1
    assert summary['cases']['fillet_radius_fit']['zero_length_edges']==summary['cases']['fillet_radius_fit']['backward_vertical_segments']==0
    final=read(RESEARCH/'evidence/bends_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['research_names'].values())
    figures={}
    for page in PAGES:
        data=read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in data['images']))
        assert not any(n.endswith('.svg') for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entries[page]={'page':page,'sha256':data['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'07D','reviewed_on':DATE,
            'figure_count':len(data['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in data['headings']],
            'notes':'CURVE_BENDS_READING.md','documentation_scope':'Entire text and all six supplied raster figures inspected.',
            'api_evidence':['evidence/bends_api_5_2_0.json','evidence/bends_probe_5_2_0.json','evidence/bends_summary_5_2_0.json'],
            'render_evidence':'evidence/bends_renders_5_2_0.json',
            'render_validation':'Five Poly fillet count/radius/limit sweep controls; Arc, cubic/quadratic and Bezier-input fillet controls numeric-only.',
            'pending':['Arbitrary/closed/nonplanar/NURBS fillets, per-point fields, degenerate primitives, joining/branch continuity, hollow walls, exact analytic geometry, world transforms, animation and performance.']}
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values())
    ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert ledger['text_read_pages']==166 and ledger['completed_close_reviews']==153
    ledger['batches']['07D']='complete bounded primitive/fillet study: 4 entire articles, 6 rasters, 21 numeric cases, 5 final renders including a smaller-radius seam repair, 2 cards'
    ledger['next_action']='07E: curve joining and handle-control prerequisites for editable multi-segment paths; retain arbitrary branch/join/frame, material/Cloth/library/SVG and production knowledge-service work pending.'
    path=RESEARCH/'evidence/bends_renders_5_2_0.json';manifest=read(path);assert len(manifest['records'])==5
    for item in manifest['records']:
        assert item['parameters']==cases[item['case']]
        image=Path(item['image']);item['image']=image.relative_to(ROOT).as_posix();item['sha256']=sha(image)
    files=['src/vrecon/scene/manual_curve_bends.py','src/vrecon/scene/manual_curves.py','src/vrecon/scene/manual_construction.py',
           'scripts/knowledge/research/checkpoint_bends.py','scripts/knowledge/research/build_bends_metadata.py']
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    manifest.update(observed_on=DATE,source_sha256={p:sha(ROOT/p) for p in files},
        manual_source_sha256={p:entries[p]['sha256'] for p in PAGES},source_figures_reviewed=figures,
        source_figure_occurrences=6,unique_source_figures_reviewed=6,
        comparisons_reviewed={p.name:sha(p) for p in exp.glob('*comparison.png')},
        probe_sha256=sha(RESEARCH/'evidence/bends_probe_5_2_0.json'),api_sha256=sha(RESEARCH/'evidence/bends_api_5_2_0.json'),
        final_state=final,final_render_invocations=5,physical_renderer_invocations_this_batch=5,excluded_initial_render_trials=0,
        execution='Unchanged ResearchScene/CurveScene/curve/node_tree extracted by AST; full new module submitted directly via Blender MCP. Original path remains procedural in temporary scenes; rendered evaluated snapshots.',
        limits=['Selected local-space primitives/right-angle/close-corner fixtures; no arbitrary manufacturing/join/branch/hollow-wall or self-intersection certificate.',
                'Poly input in Bezier mode stayed Poly; genuine Bezier source controls added. Arc resolution differed from source edge-count wording.',
                'Limit Radius removed the backward connector but left one zero-length path edge and visible seam; smaller radius removed selected defects, not a universal safety guarantee.',
                'Fifth render added after unresolved seam was observed; all five final. Arc/Bezier/quadratic cases numeric-only.'])
    assert sum(map(len,figures.values()))==6 and len(manifest['comparisons_reviewed'])==3
    priority={p['page'] for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()] if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items())
    complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        data=manifest if p==path else read(p);records=data.get('records',data.get('renders',[]))
        counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==57
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    assert sum(counts.values())==158 and pngs==164
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='07D',full_text_articles=166,text_and_figures_articles=153,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,
        initial_priority_reading_percent=round(full/len(priority)*100,2),cards=57,
        original_render_records_by_manifest=counts,actual_render_invocations=158,final_display_png_outputs=164,
        physical_renderer_invocations_this_batch=5,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 26 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    write(RESEARCH/'evidence/bends_summary_5_2_0.json',summary)
    manifest['summary_sha256']=sha(RESEARCH/'evidence/bends_summary_5_2_0.json')
    write(RESEARCH/'reading_ledger.json',ledger);write(path,manifest)
    write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    print(json.dumps({'full_text':166,'text_and_figures':153,'priority_text':full,'priority_figures':complete,
        'priority_percent':progress['initial_priority_reading_percent'],'renders':158,'display_pngs':164,'cards':57,
        'analytic_checks':analytic}))


if __name__=='__main__':main()
