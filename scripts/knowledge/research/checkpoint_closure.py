"""One 03D checkpoint: scoped geometry evidence, preserved reading, short retrieval."""
import ast
import json
import math
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE
from build_layout_metadata import validate

PAGES=['modeling/meshes/editing/face/fill.html','modeling/meshes/editing/face/grid_fill.html',
 'modeling/meshes/editing/edge/bridge_edge_loops.html','modeling/meshes/editing/mesh/merge.html',
 'modeling/meshes/editing/vertex/make_face_edge.html','modeling/modifiers/generate/weld.html']
DATE='2026-12-06'


def near(a,b):
    assert abs(a-b)<1e-5,(a,b)


def main():
    exp=GENERATED/'experiments/closure_03';ledger=read(RESEARCH/'reading_ledger.json')
    entries={p['page']:p for p in ledger['pages']};prior=exp/'prior_review_records.json'
    if not prior.exists():write(prior,{p:entries[p] for p in PAGES if p in entries})
    previous=read(prior);assert len(previous)==2 and all(p['batch']=='08C' for p in previous.values())
    probe=read(RESEARCH/'evidence/closure_probe_5_2_0.json');cases=probe['cases'];assert len(cases)==18
    good,bad=cases['annulus_triangles'],cases['annulus_context']
    near(good['surface_area'],2.56);near(bad['surface_area'],5.44)
    assert good['vertical_ray_hits']=={'center':0,'frame':1} and bad['vertical_ray_hits']=={'center':2,'frame':1}
    assert good['face_sizes']==[3]*8 and bad['component_vertex_counts']==[4,4]
    assert cases['grid_chains']['faces']==cases['grid_closed_loop']['faces']==0
    assert cases['grid_connected_chains']['face_sizes']==[4]*3;near(cases['grid_connected_chains']['surface_area'],3)
    opened,capped=cases['bridge_open'],cases['bridge_capped']
    assert opened['boundary_edges']==16 and opened['faces']==8
    assert capped['boundary_edges']==capped['nonmanifold_edges']==capped['zero_length_edges']==capped['zero_area_faces']==0
    assert capped['component_vertex_counts']==[16] and capped['faces']==10
    near(capped['signed_volume'],4*.75**2*math.sin(math.pi/4)*1.5)
    assert cases['bridge_uneven']['face_sizes']==[3]*14 and cases['bridge_twist']['boundary_edges']==16
    for key,z in [('bridge_merge_zero',-.75),('bridge_merge_half',0)]:
        c=cases[key];assert c['vertices']==c['edges']==8 and c['faces']==0;near(c['bounds'][0][2],z);near(c['bounds'][1][2],z)
    for key,x,value in [('weld_keep',.08,8),('weld_centroid',.06,13),('weld_average',.08,13)]:
        c=cases[key];assert c['vertices']==1;near(c['vertices_coordinates'][0][0],x);near(c['probe_values'][0],value)
    for key,n,components in [('distance_small',8,[4,4]),('distance_seam',6,[6]),('modifier_all',6,[6]),('modifier_connected',8,[4,4])]:
        c=cases[key];assert c['vertices']==n and c['component_vertex_counts']==components
    assert cases['modifier_all']['source_vertices']==cases['modifier_connected']['source_vertices']==8
    lifetime=read(RESEARCH/'evidence/closure_layer_lifetime_5_2_0.json')
    assert lifetime=={'before_layer_old_reference_valid':True,'after_layer_old_reference_valid':False,'fresh_reference_valid':True,'vertex_count':1}
    summary={'version':probe['version'],'cases':{k:{a:b for a,b in c.items() if a not in ['vertices_coordinates','face_centers_and_normals']} for k,c in cases.items()},
        'lifetime':lifetime,'scope':probe['scope'],
        'limits':'Only simple planar holes/rings/seams. Signed volume of open/wire cases is not physical volume. No generic repair or model-quality claim.'}
    write(RESEARCH/'evidence/closure_summary_5_2_0.json',summary)
    final=read(RESEARCH/'evidence/closure_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['research_names'].values())
    hashes,figures={},{}
    for page in PAGES:
        d=read(GENERATED/'pages'/Path(page).with_suffix('.json'));hashes[page]=d['source_sha256'];assert sha(SOURCE/page)==hashes[page]
        names=list(dict.fromkeys(Path(im['src']).name for im in d['images']));assert all(n.endswith('.png') for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entries[page]={'page':page,'sha256':hashes[page],'status':'documentation_reviewed','text_read':'entire article',
            'batch':'03D','reviewed_on':DATE,'figure_count':len(d['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],'sections_read':[h['text'] for h in d['headings']],
            'notes':'CLOSURE_READING.md','documentation_scope':'Entire text and all supplied static figures; UI-only selection/interpolation/data options not executed.',
            'api_evidence':['evidence/closure_api_5_2_0.json','evidence/closure_probe_5_2_0.json','evidence/closure_summary_5_2_0.json','evidence/closure_layer_lifetime_5_2_0.json'],
            'render_evidence':'evidence/closure_renders_5_2_0.json','render_validation':'Only annular fill/covered opening and capped bridge appearances; other controls numeric-only.',
            'pending':['Arbitrary/nonplanar/touching outlines, crossing loops, UI-specific cuts/span/interpolation, UV/custom normals, transformed weld tolerances and hollow construction.']}
        if page in previous:entries[page]['prior_review']=previous[page]
    assert len({n for v in figures.values() for n in v})==sum(map(len,figures.values()))==36
    path=RESEARCH/'evidence/closure_renders_5_2_0.json';manifest=read(path);assert len(manifest['records'])==3
    for row in manifest['records']:
        for field in ['vertices','edges','faces','component_vertex_counts','boundary_edges','nonmanifold_edges','vertical_ray_hits']:assert row['parameters'][field]==cases[row['case']][field]
        near(row['parameters']['surface_area'],cases[row['case']]['surface_area'])
        image=Path(row['image']);image=image if image.is_absolute() else ROOT/image
        row['image'],row['sha256']=image.relative_to(ROOT).as_posix(),sha(image)
    files=['src/vrecon/scene/manual_closure.py','src/vrecon/scene/manual_construction.py','src/vrecon/scene/manual_editmesh.py','scripts/knowledge/research/checkpoint_closure.py']
    manifest.update(observed_on=DATE,manual_source_sha256=hashes,source_sha256={p:sha(ROOT/p) for p in files},
        source_figures_reviewed=figures,unique_source_figures_reviewed=36,
        source_contact_sheets_reviewed={p.name:sha(p) for p in exp.glob('*.png') if p.stem.split('_')[0] in ['fill','grid','bridge','make','weld'] and p.stem.rsplit('_',1)[-1].isdigit()},
        comparisons_reviewed={'closure_comparison.png':sha(exp/'closure_comparison.png')},
        final_render_invocations=3,physical_renderer_invocations_this_batch=3,excluded_initial_render_trials=0,
        pre_render_probe_error='Cached BMVert references invalid after float layer allocation. Layer-first setup fixed three weld controls; isolated lifetime probe confirms reference invalidation.',
        numeric_execution='Initial aggregate aborted; isolation scan identified weld setup. Two complete 18-case passes; last separates attribute-only averaging. One additional lifetime probe.',
        probe_sha256=sha(RESEARCH/'evidence/closure_probe_5_2_0.json'),summary_sha256=sha(RESEARCH/'evidence/closure_summary_5_2_0.json'),
        api_sha256=sha(RESEARCH/'evidence/closure_api_5_2_0.json'),lifetime_sha256=sha(RESEARCH/'evidence/closure_layer_lifetime_5_2_0.json'),final_state=final,
        execution='Unchanged ResearchScene/metrics extracted by AST; full original source submitted through Blender MCP. Explicit scene/view-layer override.',
        limits=['Annular presentations are flat surfaces with intended open boundaries. Wrong contextual fill is an overlapping-face negative control.',
            'Bridge is one simple filled solid, not a hollow tube. Other cases numeric-only.'])
    write(path,manifest)
    base='evidence/closure_summary_5_2_0.json#/cases/'
    def claim(cid,text,keys,doc=False,visual=False,extra=None):
        return {'id':cid,'statement':text,'documented':doc,'api_checked':True,'numerically_checked':True,'visually_checked':visual,
            'evidence_ref':base+keys[0],'supporting_evidence_refs':[base+k for k in keys[1:]]+(extra or [])}
    claims=[claim('opening-policy','Triangle fill retained the selected planar opening; contextual create made overlapping caps.',
        ['annulus_triangles','annulus_context'],doc=True,visual=True,extra=['evidence/closure_renders_5_2_0.json#/records/0','evidence/closure_renders_5_2_0.json#/records/1']),
        claim('grid-input-preparation','Two selected chains needed other connecting edges in this low-level Grid Fill control.', ['grid_chains','grid_connected_chains','grid_closed_loop']),
        claim('bridge-cap-policy','Explicit end caps formed the closed octagonal prism shown in the inspected render; uncapped geometry is supporting numeric evidence.',
            ['bridge_open','bridge_capped'],visual=True,extra=['evidence/closure_renders_5_2_0.json#/records/2']),
        claim('bridge-mode-policy','Merge produced wire rings at the selected factor locations; unequal loops produced triangles.',
            ['bridge_merge_zero','bridge_merge_half','bridge_uneven']),
        claim('weld-position-data','Explicit survivor, centroid and attribute-only averaging had different position/data outcomes.', ['weld_keep','weld_centroid','weld_average']),
        claim('weld-eligibility','Selected distance and modifier All/Connected policies joined or retained the same finite seam differently.', ['distance_small','distance_seam','modifier_all','modifier_connected'])]
    # This is a separate lifetime claim, with no geometry/render inference.
    claims.append({'id':'element-reference-lifetime','statement':'Adding a float vertex layer invalidated the cached BMVert; reacquiring restored a valid reference in the tested sequence.',
        'documented':False,'api_checked':True,'numerically_checked':True,'visually_checked':False,
        'evidence_ref':'evidence/closure_layer_lifetime_5_2_0.json#/after_layer_old_reference_valid'})
    card='cards/loop_connector.md'
    meta={'schema_version':'1.0-draft','batch':'03D','status':'local_metadata_only_no_server',
        'coverage':'One new card; 32 of 63 cards normalized across sixteen registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.',
        'entries':[{'id':'loop_connector','card':card,'card_sha256':sha(RESEARCH/card),
            'tags':['bridge loops','caps','hole','fill','grid fill','weld','merge','attribute policy'],
            'japanese_aliases':['輪郭の接続','ブリッジ','穴が埋まる','頂点結合','属性が変わる','端面'],
            'symptoms':['Bridge still has open ends','Fill covers an intended hole','Welding changes geometry or data','Low-level Grid Fill makes no faces'],
            'target_manual_version':'5.2','tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'18 numeric mesh controls plus reference lifetime; three Cycles CPU appearances. Nonvisual claims are numeric-only.',
            'mandatory_conditions':['Explicit loop correspondence and cap/opening/solid versus hollow policy; inspect face count and topology, not operator success alone.',
                'Only weld declared seams with explicit target/position/attribute policy; semantic identity is not inferred from averaged data.',
                'Respect UI/BMesh parameter/input differences and reacquire element references after custom-data mutations. Distinct props remain separate Objects.'],
            'source_sha256':hashes,'detail_notes':'CLOSURE_READING.md','pitfalls_and_checks':'CLOSURE_READING.md','claims':claims}]}
    write(RESEARCH/'closure_recipe_metadata_v1.json',meta)
    write(RESEARCH/'evidence/closure_metadata_validation_v1.json',validate(meta,expected_records=1))
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values());ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert (ledger['text_read_pages'],ledger['completed_close_reviews'])==(195,181)
    ledger['batches']['03D']='complete bounded fill/bridge/weld: 4 new entire articles + 2 revisits, 36 figures, 18 mesh controls + reference lifetime, 3 final renders, one concise card'
    ledger['next_action']='Broaden cutting/dissolve/topology editing prerequisites. Arbitrary join/repair, UI-specific and UV/normal policies, prior pending animation/SVGs and production knowledge/model evaluation remain open; comparison paused.'
    write(RESEARCH/'reading_ledger.json',ledger)
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        d=read(p);records=d.get('records',d.get('renders',[]));counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    priority={p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items());complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='03D',full_text_articles=195,text_and_figures_articles=181,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(full/len(priority)*100,2),cards=63,
        original_render_records_by_manifest=counts,actual_render_invocations=sum(counts.values()),final_display_png_outputs=pngs,
        physical_renderer_invocations_this_batch=3,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 32 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    assert sum(counts.values())==174 and pngs==180;write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==63 and all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    checks=[]
    for p in RESEARCH.glob('*recipe_metadata_v1.json'):
        d=read(p);checks.append(validate(d,expected_records=len(d['entries'])))
    assert len(checks)==16 and sum(d['metadata_records'] for d in checks)==32
    for p in RESEARCH.rglob('*.json'):read(p)
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    print(json.dumps({'full_text':195,'text_and_figures':181,'priority_text':full,'priority_figures':complete,
        'renders':sum(counts.values()),'pngs':pngs,'cards':63,'registries':len(checks),'metadata_records':32,
        'references':sum(d['claim_references_resolved'] for d in checks)}))


if __name__=='__main__':main()
