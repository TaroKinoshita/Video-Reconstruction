"""One 07F publisher for evidence, ledger and concise retrieval metadata."""
import ast
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE
from build_layout_metadata import validate

DATE='2026-12-06'
PAGES=['modeling/geometry_nodes/point/points_to_curves.html',
 'modeling/geometry_nodes/geometry/operations/sort_elements.html',
 'modeling/geometry_nodes/geometry/sample/sample_index.html',
 'modeling/geometry_nodes/geometry/write/set_position.html',
 'modeling/geometry_nodes/mesh/operations/mesh_to_points.html']


def canonical(case):
    return {str(v['path_ids'][0]):v['sample_ids'] for v in case['splines'].values() if len(v['path_ids'])==1}


def metadata(hashes):
    base='evidence/point_paths_summary_5_2_0.json#/'
    render='evidence/point_paths_renders_5_2_0.json#/records/'
    def claim(cid,text,ref,extra=None,visual=False):
        value={'id':cid,'statement':text,'documented':False,'api_checked':True,
            'numerically_checked':True,'visually_checked':visual,'evidence_ref':base+ref}
        if extra:value['supporting_evidence_refs']=extra
        return value
    entry={'id':'point_groups_to_paths','card':'cards/point_groups_to_paths.md',
        'card_sha256':sha(RESEARCH/'cards/point_groups_to_paths.md'),
        'tags':['points to curves','group id','weight','sort','persistent id','sample index'],
        'japanese_aliases':['点群から曲線','枝が混ざる','並び順','属性がずれる'],
        'symptoms':['Unrelated paths connect','Groups are correct but point order backtracks','Index transfer changes after sorting'],
        'target_manual_version':'5.2','tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
        'mechanism_probe_engine_scope':'15 numeric point-domain controls; three Cycles CPU grouping/order renders. Transfer/position/closure cases numeric-only.',
        'mandatory_conditions':['Point-cloud input, explicit membership and order; spline index is not persistent path identity.',
            'Carry sample IDs/attributes across sorting; Sample Index is not ID lookup. Separate curves are not separate editable Objects.'],
        'source_sha256':hashes,'detail_notes':'POINT_PATH_READING.md','pitfalls_and_checks':'POINT_PATH_READING.md',
        'claims':[claim('group-and-order','Group ID and Weight together produced two intended ordered paths; either missing caused mixed/backtracking paths.',
                'cases/grouped_weighted',extra=[base+'cases/ungrouped',base+'cases/grouped_unsorted',render+'0',render+'1',render+'2'],visual=True),
            claim('stable-path-identity','Input permutation preserved per-path sample sequence but changed output spline numbering.',
                'permutation',extra=[base+'cases/permuted']),
            claim('index-correspondence','Reordered Index sampled against original cloud mismatched five of six IDs; invalid index returned default or clamped endpoint values.', 'transfer'),
            claim('closure-policy','Point-cloud cyclic attribute did not close generated paths; explicit Set Cyclic afterwards closed the selected triangles.',
                'cases/closed_after',extra=[base+'cases/grouped_weighted'])]}
    return {'schema_version':'1.0-draft','batch':'07F','status':'local_metadata_only_no_server',
        'coverage':'One new card; total 29 of 60 cards normalized across thirteen registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.','entries':[entry]}


def main():
    exp=GENERATED/'experiments/point_paths_07';ledger=read(RESEARCH/'reading_ledger.json')
    entries={p['page']:p for p in ledger['pages']};prior=exp/'prior_review_records.json'
    if not prior.exists():write(prior,{p:entries[p] for p in PAGES if p in entries})
    assert read(prior)=={}
    probe=read(RESEARCH/'evidence/point_paths_probe_5_2_0.json');cases=probe['cases'];assert len(cases)==15
    expected={'17':[100,101,102],'-3':[200,201,202]}
    for case in ('grouped_weighted','permuted','sorted_grouped'):assert canonical(cases[case])==expected
    assert canonical(cases['ties'])==canonical(cases['grouped_unsorted'])
    assert canonical(cases['descending'])=={k:list(reversed(v)) for k,v in expected.items()}
    assert len(cases['ungrouped']['splines'])==len(cases['sorted_ungrouped']['splines'])==1
    assert len(next(iter(cases['ungrouped']['splines'].values()))['path_ids'])==2
    assert cases['mesh_direct']['vertex_count']==0
    assert canonical(cases['singleton'])['99']==[900] and cases['singleton']['edge_count']==4
    assert cases['sample_sorted']['index_mismatch_count']==5
    defaults=sorted(set(r['sampled_by_index'] for r in cases['sample_invalid_default']['samples']))
    clamped=sorted(set(r['sampled_by_index'] for r in cases['sample_invalid_clamp']['samples']))
    assert defaults==[0] and clamped==[201]
    original={r['sample_id']:r['position'] for r in cases['grouped_weighted']['samples']}
    for row in cases['set_position']['samples']:
        target=original[row['sample_id']][:];target[2]+=.2
        assert max(abs(a-b) for a,b in zip(row['position'],target))<1e-6
    assert all(not r['probe_cyclic'] for r in cases['grouped_weighted']['samples'])
    assert all(r['probe_cyclic'] for r in cases['closed_after']['samples']) and cases['closed_after']['edge_count']==6
    assert all(abs(r['probe_radius']-r['input_radius'])<1e-8 for r in cases['grouped_weighted']['samples'])
    summary={'version':probe['version'],'cases':{k:{key:row[key] for key in ('vertex_count','edge_count','splines','index_mismatch_count')} for k,row in cases.items()},
        'permutation':{'per_path_ids_equal':canonical(cases['grouped_weighted'])==canonical(cases['permuted']),
            'spline_zero_path_before':cases['grouped_weighted']['splines']['0']['path_ids'],
            'spline_zero_path_after':cases['permuted']['splines']['0']['path_ids']},
        'transfer':{'sorted_index_mismatches':5,'invalid_index':99,'unclamped_values':defaults,'clamped_values':clamped},
        'position_and_radius':{'position_anchor':[0,0,.2],'original_position_as_offset':True,
            'radius_reader_matches_input':True,'input_radii':sorted(set(r['input_radius'] for r in cases['grouped_weighted']['samples']))},
        'scope':probe['scope']}
    final=read(RESEARCH/'evidence/point_paths_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['research_names'].values())
    figures={};hashes={}
    for page in PAGES:
        data=read(GENERATED/'pages'/Path(page).with_suffix('.json'));hashes[page]=data['source_sha256']
        names=list(dict.fromkeys(Path(im['src']).name for im in data['images']));assert not any(n.endswith('.svg') for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entries[page]={'page':page,'sha256':data['source_sha256'],'status':'documentation_reviewed','text_read':'entire article',
            'batch':'07F','reviewed_on':DATE,'figure_count':len(data['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],'sections_read':[h['text'] for h in data['headings']],
            'notes':'POINT_PATH_READING.md','documentation_scope':'Entire text and all seven supplied raster figures inspected.',
            'api_evidence':['evidence/point_paths_api_5_2_0.json','evidence/point_paths_probe_5_2_0.json','evidence/point_paths_summary_5_2_0.json'],
            'render_evidence':'evidence/point_paths_renders_5_2_0.json','render_validation':'Three point-group/order controls only; other cases numeric-only.',
            'pending':['Actual branch/leaf/junction geometry and separate Object extraction; mixed-component/other-domain transfers, sort selections/timing, animation/stable-ID lookup and production path builder.']}
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values())
    ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert ledger['text_read_pages']==179 and ledger['completed_close_reviews']==166
    ledger['batches']['07F']='complete bounded point-path assembly: 5 entire articles/7 rasters, 15 numeric controls, 3 final renders, one concise card; details/pitfalls consolidated'
    ledger['next_action']='Broaden remaining high-priority mesh/material/lighting reading; reserve further curve/branch tests for concrete reconstruction failures. Production retrieval/server/model comparison remain unimplemented/paused as recorded.'
    path=RESEARCH/'evidence/point_paths_renders_5_2_0.json';manifest=read(path);assert len(manifest['records'])==3
    for item in manifest['records']:
        assert item['parameters']==cases[item['case']]
        image=Path(item['image']);image=image if image.is_absolute() else ROOT/image
        item['image']=image.relative_to(ROOT).as_posix();item['sha256']=sha(image)
    files=['src/vrecon/scene/manual_point_paths.py','src/vrecon/scene/manual_construction.py','src/vrecon/scene/manual_curves.py',
           'scripts/knowledge/research/checkpoint_point_paths.py']
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    manifest.update(observed_on=DATE,source_sha256={p:sha(ROOT/p) for p in files},manual_source_sha256=hashes,
        source_figures_reviewed=figures,source_figure_occurrences=7,unique_source_figures_reviewed=7,
        comparisons_reviewed={p.name:sha(p) for p in exp.glob('*comparison.png')},
        probe_sha256=sha(RESEARCH/'evidence/point_paths_probe_5_2_0.json'),api_sha256=sha(RESEARCH/'evidence/point_paths_api_5_2_0.json'),
        final_state=final,final_render_invocations=3,physical_renderer_invocations_this_batch=3,excluded_initial_render_trials=0,
        execution='Unchanged ResearchScene/node_tree helpers extracted by AST; full source submitted through Blender MCP. Point source remains procedural; renders use evaluated Mesh copies.',
        limits=['Six source points/two paths and selected variants; no botanical leaf/junction, general stable-ID lookup or independent Object extraction.',
                'Three group/order renders only. Sort/domain/index-clamp/position/closure/radius controls numeric-only. No failures or excluded renders.'])
    assert sum(map(len,figures.values()))==7 and len(manifest['comparisons_reviewed'])==1
    write(RESEARCH/'evidence/point_paths_summary_5_2_0.json',summary)
    meta=metadata(hashes);validation=validate(meta,expected_records=1)
    write(RESEARCH/'point_paths_recipe_metadata_v1.json',meta)
    write(RESEARCH/'evidence/point_paths_metadata_validation_v1.json',validation)
    manifest['summary_sha256']=sha(RESEARCH/'evidence/point_paths_summary_5_2_0.json')
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        data=manifest if p==path else read(p);records=data.get('records',data.get('renders',[]))
        counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==60
    assert all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    assert sum(counts.values())==165 and pngs==171
    priority={p['page'] for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()] if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items())
    complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='07F',full_text_articles=179,text_and_figures_articles=166,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,
        initial_priority_reading_percent=round(full/len(priority)*100,2),cards=60,
        original_render_records_by_manifest=counts,actual_render_invocations=165,final_display_png_outputs=171,
        physical_renderer_invocations_this_batch=3,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 29 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    write(RESEARCH/'reading_ledger.json',ledger);write(path,manifest);write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    print(json.dumps({'full_text':179,'text_and_figures':166,'priority_text':full,'priority_figures':complete,
        'priority_percent':progress['initial_priority_reading_percent'],'renders':165,'display_pngs':171,'cards':60,
        'new_metadata':validation}))


if __name__=='__main__':main()
