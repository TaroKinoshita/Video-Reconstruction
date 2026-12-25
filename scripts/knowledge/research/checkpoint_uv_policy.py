"""04E scoped UV evidence, reading and conditional retrieval metadata."""
import ast
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE
from build_layout_metadata import validate

PAGES=['modeling/meshes/uv/unwrapping/seams.html','modeling/meshes/uv/unwrapping/introduction.html',
 'modeling/meshes/uv/workflows/layout.html','modeling/meshes/uv/applying_image.html',
 'modeling/meshes/editing/uv.html','modeling/modifiers/modify/uv_project.html','modeling/modifiers/modify/uv_warp.html']
DATE='2026-12-06'


def near(a,b):
    assert abs(a-b)<1e-5,(a,b)


def main():
    exp=GENERATED/'experiments/uv_04';ledger=read(RESEARCH/'reading_ledger.json')
    entries={p['page']:p for p in ledger['pages']};prior=exp/'prior_review_records.json'
    if not prior.exists():write(prior,{p:entries[p] for p in PAGES if p in entries})
    assert read(prior)=={}
    probe=read(RESEARCH/'evidence/uv_policy_probe_5_2_0.json');cases=probe['cases'];assert len(cases)==12
    assert probe['creation_control']['uv_layers_before_creation']==0
    assert probe['creation_control']['default_initialized_uvs']==[[0,0],[1,0],[1,1]]
    tri=cases['triangle_ngon']['source'];assert tri['face_corner_counts']==[3,5] and tri['uv_layers']['SquareUV']['corners']==8
    split=cases['split_uv']['source'];assert split['vertices']==6 and split['uv_layers']['SquareUV']['corners']==8
    assert max(split['uv_layers']['SquareUV']['uv_versions_per_vertex'].values())==2
    assert cases['marked_seam']['settings']['uv_unchanged_after_seam_mark']
    assert cases['marked_seam']['source']['uv_layers']==split['uv_layers']
    for key in ['subdivide','inset_interpolate','inset_no_interpolate']:
        near(cases[key]['settings']['max_affine_uv_error'],0);near(cases[key]['settings']['max_affine_point_field_error'],0)
    for key,offset in [('warp_offset',.25),('warp_identity',0),('warp_controller',-1)]:
        c=cases[key];near(c['settings']['evaluated_uv_error_against_expected_offset'],0)
        before=c['source']['uv_layers']['SquareUV']['values'];after=c['evaluated']['uv_layers']['SquareUV']['values']
        for a,b in zip(before,after):near(b[0]-a[0],offset);near(b[1],a[1])
        assert c['source']['bounds']==c['evaluated']['bounds'] and c['source']['vertices']==c['evaluated']['vertices']
    initial=read(RESEARCH/'evidence/uv_policy_initial_probe_5_2_0.json')
    near(initial['cases']['warp_controller']['settings']['evaluated_uv_error_against_expected_offset'],2)
    for key in ['zero_uv','map_square','map_metric']:
        c=cases[key]['source'];assert c['active_uv']==c['active_render_uv']=='SquareUV'
        assert c['uv_layers']['MetricUV']['bounds']==[[0,0],[2,1]]
    assert cases['zero_uv']['source']['uv_layers']['SquareUV']['bounds']==[[0,0],[0,0]]
    unwrap=read(RESEARCH/'evidence/uv_policy_unwrap_5_2_0.json')
    assert unwrap['operator_result']==['FINISHED'] and unwrap['initial_uv_layers']==0 and unwrap['preserved_other_map']
    assert unwrap['before']['active_uv']==unwrap['after']['active_uv']=='TargetUV'
    assert unwrap['before']['active_render_uv']==unwrap['after']['active_render_uv']=='PreserveUV'
    assert unwrap['before']['uv_layers']['TargetUV']!=unwrap['after']['uv_layers']['TargetUV']
    assert len(unwrap['face_uv_areas'])==6 and min(unwrap['face_uv_areas'])>.08
    assert unwrap['before']['vertices']==unwrap['after']['vertices']==8 and unwrap['after']['boundary_edges']==unwrap['after']['nonmanifold_edges']==0
    for field in ['vertices','edges','faces','component_vertex_counts','bounds','signed_volume']:
        assert unwrap['before'][field]==unwrap['after'][field]
    pixels=read(RESEARCH/'evidence/uv_policy_checker_pixels_5_2_0.json')
    assert not pixels['zero_uv']['horizontal_transition_pixels'] and not pixels['zero_uv']['vertical_transition_pixels']
    near(pixels['map_square']['cell_aspect_ratio'],2);near(pixels['map_metric']['cell_aspect_ratio'],1)
    summary={'version':probe['version'],'cases':{key:{stage:({**data,'uv_layers':{name:{k:v for k,v in layer.items() if k!='values'} for name,layer in data['uv_layers'].items()}} if stage in ['source','evaluated'] else data) for stage,data in row.items()} for key,row in cases.items()},
        'creation_control':probe['creation_control'],
        'unwrap':{'operator_result':unwrap['operator_result'],'initial_uv_layers':unwrap['initial_uv_layers'],'face_uv_areas':unwrap['face_uv_areas'],
            'preserved_other_map':unwrap['preserved_other_map'],'active_uv':unwrap['after']['active_uv'],'active_render_uv':unwrap['after']['active_render_uv'],
            'geometry_unchanged':True,'target_map_changed':True},
        'scope':probe['scope'],'initial_sign_assumption':'Initial inferred controller U+1 was wrong; measured To X+1 gives UV U-1 in the selected setup. Initial record retained.',
        'render_scope':'Three named-map Image Texture checker views on an open orthographic panel only.'}
    write(RESEARCH/'evidence/uv_policy_summary_5_2_0.json',summary)
    final=read(RESEARCH/'evidence/uv_policy_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and final['context_mode']=='OBJECT' and not any(final['research_names'].values())
    hashes,figures={},{}
    for page in PAGES:
        d=read(GENERATED/'pages'/Path(page).with_suffix('.json'));hashes[page]=d['source_sha256'];assert sha(SOURCE/page)==hashes[page]
        names=list(dict.fromkeys(Path(im['src']).name for im in d['images']));assert all(Path(n).suffix in ['.png','.jpg'] for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entries[page]={'page':page,'sha256':hashes[page],'status':'documentation_reviewed','text_read':'entire article',
            'batch':'04E','reviewed_on':DATE,'figure_count':len(d['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],'sections_read':[h['text'] for h in d['headings']],
            'notes':'UV_POLICY_READING.md','documentation_scope':'Entire text/all supplied rasters; long UV Operators read in two successive ranges. Projection/SLIM/transfer and broad UV Editing not executed/read as full separate articles.',
            'api_evidence':['evidence/uv_policy_api_5_2_0.json','evidence/uv_policy_probe_5_2_0.json','evidence/uv_policy_unwrap_5_2_0.json','evidence/uv_policy_summary_5_2_0.json'],
            'render_evidence':'evidence/uv_policy_renders_5_2_0.json','render_validation':'Three generated-checker Image Texture/named-map views; unwrap/interpolation/warp numeric-only.',
            'pending':['Complex packing/overlap/aspect/SLIM, UV Project, non-affine/categorical field propagation, general topology transfer and UV Editing page.']}
    assert len({n for v in figures.values() for n in v})==sum(map(len,figures.values()))==18
    path=RESEARCH/'evidence/uv_policy_renders_5_2_0.json';manifest=read(path);assert len(manifest['records'])==3
    for row in manifest['records']:
        assert row['parameters']==cases[row['case']]['source'] and row['settings']==cases[row['case']]['settings']
        assert row['shader_binding']['uv_map']==row['settings']['selected_shader_uv'] and row['shader_binding']['active_render_uv']=='SquareUV'
        image=Path(row['image']);image=image if image.is_absolute() else ROOT/image
        row['image'],row['sha256']=image.relative_to(ROOT).as_posix(),sha(image)
    files=['src/vrecon/scene/manual_uv_policy.py','src/vrecon/scene/manual_construction.py','src/vrecon/scene/manual_cloth.py','src/vrecon/scene/manual_editmesh.py','scripts/knowledge/research/checkpoint_uv_policy.py']
    manifest.update(observed_on=DATE,manual_source_sha256=hashes,source_sha256={p:sha(ROOT/p) for p in files},
        source_figures_reviewed=figures,unique_source_figures_reviewed=18,
        source_contact_sheets_reviewed={p.name:sha(p) for p in exp.glob('*.png') if p.stem.rsplit('_',1)[-1].isdigit()},
        comparisons_reviewed={'uv_policy_comparison.png':sha(exp/'uv_policy_comparison.png')},
        final_render_invocations=3,physical_renderer_invocations_this_batch=3,excluded_initial_render_trials=0,
        numeric_execution='Two 12-control local passes; final adds POINT field and corrects inferred controller sign. One actual Conformal Unwrap. No failed calls.',
        probe_sha256=sha(RESEARCH/'evidence/uv_policy_probe_5_2_0.json'),summary_sha256=sha(RESEARCH/'evidence/uv_policy_summary_5_2_0.json'),
        api_sha256=sha(RESEARCH/'evidence/uv_policy_api_5_2_0.json'),unwrap_sha256=sha(RESEARCH/'evidence/uv_policy_unwrap_5_2_0.json'),
        initial_probe_sha256=sha(RESEARCH/'evidence/uv_policy_initial_probe_5_2_0.json'),checker_pixels_sha256=sha(RESEARCH/'evidence/uv_policy_checker_pixels_5_2_0.json'),final_state=final,
        execution='Unchanged ResearchScene/ImageScene/metrics extracted by AST; full original source via Blender MCP. Explicit render scene/view-layer and unwrap edit_object context.',
        limits=['Generated original checker image on open 2x1 panel, not a closed reconstructed prop or calibrated material.',
            'Warp/unwrap/interpolation data-only; no generic overlap/distortion or categorical/UV transfer guarantee. UV Project source-only; no download or film projection.'])
    assert len(manifest['source_contact_sheets_reviewed'])==8;write(path,manifest)
    base='evidence/uv_policy_summary_5_2_0.json#/cases/'
    render='evidence/uv_policy_renders_5_2_0.json#/records/'
    def claim(cid,text,keys,visual=False,extra=None):
        return {'id':cid,'statement':text,'documented':False,'api_checked':True,'numerically_checked':True,'visually_checked':visual,
            'evidence_ref':base+keys[0],'supporting_evidence_refs':[base+k for k in keys[1:]]+(extra or [])}
    claims=[claim('corner-storage','Triangle/pentagon UV counts were 3/5; shared vertices carried multiple UV coordinates in CORNER storage.',
        ['triangle_ngon','split_uv'],extra=['evidence/uv_policy_api_5_2_0.json#/uv_layer_instance/layer_domain']),
        claim('seams-and-map-target','Seam marking retained UV values; actual Conformal Unwrap changed editor-active TargetUV and preserved render-active PreserveUV.',
            ['marked_seam'],extra=['evidence/uv_policy_summary_5_2_0.json#/unwrap']),
        claim('binding-scale','Named-map binding produced collapsed, stretched or square checker cells on the same panel despite identical active-render map choice.',
            ['zero_uv','map_square','map_metric'],visual=True,extra=[render+str(i) for i in range(3)]+[
                'evidence/uv_policy_checker_pixels_5_2_0.json#/map_square','evidence/uv_policy_checker_pixels_5_2_0.json#/map_metric']),
        claim('affine-propagation','Selected Subdivide/Inset controls retained affine UV and POINT float fields; Inset True/False did not differ in this test.',
            ['subdivide','inset_interpolate','inset_no_interpolate']),
        claim('warp-conventions','Direct offset U+.25, identity controllers and To X+1 yielding UV U-1 had distinct evaluated/source behavior.',
            ['warp_offset','warp_identity','warp_controller'])]
    card='cards/uv_mapped_surface.md'
    meta={'schema_version':'1.0-draft','batch':'04E','status':'local_metadata_only_no_server',
        'coverage':'One new card; 36 of 67 cards normalized across twenty registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.',
        'entries':[{'id':'uv_mapped_surface','card':card,'card_sha256':sha(RESEARCH/card),
            'tags':['UV','seam','corner domain','named map','texture stretch','UV warp','interpolation'],
            'japanese_aliases':['模様が伸びる','UVマップ','シーム','別マップを使う','UVが変わる','属性補間'],
            'symptoms':['UV map exists but texture is uniform','Checker is stretched','Wrong UV map sampled','Controller UV movement has opposite sign','Editing may alter UV data'],
            'target_manual_version':'5.2','tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'12 local data/edit/modifier controls + actual Conformal Unwrap; three named-map Image Texture checker renders only.',
            'mandatory_conditions':['Explicit CORNER UV map identity and shader/modifier target; editor-active, render-active and named bindings are distinct.',
                'Define reference scale/image aspect/repeat versus atlas and image-role policy; diagnostic Non-Color is not a base-color preset. A layer or seam flag alone does not establish a correct layout.',
                'Recheck necessary fields/maps after edits. Affine-field preservation and simple controller signs do not certify arbitrary transfer, IDs, topology or transforms.'],
            'source_sha256':hashes,'detail_notes':'UV_POLICY_READING.md','pitfalls_and_checks':'UV_POLICY_READING.md','claims':claims}]}
    write(RESEARCH/'uv_policy_recipe_metadata_v1.json',meta)
    write(RESEARCH/'evidence/uv_policy_metadata_validation_v1.json',validate(meta,expected_records=1))
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values());ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert (ledger['text_read_pages'],ledger['completed_close_reviews'])==(220,206)
    ledger['batches']['04E']='complete bounded UV study: 7 entire articles, 18 figures, 12 local controls + actual Unwrap, 3 final renders, one concise card; legacy wording and inferred sign scoped explicitly'
    ledger['next_action']='Read UV packing/editing in tracked bounded sections and topology-correspondence transfer prerequisites. General unwrap/transfer/search implementation and model evaluation remain pending; comparison paused.'
    write(RESEARCH/'reading_ledger.json',ledger)
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        d=read(p);records=d.get('records',d.get('renders',[]));counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    priority={p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items());complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='04E',full_text_articles=220,text_and_figures_articles=206,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(full/len(priority)*100,2),cards=67,
        original_render_records_by_manifest=counts,actual_render_invocations=sum(counts.values()),final_display_png_outputs=pngs,
        physical_renderer_invocations_this_batch=3,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/application checklist and static contract plus 36 local card metadata records; no knowledge server, retrieval ranking/provider integration or model evaluation.')
    assert sum(counts.values())==189 and pngs==195;write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==67 and all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    checks=[]
    for p in RESEARCH.glob('*recipe_metadata_v1.json'):
        d=read(p);checks.append(validate(d,expected_records=len(d['entries'])))
    assert len(checks)==20 and sum(d['metadata_records'] for d in checks)==36
    for p in RESEARCH.rglob('*.json'):read(p)
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    print(json.dumps({'full_text':220,'text_and_figures':206,'priority_text':full,'priority_figures':complete,
        'renders':sum(counts.values()),'pngs':pngs,'cards':67,'registries':len(checks),'metadata_records':36,
        'references':sum(d['claim_references_resolved'] for d in checks)}))


if __name__=='__main__':main()
