"""03E evidence, exact reading coverage and one conditional retrieval card."""
import ast
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE
from build_layout_metadata import validate

PAGES=['modeling/meshes/editing/mesh/bisect.html','modeling/meshes/editing/mesh/delete.html',
 'modeling/meshes/editing/mesh/split.html','modeling/meshes/editing/mesh/separate.html',
 'modeling/meshes/editing/face/triangulate_faces.html','modeling/meshes/editing/mesh/knife_topology_tool.html',
 'modeling/modifiers/generate/triangulate.html']
DATE='2026-12-06'


def near(a,b):
    assert abs(a-b)<1e-5,(a,b)


def main():
    exp=GENERATED/'experiments/cuts_03';ledger=read(RESEARCH/'reading_ledger.json')
    entries={p['page']:p for p in ledger['pages']};prior=exp/'prior_review_records.json'
    if not prior.exists():write(prior,{p:entries[p] for p in PAGES if p in entries})
    assert read(prior)=={}
    probe=read(RESEARCH/'evidence/cuts_probe_5_2_0.json');cases=probe['cases'];assert len(cases)==14
    open_case,cap=cases['bisect_open'],cases['bisect_capped']
    assert open_case['boundary_edges']==4 and open_case['faces']==5
    assert cap['boundary_edges']==cap['nonmanifold_edges']==cap['zero_area_faces']==cap['zero_length_edges']==cap['winding_discontinuities']==0
    assert cap['component_vertex_counts']==[8] and cap['faces']==6 and cap['created_cap_faces']==1
    near(cap['signed_volume'],4);near(open_case['signed_volume'],4)
    assert cap['bounds']==open_case['bounds']==[[-1,-1,-1],[0,1,1]]
    assert cases['bisect_reverse']['bounds']==[[0,-1,-1],[1,1,1]]
    assert cases['bisect_both']['faces']==10 and cases['bisect_both']['component_vertex_counts']==[12]
    near(cases['bisect_both']['signed_volume'],8)
    assert cases['delete_edge']['faces']==0 and cases['dissolve_flat']['face_sizes']==[6]
    near(cases['dissolve_flat']['surface_area'],2)
    assert cases['limited_none']['faces']==1 and len(cases['limited_none']['material_face_counts'])==1
    assert cases['limited_material']['material_face_counts']=={'0':1,'1':1}
    assert cases['limited_crease']['faces']==2
    assert cases['split_edges']['component_vertex_counts']==[4,4] and cases['split_edges']['coincident_vertex_pairs']==2
    near(cases['tri_fixed']['sample_height'][0],.306);near(cases['tri_alternate']['sample_height'][0],.021)
    assert cases['tri_fixed']['bounds']==cases['tri_alternate']['bounds']
    assert cases['modifier_min4']['face_sizes']==[3]*4 and cases['modifier_min5']['face_sizes']==[4]*2
    assert cases['modifier_min4']['source_face_sizes']==cases['modifier_min5']['source_face_sizes']==[4,4]
    separate=read(RESEARCH/'evidence/cuts_separate_5_2_0.json')
    loose,material=separate['cases']['LOOSE'],separate['cases']['MATERIAL']
    assert loose['operator_result']==material['operator_result']==['FINISHED']
    assert loose['selected_faces_before']==material['selected_faces_before']==1
    assert loose['object_count']==loose['unique_mesh_count']==3
    assert material['object_count']==material['unique_mesh_count']==2
    assert [row['geometry']['component_vertex_counts'] for row in loose['objects']]==[[8],[8],[8]]
    assert [row['geometry']['component_vertex_counts'] for row in material['objects']]==[[8,8],[8]]
    for data in [loose,material]:
        for row in data['objects']:
            g=row['geometry'];assert row['mesh_users']==1 and g['boundary_edges']==g['nonmanifold_edges']==0
            assert g['zero_length_edges']==g['zero_area_faces']==g['winding_discontinuities']==0
    summary={'version':probe['version'],'cases':{k:{a:b for a,b in c.items() if a not in ['vertices_coordinates','face_centers_and_normals']} for k,c in cases.items()},
        'ownership':{key:{'objects':data['object_count'],'unique_meshes':data['unique_mesh_count'],
            'components_per_object':[row['geometry']['component_vertex_counts'] for row in data['objects']],
            'material_indices_per_object':[sorted(row['geometry']['material_face_counts']) for row in data['objects']],
            'selected_faces_before':data['selected_faces_before'],'operator_result':data['operator_result']} for key,data in separate['cases'].items()},
        'scope':probe['scope'],'volume_warning':'Open half and capped half both report 4. Scalar volume is not a closure certificate.',
        'render_scope':'Only open/capped bisect controls rendered. Dissolve, triangulation, Split/Separate numeric-only.'}
    write(RESEARCH/'evidence/cuts_summary_5_2_0.json',summary)
    final=read(RESEARCH/'evidence/cuts_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and final['context_mode']=='OBJECT'
    assert not final['objects_in_edit_mode'] and not any(final['research_names'].values())
    hashes,figures={},{}
    for page in PAGES:
        d=read(GENERATED/'pages'/Path(page).with_suffix('.json'));hashes[page]=d['source_sha256'];assert sha(SOURCE/page)==hashes[page]
        names=list(dict.fromkeys(Path(im['src']).name for im in d['images']));assert all(Path(n).suffix in ['.png','.jpg'] for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entries[page]={'page':page,'sha256':hashes[page],'status':'documentation_reviewed','text_read':'entire article',
            'batch':'03E','reviewed_on':DATE,'figure_count':len(d['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],'sections_read':[h['text'] for h in d['headings']],
            'notes':'CUTS_READING.md','documentation_scope':'Entire text and all supplied rasters. Knife interactive behavior and untested delete/simplification/data options remain documentation-only.',
            'api_evidence':['evidence/cuts_api_5_2_0.json','evidence/cuts_probe_5_2_0.json','evidence/cuts_separate_5_2_0.json','evidence/cuts_summary_5_2_0.json'],
            'render_evidence':'evidence/cuts_renders_5_2_0.json','render_validation':'Only simple cube bisect/open versus explicitly capped face.',
            'pending':['Partial selection/transformed cuts/complex caps and UV transfer; Knife/viewport limitations; broad dissolve delimiters/data/quality; selected/shared/rigged/library separation.']}
    assert len({n for v in figures.values() for n in v})==sum(map(len,figures.values()))==31
    path=RESEARCH/'evidence/cuts_renders_5_2_0.json';manifest=read(path);assert len(manifest['records'])==2
    for row in manifest['records']:
        for field in ['vertices','edges','faces','component_vertex_counts','boundary_edges','nonmanifold_edges','bounds']:assert row['parameters'][field]==cases[row['case']][field]
        near(row['parameters']['surface_area'],cases[row['case']]['surface_area'])
        image=Path(row['image']);image=image if image.is_absolute() else ROOT/image
        row['image'],row['sha256']=image.relative_to(ROOT).as_posix(),sha(image)
    files=['src/vrecon/scene/manual_cuts.py','src/vrecon/scene/manual_construction.py','src/vrecon/scene/manual_editmesh.py','scripts/knowledge/research/checkpoint_cuts.py']
    manifest.update(observed_on=DATE,manual_source_sha256=hashes,source_sha256={p:sha(ROOT/p) for p in files},
        source_figures_reviewed=figures,unique_source_figures_reviewed=31,
        source_contact_sheets_reviewed={p.name:sha(p) for p in exp.glob('*.png') if p.stem.rsplit('_',1)[-1].isdigit()},
        comparisons_reviewed={'cuts_comparison.png':sha(exp/'cuts_comparison.png')},
        final_render_invocations=2,physical_renderer_invocations_this_batch=2,excluded_initial_render_trials=0,
        pre_render_probe_error='Separate initial mesh.select_all.poll failed in isolated scene; explicit edit_object override fixed it. Failed fixture cleanup verified.',
        numeric_execution='Fourteen BMesh/evaluated cases first pass; two actual Separate cases after one context correction. No interactive Knife experiment.',
        probe_sha256=sha(RESEARCH/'evidence/cuts_probe_5_2_0.json'),summary_sha256=sha(RESEARCH/'evidence/cuts_summary_5_2_0.json'),
        api_sha256=sha(RESEARCH/'evidence/cuts_api_5_2_0.json'),separate_sha256=sha(RESEARCH/'evidence/cuts_separate_5_2_0.json'),final_state=final,
        execution='Unchanged ResearchScene/metrics extracted by AST; full original source submitted through Blender MCP. Scene/view-layer and Separate edit_object overrides explicit.',
        limits=['Simple full-mesh local-plane cut with rectangular cap; explicit cap material, no UI UV/color transfer claim.',
            'Only two cap appearances rendered. Dissolve/triangulation and actual Separate results are numeric/data evidence.'])
    assert len(manifest['source_contact_sheets_reviewed'])==10
    write(path,manifest)
    base='evidence/cuts_summary_5_2_0.json#/cases/'
    def claim(cid,text,keys,doc=False,visual=False,extra=None):
        return {'id':cid,'statement':text,'documented':doc,'api_checked':True,'numerically_checked':True,'visually_checked':visual,
            'evidence_ref':base+keys[0],'supporting_evidence_refs':[base+k for k in keys[1:]]+(extra or [])}
    claims=[claim('cap-versus-volume','Open/capped cube halves had equal volume scalars but four/zero boundary edges; the inspected cap closed the selected cut.',
        ['bisect_open','bisect_capped'],visual=True,extra=['evidence/cuts_renders_5_2_0.json#/records/0','evidence/cuts_renders_5_2_0.json#/records/1']),
        claim('plane-side-policy','No-clear retained one closed component; reversing normal changed which half Clear Outer retained.', ['bisect_both','bisect_open','bisect_reverse']),
        claim('dissolve-boundaries','Delete removed incident faces; dissolve retained a surface. Material delimiter/angle threshold retained the selected discontinuities.',
            ['delete_edge','dissolve_flat','limited_none','limited_material','limited_crease'],doc=True),
        claim('mesh-versus-object-parts','Split duplicated a seam inside one BMesh; actual Separate Loose made three Objects, Material grouped them into two.',
            ['split_edges'],doc=True,extra=['evidence/cuts_summary_5_2_0.json#/ownership/LOOSE','evidence/cuts_summary_5_2_0.json#/ownership/MATERIAL']),
        claim('triangulation-shape','Fixed/alternate diagonals changed sampled nonplanar height without changing bounds; minimum vertices controlled evaluated quad conversion.',
            ['tri_fixed','tri_alternate','modifier_min4','modifier_min5'])]
    card='cards/cut_solid_part.md'
    meta={'schema_version':'1.0-draft','batch':'03E','status':'local_metadata_only_no_server',
        'coverage':'One new card; 33 of 64 cards normalized across seventeen registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.',
        'entries':[{'id':'cut_solid_part','card':card,'card_sha256':sha(RESEARCH/card),
            'tags':['bisect','cap','clear outer','dissolve','material boundary','separate','triangulation'],
            'japanese_aliases':['切断面をふさぐ','穴が残る','溶解','材質境界','別オブジェクト','三角化'],
            'symptoms':['Cut half is open despite plausible volume','Simplification erases material borders','Disconnected props share one Object','Nonplanar surface changes during cleanup'],
            'target_manual_version':'5.2','tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'14 BMesh/evaluated cases, 2 actual Separate cases; only two cube-cut appearances rendered.',
            'mandatory_conditions':['Explicit local plane/normal/retained side and eligible cap boundaries on coherent source; transformed/partial-selection policies not certified.',
                'Check topology, degeneracy and orientation along with volume; specify simplification delimiters and triangulation method.',
                'Semantic props need Object ownership; Separate by Material can group disconnected parts. UI/BMesh parameters and operator context differ.'],
            'source_sha256':hashes,'detail_notes':'CUTS_READING.md','pitfalls_and_checks':'CUTS_READING.md','claims':claims}]}
    write(RESEARCH/'cuts_recipe_metadata_v1.json',meta)
    write(RESEARCH/'evidence/cuts_metadata_validation_v1.json',validate(meta,expected_records=1))
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values());ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert (ledger['text_read_pages'],ledger['completed_close_reviews'])==(202,188)
    ledger['batches']['03E']='complete bounded cut/dissolve/ownership: 7 entire articles, 31 rasters, 14 BMesh/evaluated + 2 actual Separate cases, 2 final renders, one concise card'
    ledger['next_action']='Broaden mesh subdivision/loop-cut and edge-flow prerequisites. Advanced plane/caps/Knife/simplification/ownership, pending SVG/animation and production retrieval/model evaluation remain open; comparison paused.'
    write(RESEARCH/'reading_ledger.json',ledger)
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        d=read(p);records=d.get('records',d.get('renders',[]));counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    priority={p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items());complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='03E',full_text_articles=202,text_and_figures_articles=188,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(full/len(priority)*100,2),cards=64,
        original_render_records_by_manifest=counts,actual_render_invocations=sum(counts.values()),final_display_png_outputs=pngs,
        physical_renderer_invocations_this_batch=2,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 33 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    assert sum(counts.values())==176 and pngs==182;write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==64 and all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    checks=[]
    for p in RESEARCH.glob('*recipe_metadata_v1.json'):
        d=read(p);checks.append(validate(d,expected_records=len(d['entries'])))
    assert len(checks)==17 and sum(d['metadata_records'] for d in checks)==33
    for p in RESEARCH.rglob('*.json'):read(p)
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    print(json.dumps({'full_text':202,'text_and_figures':188,'priority_text':full,'priority_figures':complete,
        'renders':sum(counts.values()),'pngs':pngs,'cards':64,'registries':len(checks),'metadata_records':33,
        'references':sum(d['claim_references_resolved'] for d in checks)}))


if __name__=='__main__':main()
