"""Persist 07B source reading, numeric frame checks and inspected render evidence."""
import ast
import json
import math
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE='2026-12-06'
PAGES=['modeling/geometry_nodes/curve/operations/resample_curve.html',
 'modeling/geometry_nodes/curve/operations/curve_to_points.html',
 'modeling/geometry_nodes/curve/read/curve_tangent.html',
 'modeling/geometry_nodes/curve/write/set_curve_normal.html',
 'modeling/geometry_nodes/curve/write/set_curve_tilt.html',
 'modeling/geometry_nodes/curve/write/set_spline_resolution.html',
 'modeling/geometry_nodes/geometry/read/normal.html',
 'modeling/geometry_nodes/curve/read/spline_parameter.html']


def distance(a,b):return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
def dot(a,b):return sum(x*y for x,y in zip(a,b))


def main():
    exp=GENERATED/'experiments/frames_07'
    ledger=read(RESEARCH/'reading_ledger.json');entries={p['page']:p for p in ledger['pages']}
    prior_path=exp/'prior_review_records.json'
    if not prior_path.exists():write(prior_path,{p:entries[p] for p in PAGES if p in entries})
    assert read(prior_path)=={}
    probe=read(RESEARCH/'evidence/frames_probe_5_2_0.json');cases=probe['cases'];assert len(cases)==14
    assert cases['line_count']['metrics']['sample_count']==7
    assert cases['line_length']['metrics']['sample_count']==4
    assert abs(cases['line_length']['metrics']['minimum_chord']-.4)<1e-6
    assert cases['bezier_eval_low']['metrics']['sample_count']==7 and cases['bezier_eval_high']['metrics']['sample_count']==97
    assert probe['low_high_count_max_position_difference']>.03
    assert probe['resampled_direct_count_max_position_difference']==0
    for case,data in cases.items():
        m=data['metrics'];assert m['instance_count']==m['sample_count']
        assert m['max_tangent_norm_error']<1e-6 and m['max_normal_norm_error']<1e-6
        assert m['max_abs_tangent_normal_dot']<3e-4
        assert all(row['instance_match_error']<1e-6 for row in data['samples'])
        if case!='frames_unaligned':
            assert m['minimum_z_axis_tangent_dot']>.999999 and m['minimum_x_axis_normal_dot']>.999999
    assert cases['frames_unaligned']['metrics']['minimum_z_axis_tangent_dot']<.4
    base=cases['frames_minimum']['samples'];tilt=cases['frames_tilt']['samples'];zup=cases['frames_zup']['samples']
    capture=cases['bezier_capture_control']['samples']
    summary={'version':probe['version'],'cases':{k:{'metrics':{key:v for key,v in row['metrics'].items() if key!='chord_lengths'},'settings':row['settings']} for k,row in cases.items()},
        'sampling':{'line_evaluated_control_factors':[row['control_factor'] for row in cases['line_evaluated']['samples']],
            'line_count_x_positions':[row['position'][0] for row in cases['line_count']['samples']],
            'line_length_requested':.35,'line_length_actual_chords':cases['line_length']['metrics']['chord_lengths'],
            'low_high_count_max_position_difference':probe['low_high_count_max_position_difference'],
            'resampled_direct_count_max_position_difference':probe['resampled_direct_count_max_position_difference']},
        'control_tangent_capture':{'max_vector_difference':max(distance(row['sample_tangent'],row['captured_control_tangent']) for row in capture),
            'minimum_stored_vector_norm':min(math.sqrt(dot(row['captured_control_tangent'],row['captured_control_tangent'])) for row in capture)},
        'tilt_comparison':{'max_position_difference':max(distance(a['position'],b['position']) for a,b in zip(base,tilt)),
            'max_tangent_difference':max(distance(a['sample_tangent'],b['sample_tangent']) for a,b in zip(base,tilt)),
            'max_abs_before_after_normal_dot':max(abs(dot(a['sample_normal'],b['sample_normal'])) for a,b in zip(base,tilt))},
        'normal_mode_comparison':{'max_position_difference':max(distance(a['position'],b['position']) for a,b in zip(base,zup)),
            'minimum_before_after_normal_dot':min(dot(a['sample_normal'],b['sample_normal']) for a,b in zip(base,zup))},
        'scope':'Compact derived values; raw samples/axes/links on demand in frames_probe_5_2_0.json. Not exact analytic arc-length or universal no-flip verification.'}
    assert summary['tilt_comparison']['max_position_difference']==summary['tilt_comparison']['max_tangent_difference']==0
    assert summary['tilt_comparison']['max_abs_before_after_normal_dot']<3e-4
    assert summary['control_tangent_capture']['max_vector_difference']>.3
    final=read(RESEARCH/'evidence/frames_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['research_names'].values())
    figures={}
    for page in PAGES:
        data=read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in data['images']))
        assert not any(n.endswith('.svg') for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entries[page]={'page':page,'sha256':data['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'07B','reviewed_on':DATE,
            'figure_count':len(data['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in data['headings']],
            'notes':'CURVE_FRAMES_READING.md','documentation_scope':'Entire text and all nine supplied raster figures inspected.',
            'api_evidence':['evidence/frames_api_5_2_0.json','evidence/frames_probe_5_2_0.json','evidence/frames_summary_5_2_0.json'],
            'render_evidence':'evidence/frames_renders_5_2_0.json',
            'render_validation':'Four 3D-path instance frame controls rendered. Sampling/count/field-capture/Free-normal cases numeric-only.',
            'pending':['Exact Trim-based intervals, cyclic/multi-spline/zero-length/vertical/cusp/animated cases; Free-normal transform ordering, performance and botanical/branch geometry.']}
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values())
    ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert ledger['text_read_pages']==155 and ledger['completed_close_reviews']==142
    ledger['batches']['07B']='complete bounded curve sampling/frame study: 8 new entire articles, 9 rasters, 14 numeric cases, 4 final renders, 2 cards; exact/cyclic/branch/animated/general frames pending'
    ledger['next_action']='07C: Trim/Reverse/length and endpoint/seam prerequisites for exact-interval reuse; retain arbitrary branch/join/frame, materials/Cloth/libraries/SVG tasks pending.'
    path=RESEARCH/'evidence/frames_renders_5_2_0.json';manifest=read(path);assert len(manifest['records'])==4
    for item in manifest['records']:
        assert item['parameters']['settings']==cases[item['case']]['settings']
        assert item['parameters']['metrics']==cases[item['case']]['metrics']
        image=Path(item['image']);item['image']=image.relative_to(ROOT).as_posix();item['sha256']=sha(image)
    files=['src/vrecon/scene/manual_curve_frames.py','src/vrecon/scene/manual_curves.py','src/vrecon/scene/manual_construction.py',
           'scripts/knowledge/research/checkpoint_frames.py','scripts/knowledge/research/build_frames_metadata.py']
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    manifest.update(observed_on=DATE,source_sha256={p:sha(ROOT/p) for p in files},
        manual_source_sha256={p:entries[p]['sha256'] for p in PAGES},source_figures_reviewed=figures,
        source_figure_occurrences=9,unique_source_figures_reviewed=9,
        comparisons_reviewed={p.name:sha(p) for p in exp.glob('*comparison.png')},
        probe_sha256=sha(RESEARCH/'evidence/frames_probe_5_2_0.json'),api_sha256=sha(RESEARCH/'evidence/frames_api_5_2_0.json'),
        final_state=final,final_render_invocations=4,physical_renderer_invocations_this_batch=4,excluded_initial_render_trials=0,
        execution='Unchanged ResearchScene/CurveScene/curve/node_tree helpers extracted by AST; full new module submitted directly to Blender MCP; explicit test-scene dependency graph context.',
        limits=['One irregular straight POLY line and one open AUTO Bezier 3D path; Free uses a planar variant. No exact analytic arc-length certificate.',
                'Four live GN-instance frame renders, with separate native path guide. No botanical leaf/branch, fitting collision or performance validation.',
                'Dynamic Menu spelling exploration and one missing-Count-socket setup failure retained; no discarded initial render.'])
    assert sum(map(len,figures.values()))==9 and len(manifest['comparisons_reviewed'])==3
    priority={p['page'] for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()] if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items())
    complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        data=manifest if p==path else read(p);records=data.get('records',data.get('renders',[]))
        counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==53
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    assert sum(counts.values())==149 and pngs==155
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='07B',full_text_articles=155,text_and_figures_articles=142,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,
        initial_priority_reading_percent=round(full/len(priority)*100,2),cards=53,
        original_render_records_by_manifest=counts,actual_render_invocations=149,final_display_png_outputs=155,
        physical_renderer_invocations_this_batch=4,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 22 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    write(RESEARCH/'evidence/frames_summary_5_2_0.json',summary)
    manifest['summary_sha256']=sha(RESEARCH/'evidence/frames_summary_5_2_0.json')
    write(RESEARCH/'reading_ledger.json',ledger);write(path,manifest)
    write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    print(json.dumps({'full_text':155,'text_and_figures':142,'priority_text':full,'priority_figures':complete,
        'priority_percent':progress['initial_priority_reading_percent'],'renders':149,'display_pngs':155,'cards':53}))


if __name__=='__main__':main()
