"""03F evidence and the separately requested retrieval/application design review."""
import ast
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE
from build_layout_metadata import validate

PAGES=['modeling/meshes/editing/edge/subdivide.html','modeling/meshes/editing/edge/loopcut_slide.html',
 'modeling/meshes/tools/loop.html','modeling/meshes/editing/edge/subdivide_edge_ring.html',
 'modeling/meshes/editing/edge/unsubdivide.html','modeling/meshes/editing/edge/edge_slide.html']
DATE='2026-12-06'


def near(a,b):
    assert abs(a-b)<1e-5,(a,b)


def main():
    exp=GENERATED/'experiments/edgeflow_03';ledger=read(RESEARCH/'reading_ledger.json')
    entries={p['page']:p for p in ledger['pages']};prior=exp/'prior_review_records.json'
    if not prior.exists():write(prior,{p:entries[p] for p in PAGES if p in entries})
    previous=read(prior);assert len(previous)==1 and previous[PAGES[0]]['batch']=='08C'
    probe=read(RESEARCH/'evidence/edgeflow_probe_5_2_0.json');cases=probe['cases'];assert len(cases)==14
    for key,verts,faces in [('quad_default',4,1),('quad_onecut',9,4),('quad_twocuts',16,9),('quad_opposite',8,3),('quad_adjacent',6,2),('ngon_all',12,1)]:
        c=cases[key];assert (c['vertices'],c['faces'])==(verts,faces)
    assert cases['quad_adjacent']['face_sizes']==[3,5] and cases['ngon_all']['face_sizes']==[12]
    for key in ['quad_default','quad_onecut','quad_twocuts','quad_opposite','quad_adjacent']:near(cases[key]['surface_area'],4)
    for key,n,f in [('unsub_once',16,13),('unsub_twice',14,12),('unsub_edited',14,12)]:
        c=cases[key];assert c['before_unsubdivide']=={'vertices':25,'faces':16} and (c['vertices'],c['faces'])==(n,f)
        assert c['face_sizes']==[3,4];near(c['max_z'],0)
    near(cases['unsub_edited']['before_max_z'],.3)
    ring=cases['ring_linear'];assert (ring['vertices'],ring['faces'])==(16,14) and ring['boundary_edges']==ring['nonmanifold_edges']==0;near(ring['signed_volume'],8)
    shapes={name:cases['shape_'+name] for name in ['coarse','uniform','support','simple']}
    for name,row in shapes.items():
        for stage in ['source','evaluated']:
            data=row[stage];assert len(data['component_vertex_counts'])==1
            assert data['boundary_edges']==data['nonmanifold_edges']==data['zero_length_edges']==data['zero_area_faces']==data['winding_discontinuities']==0
        near(row['source']['signed_volume'],8)
    for name in ['uniform','support']:
        assert (shapes[name]['source']['vertices'],shapes[name]['source']['faces'])==(56,54)
        assert (shapes[name]['evaluated']['vertices'],shapes[name]['evaluated']['faces'])==(866,864)
    assert shapes['support']['evaluated']['nearest_to_corner']['distance']<shapes['uniform']['evaluated']['nearest_to_corner']['distance']<shapes['coarse']['evaluated']['nearest_to_corner']['distance']
    assert shapes['support']['evaluated']['signed_volume']>shapes['uniform']['evaluated']['signed_volume']>shapes['coarse']['evaluated']['signed_volume']
    near(shapes['simple']['evaluated']['signed_volume'],8)
    near(shapes['simple']['evaluated']['nearest_to_corner']['distance'],0)
    summary={'version':probe['version'],'cases':{key:({**row,'source':{k:v for k,v in row['source'].items() if k!='source_coordinates'},
        'evaluated':{k:v for k,v in row['evaluated'].items() if k!='source_coordinates'}} if 'evaluated' in row else {k:v for k,v in row.items() if k!='source_coordinates'}) for key,row in cases.items()},
        'scope':probe['scope'],'metric_limit':'Nearest evaluated vertex to (1,1,1) is not a corner radius, maximum surface error or manufacturing tolerance.'}
    write(RESEARCH/'evidence/edgeflow_summary_5_2_0.json',summary)
    final=read(RESEARCH/'evidence/edgeflow_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and final['context_mode']=='OBJECT' and not any(final['research_names'].values())
    hashes,figures={},{};occurrences=0
    for page in PAGES:
        d=read(GENERATED/'pages'/Path(page).with_suffix('.json'));hashes[page]=d['source_sha256'];assert sha(SOURCE/page)==hashes[page]
        names=list(dict.fromkeys(Path(im['src']).name for im in d['images']));assert all(Path(n).suffix=='.png' for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names};occurrences+=len(d['images'])
        entries[page]={'page':page,'sha256':hashes[page],'status':'documentation_reviewed','text_read':'entire article',
            'batch':'03F','reviewed_on':DATE,'figure_count':len(d['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],'sections_read':[h['text'] for h in d['headings']],
            'notes':'EDGEFLOW_READING.md','documentation_scope':'Entire text and all supplied rasters; modal loop/slide and advanced interpolation/data features documentation/API-only.',
            'api_evidence':['evidence/edgeflow_api_5_2_0.json','evidence/edgeflow_probe_5_2_0.json','evidence/edgeflow_summary_5_2_0.json'],
            'render_evidence':'evidence/edgeflow_renders_5_2_0.json','render_validation':'Only directly constructed coarse/uniform/support closed grids with fixed Catmull-Clark.',
            'pending':['Interactive loop routing/poles and slide/UV/mirror/clamp; curved ring/smoothing/fractal variants; arbitrary edge flow, deformation, exact radii and retopology.']}
        if page in previous:entries[page]['prior_review']=previous[page]
    assert len({n for v in figures.values() for n in v})==48 and sum(map(len,figures.values()))==51 and occurrences==56
    path=RESEARCH/'evidence/edgeflow_renders_5_2_0.json';manifest=read(path);assert len(manifest['records'])==3
    for row in manifest['records']:
        expected=shapes[row['case']]
        for stage in ['source','evaluated']:
            for field in ['vertices','edges','faces','component_vertex_counts','boundary_edges','nonmanifold_edges']:assert row['parameters'][stage][field]==expected[stage][field]
            near(row['parameters'][stage]['signed_volume'],expected[stage]['signed_volume'])
        image=Path(row['image']);image=image if image.is_absolute() else ROOT/image
        row['image'],row['sha256']=image.relative_to(ROOT).as_posix(),sha(image)
    files=['src/vrecon/scene/manual_edgeflow.py','src/vrecon/scene/manual_construction.py','src/vrecon/scene/manual_editmesh.py','scripts/knowledge/research/checkpoint_edgeflow.py']
    manifest.update(observed_on=DATE,manual_source_sha256=hashes,source_sha256={p:sha(ROOT/p) for p in files},
        source_figures_reviewed=figures,unique_source_figures_reviewed=48,per_page_unique_figures=51,source_figure_occurrences=56,
        source_contact_sheets_reviewed={p.name:sha(p) for p in exp.glob('*.png') if p.stem.rsplit('_',1)[-1].isdigit()},
        comparisons_reviewed={'edgeflow_comparison.png':sha(exp/'edgeflow_comparison.png')},
        final_render_invocations=3,physical_renderer_invocations_this_batch=3,excluded_initial_render_trials=0,
        numeric_execution='10 BMesh + 4 evaluated layout controls, first pass; support sources explicitly constructed, not modal Loop Cut.',
        probe_sha256=sha(RESEARCH/'evidence/edgeflow_probe_5_2_0.json'),summary_sha256=sha(RESEARCH/'evidence/edgeflow_summary_5_2_0.json'),
        api_sha256=sha(RESEARCH/'evidence/edgeflow_api_5_2_0.json'),final_state=final,
        execution='Unchanged ResearchScene/metrics extracted by AST; full original source submitted through Blender MCP with explicit render scene/view-layer override.',
        limits=['Three simple closed convex grids; support distribution does not certify general topology/poles/pinching/deformation.',
            'Only coarse/uniform/support appearances rendered; all other controls numeric-only.'])
    assert len(manifest['source_contact_sheets_reviewed'])==13;write(path,manifest)
    base='evidence/edgeflow_summary_5_2_0.json#/cases/'
    def claim(cid,text,keys,doc=False,visual=False,extra=None):
        return {'id':cid,'statement':text,'documented':doc,'api_checked':True,'numerically_checked':True,'visually_checked':visual,
            'evidence_ref':base+keys[0],'supporting_evidence_refs':[base+k for k in keys[1:]]+(extra or [])}
    claims=[claim('support-distribution','Matched-density uniform/support sources produced different corner shapes under the same level-2 Catmull-Clark settings.',
        ['shape_coarse','shape_uniform','shape_support'],visual=True,extra=['evidence/edgeflow_renders_5_2_0.json#/records/'+str(i) for i in range(3)]),
        claim('density-versus-shape','Simple and Catmull-Clark at the same coarse-source level produced different shapes despite equal evaluated counts.', ['shape_simple','shape_coarse']),
        claim('cuts-and-selection','Explicit cuts/selected edge patterns controlled grid strips/triangles/n-gons; default cuts=0 left the selected quad unchanged.',
            ['quad_default','quad_onecut','quad_twocuts','quad_opposite','quad_adjacent','ngon_all']),
        claim('unsubdivide-limits','Selected open-grid Un-Subdivide outcomes were not exact inversion and removed the edited bump.', ['unsub_once','unsub_twice','unsub_edited']),
        claim('linear-ring','Explicit two-cut Linear ring subdivision retained the selected cube volume and closure.', ['ring_linear'])]
    card='cards/support_loop_surface.md'
    meta={'schema_version':'1.0-draft','batch':'03F','status':'local_metadata_only_no_server',
        'coverage':'One new card; 34 of 65 cards normalized across eighteen registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.',
        'entries':[{'id':'support_loop_surface','card':card,'card_sha256':sha(RESEARCH/card),
            'tags':['subdivision','support loops','edge flow','corner shape','cuts','unsubdivide'],
            'japanese_aliases':['角が丸まりすぎる','サポートループ','細分化','面数を増やす','ループカット'],
            'symptoms':['Subdivided part melts','More vertices do not preserve corners','Subdivided n-gon has no interior grid','Un-Subdivide loses edited detail'],
            'target_manual_version':'5.2','tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'10 local BMesh and 4 evaluated layouts; 3 coarse/uniform/support appearances. No modal loop/slide execution.',
            'mandatory_conditions':['Closed coherent unit-scale source and explicit feature/support distribution; density is not a shape policy.',
                'Set cuts/grid/smoothing and subdivision type/levels explicitly; retain source rather than assuming exact Un-Subdivide reversal.',
                'Simple convex grids only; nearest-vertex metric is not a physical radius, and arbitrary poles/deformation/UVs remain unvalidated.'],
            'source_sha256':hashes,'detail_notes':'EDGEFLOW_READING.md','pitfalls_and_checks':'EDGEFLOW_READING.md','claims':claims}]}
    write(RESEARCH/'edgeflow_recipe_metadata_v1.json',meta)
    write(RESEARCH/'evidence/edgeflow_metadata_validation_v1.json',validate(meta,expected_records=1))
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values());ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert (ledger['text_read_pages'],ledger['completed_close_reviews'])==(207,193)
    ledger['batches']['03F']='complete bounded edge-flow study: 5 new entire articles + 1 revisit, 48 unique rasters, 14 numeric controls, 3 final renders, one concise card; separate retrieval/application design review'
    ledger['next_action']='Broaden normals/sharp edges/creases and edge-flow selection prerequisites. Continue retrieval/application design toward an offline search/bundle baseline; no production implementation/model evaluation, comparison paused.'
    write(RESEARCH/'reading_ledger.json',ledger)
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        d=read(p);records=d.get('records',d.get('renders',[]));counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    priority={p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items());complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='03F',full_text_articles=207,text_and_figures_articles=193,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(full/len(priority)*100,2),cards=65,
        original_render_records_by_manifest=counts,actual_render_invocations=sum(counts.values()),final_display_png_outputs=pngs,
        physical_renderer_invocations_this_batch=3,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/application review and static contract plus 34 local card metadata records; no knowledge server, retrieval ranking/provider integration or model evaluation.')
    assert sum(counts.values())==179 and pngs==185;write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==65 and all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    checks=[]
    for p in RESEARCH.glob('*recipe_metadata_v1.json'):
        d=read(p);checks.append(validate(d,expected_records=len(d['entries'])))
    assert len(checks)==18 and sum(d['metadata_records'] for d in checks)==34
    design_files=['RETRIEVAL_APPLICATION_REVIEW.md','MODEL_USE_GUIDE.md','MCP_KNOWLEDGE_DESIGN.md','mcp_contract_v1.json']
    for name in design_files:assert (RESEARCH/name).exists()
    contract=read(RESEARCH/'mcp_contract_v1.json');assert contract['status']=='draft_not_implemented' and len(contract['tools'])==3
    assert len((RESEARCH/'MODEL_USE_GUIDE.md').read_text(encoding='utf-8').splitlines())<=50
    write(RESEARCH/'evidence/retrieval_application_review_2026_12_06.json',{
        'observed_on':DATE,'status':'design_only_not_implemented','sources':[
            {'url':'https://modelcontextprotocol.io/specification/2025-06-18/server/tools','scope':'Structured results/output schemas and compatibility text; not host support.'},
            {'url':'https://modelcontextprotocol.io/specification/2025-06-18/server/resources','scope':'Application-controlled context inclusion.'},
            {'url':'https://www.anthropic.com/research/advanced-tool-use','published':'2025-11-24','scope':'Discovery, orchestration, examples and their trade-offs; no project performance transfer.'},
            {'url':'https://www.anthropic.com/research/code-execution-with-mcp','published':'2025-11-04','scope':'On-demand loading and filtered intermediate results; execution/state requirements.'}],
        'artifact_sha256':{p:sha(RESEARCH/p) for p in design_files},'existing_contract_version':contract['version'],
        'existing_contract_tools':[t['name'] for t in contract['tools']],
        'new_proposals':['Per-claim relevance/applicability separation','Bounded complete condition-bearing units','Observed application outcomes and stale-scene checks','Local baseline before optional host adapters'],
        'implemented_components':[],'retrieval_ranking_evaluated':False,'model_calls':0,'comparison':'paused',
        'check_scope':'Local artifact existence, hashes, existing three-tool draft and short entry-guide bound; not operational retrieval/application.'})
    for p in RESEARCH.rglob('*.json'):read(p)
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    print(json.dumps({'full_text':207,'text_and_figures':193,'priority_text':full,'priority_figures':complete,
        'renders':sum(counts.values()),'pngs':pngs,'cards':65,'registries':len(checks),'metadata_records':34,
        'references':sum(d['claim_references_resolved'] for d in checks),'retrieval_application_review':'design_only'}))


if __name__=='__main__':main()
