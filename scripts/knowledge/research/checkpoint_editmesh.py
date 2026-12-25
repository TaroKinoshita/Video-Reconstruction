"""Publish the 03C bounded edit-mesh reading, probes and retrieval record."""
import ast
import json
import math
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE
from build_layout_metadata import validate

PAGES = ['modeling/meshes/tools/extrude_region.html','modeling/meshes/editing/face/extrude_faces.html',
 'modeling/meshes/editing/face/extrude_faces_normal.html','modeling/meshes/editing/face/extrude_individual_faces.html',
 'modeling/meshes/tools/extrude_manifold.html','modeling/meshes/editing/face/inset_faces.html',
 'modeling/meshes/editing/face/solidify_faces.html','modeling/meshes/editing/mesh/extrude.html']
DATE = '2026-12-06'


def near(a,b):
    assert abs(a-b)<1e-5,(a,b)


def main():
    exp=GENERATED/'experiments/editmesh_03';ledger=read(RESEARCH/'reading_ledger.json')
    entries={p['page']:p for p in ledger['pages']};prior=exp/'prior_review_records.json'
    if not prior.exists():write(prior,{p:entries[p] for p in PAGES if p in entries})
    assert read(prior)=={}
    probe=read(RESEARCH/'evidence/editmesh_probe_5_2_0.json');cases=probe['cases'];assert len(cases)==16
    for key in ['plane_region','patch_region','cube_top','recess_flat','recess_depth','solidify_positive','solidify_negative','solidify_negative_reoriented']:
        c=cases[key];assert c['boundary_edges']==c['nonmanifold_edges']==c['zero_length_edges']==c['zero_area_faces']==c['winding_discontinuities']==0
        assert len(c['component_vertex_counts'])==1
    for key,value in [('plane_region',.6),('patch_region',.6),('cube_top',9.2),('recess_flat',8),('recess_depth',7.36),
                      ('solidify_positive',.4),('solidify_negative',-.4),('solidify_negative_reoriented',.4)]:near(cases[key]['signed_volume'],value)
    zero=cases['plane_zero'];assert zero['zero_length_edges']==zero['zero_area_faces']==zero['coincident_vertex_pairs']==4
    assert zero['boundary_edges']==zero['nonmanifold_edges']==0
    assert cases['cube_all']['component_vertex_counts']==[8,8];near(cases['cube_all']['signed_volume'],0)
    assert cases['patch_individual']['boundary_edges']==6 and cases['patch_individual']['coincident_vertex_pairs']==2
    assert (cases['inset_defaults']['vertices'],cases['inset_defaults']['faces'])==(4,1)
    assert (cases['inset_region']['vertices'],cases['inset_region']['faces'])==(8,5)
    assert (cases['inset_patch_region']['vertices'],cases['inset_patch_region']['faces'])==(12,8)
    assert (cases['inset_individual']['vertices'],cases['inset_individual']['faces'])==(14,10)
    for key,dx in [('inset_region',.1),('inset_no_even',.1/math.sqrt(2))]:
        pts=cases[key]['vertices_coordinates'][4:];near(max(abs(p[0]) for p in pts),1-dx);near(max(abs(p[1]) for p in pts),.5-dx)
    near(cases['solidify_positive']['bounds'][0][2],-.2);near(cases['solidify_positive']['bounds'][1][2],0)
    near(cases['solidify_negative']['bounds'][0][2],0);near(cases['solidify_negative']['bounds'][1][2],.2)
    assert cases['recess_flat']['bounds']==cases['recess_depth']['bounds']==[[-1,-1,-1],[1,1,1]]
    summary={'version':probe['version'],'cases':{k:{a:b for a,b in c.items() if a not in ['vertices_coordinates','face_centers_and_normals']} for k,c in cases.items()},
        'inset_measurements':{'even_coordinate_offset':.1,'corner_coordinate_offset':.1/math.sqrt(2),
            'scope':'Rectangle only; measured extents checked against raw vertices.'},
        'scope':probe['scope'],'negative_solidify_orientation':'Negative signed volume before explicit simple-shell normal recalculation; not a UI or nested-cavity guarantee.'}
    write(RESEARCH/'evidence/editmesh_summary_5_2_0.json',summary)
    final=read(RESEARCH/'evidence/editmesh_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['research_names'].values())
    hashes,figures={},{};pngs=set();gif='modeling_meshes_tools_extrude-manifold_example.gif'
    for page in PAGES:
        d=read(GENERATED/'pages'/Path(page).with_suffix('.json'));hashes[page]=d['source_sha256'];assert sha(SOURCE/page)==hashes[page]
        names=list(dict.fromkeys(Path(im['src']).name for im in d['images']))
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names};pngs.update(n for n in names if n.endswith('.png'))
        pending=[n for n in names if n.endswith('.gif')]
        entries[page]={'page':page,'sha256':hashes[page],
            'status':'text_read_figure_review_incomplete' if pending else 'documentation_reviewed',
            'text_read':'entire article','batch':'03C','reviewed_on':DATE,
            'figure_count':len(d['images']),'unique_figure_count':len(names),
            'figures_reviewed':[n for n in names if n not in pending],'figures_pending':pending,
            'sections_read':[h['text'] for h in d['headings']],'notes':'EDITMESH_READING.md',
            'documentation_scope':'Entire text; all static PNGs inspected. GIF only a sampled temporal overview; full animation remains pending.',
            'api_evidence':['evidence/editmesh_api_5_2_0.json','evidence/editmesh_probe_5_2_0.json','evidence/editmesh_summary_5_2_0.json'],
            'render_evidence':'evidence/editmesh_renders_5_2_0.json',
            'render_validation':'Only flat inset/recessed cube appearance; other selected mechanisms numeric-only.',
            'pending':['Full manifold animation/tool behavior; curved normal offsets, relative/rail/outset/attribute/selection options, arbitrary intersection handling, UI cancellation validation.']}
        if pending:entries[page]['figures_partially_reviewed']={gif:'12 evenly spaced decoded frames of 217 inspected; not counted figure-complete.'}
    assert len(pngs)==25 and len({n for v in figures.values() for n in v})==26
    path=RESEARCH/'evidence/editmesh_renders_5_2_0.json';manifest=read(path);assert len(manifest['records'])==2
    for row in manifest['records']:
        for field in ['vertices','edges','faces','boundary_edges','nonmanifold_edges','bounds']:assert row['parameters'][field]==cases[row['case']][field]
        near(row['parameters']['signed_volume'],cases[row['case']]['signed_volume'])
        image=Path(row['image']);image=image if image.is_absolute() else ROOT/image
        row['image'],row['sha256']=image.relative_to(ROOT).as_posix(),sha(image)
    files=['src/vrecon/scene/manual_editmesh.py','src/vrecon/scene/manual_construction.py','scripts/knowledge/research/checkpoint_editmesh.py']
    manifest.update(observed_on=DATE,manual_source_sha256=hashes,source_sha256={p:sha(ROOT/p) for p in files},
        static_source_figures_reviewed=25,static_source_figure_occurrences=28,source_figures=figures,
        partially_reviewed_animation={'file':gif,'decoded_frames':217,'inspected_frames':[0,19,39,58,78,98,117,137,157,176,196,216],
            'overview_sha256':sha(exp/'manifold_overview.png'),'full_animation_reviewed':False},
        static_figure_contact_sheets_reviewed={p.name:sha(p) for p in exp.glob('*.png') if p.stem.split('_')[0] in ['extrude','inset','solidify','normal','individual']},
        comparisons_reviewed={'recess_comparison.png':sha(exp/'recess_comparison.png')},
        final_render_invocations=2,physical_renderer_invocations_this_batch=2,excluded_initial_render_trials=0,
        numeric_passes={'initial':14,'final':16,'reason':'Added matching two-quad region inset and negative-solidify normal-recalculation controls.'},
        probe_sha256=sha(RESEARCH/'evidence/editmesh_probe_5_2_0.json'),summary_sha256=sha(RESEARCH/'evidence/editmesh_summary_5_2_0.json'),
        api_sha256=sha(RESEARCH/'evidence/editmesh_api_5_2_0.json'),final_state=final,
        execution='Unchanged ResearchScene extracted by AST; full original BMesh/render source submitted through Blender MCP. Explicit scene/view-layer override.',
        limits=['Sixteen finite local-coordinate mesh cases; no arbitrary self-intersection/solid certification.',
                'Only two recessed-panel appearances rendered. UI cancellation, normal extrusion and manifold tool source-only.'])
    write(path,manifest)
    base='evidence/editmesh_summary_5_2_0.json#/cases/'
    def claim(cid,text,keys,doc=False,visual=False,extra=None):
        return {'id':cid,'statement':text,'documented':doc,'api_checked':True,'numerically_checked':True,'visually_checked':visual,
            'evidence_ref':base+keys[0],'supporting_evidence_refs':[base+k for k in keys[1:]]+(extra or [])}
    card='cards/recessed_panel.md'
    meta={'schema_version':'1.0-draft','batch':'03C','status':'local_metadata_only_no_server',
        'coverage':'One new card; 31 of 62 cards normalized across fifteen registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.',
        'entries':[{'id':'recessed_panel','card':card,'card_sha256':sha(RESEARCH/card),
            'tags':['inset','extrude region','recess','panel','closed mesh','bmesh','solidify'],
            'japanese_aliases':['凹み付きパネル','インセット','押し出し','面が重なる','厚みの向き'],
            'symptoms':['Inset is flat','Extrusion leaves collapsed geometry','Whole shell duplicates','BMesh inset differs from UI'],
            'target_manual_version':'5.2','tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'Sixteen BMesh numerical cases; two Cycles CPU recessed-panel views. Other controls numeric-only.',
            'mandatory_conditions':['Closed coherent source; explicit target face, local direction, border width and remaining back thickness. Reject unintended zero displacement.',
                'Explicit BMesh flags; Region/Individual and full-shell selections have distinct connectivity. Validate components, degeneracy and orientation as well as boundary edges.',
                'Separate inserts/props require their own Objects. Negative Solidify normal repair tested only for one isolated simple shell.'],
            'source_sha256':hashes,'detail_notes':'EDITMESH_READING.md','pitfalls_and_checks':'EDITMESH_READING.md',
            'claims':[claim('collapsed-extrusion','Zero displacement retained four collapsed edges/faces despite zero boundary edges.', ['plane_zero','plane_region']),
                claim('whole-shell-selection','Full cube selection created two components; top-only extrusion retained one closed component.', ['cube_all','cube_top'],doc=True),
                claim('region-individual','Adjacent planar region extrusion closed; individual face extension retained boundaries/coincident vertices.', ['patch_region','patch_individual']),
                claim('inset-controls','Explicit Boundary/Even changed the open-quad result; region/individual also differed on the same two-face patch.',
                    ['inset_defaults','inset_region','inset_no_even','inset_patch_region','inset_individual']),
                claim('solidify-sign','Positive solidify moved inward; negative moved outward with inward orientation until simple-shell normal recalculation.',
                    ['solidify_positive','solidify_negative','solidify_negative_reoriented']),
                claim('closed-recess','Inset plus explicit inward region extrusion made a visible recess and retained one closed nondegenerate cube shell.',
                    ['recess_flat','recess_depth'],visual=True,extra=['evidence/editmesh_renders_5_2_0.json#/records/0','evidence/editmesh_renders_5_2_0.json#/records/1'])]}]}
    write(RESEARCH/'editmesh_recipe_metadata_v1.json',meta)
    write(RESEARCH/'evidence/editmesh_metadata_validation_v1.json',validate(meta,expected_records=1))
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values())
    ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert (ledger['text_read_pages'],ledger['completed_close_reviews'])==(191,177)
    ledger['batches']['03C']='complete bounded extrusion/inset/solidify: 8 entire articles, 25 PNGs, one GIF partially sampled/pending, 16 numeric cases, 2 final renders, one concise card'
    ledger['next_action']='Broaden mesh filling/bridge/merge prerequisites; full manifold animation/tool, arbitrary topology/intersection and attribute options pending. Production knowledge service/model evaluation unfinished; comparison paused.'
    write(RESEARCH/'reading_ledger.json',ledger)
    counts,png_count={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        d=read(p);records=d.get('records',d.get('renders',[]));counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        png_count+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    priority={p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items())
    complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='03C',full_text_articles=191,text_and_figures_articles=177,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,
        initial_priority_reading_percent=round(full/len(priority)*100,2),cards=62,
        original_render_records_by_manifest=counts,actual_render_invocations=sum(counts.values()),final_display_png_outputs=png_count,
        physical_renderer_invocations_this_batch=2,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 31 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    assert sum(counts.values())==171 and png_count==177
    write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==62 and all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    checks=[]
    for p in RESEARCH.glob('*recipe_metadata_v1.json'):
        d=read(p);checks.append(validate(d,expected_records=len(d['entries'])))
    assert len(checks)==15 and sum(d['metadata_records'] for d in checks)==31
    for p in RESEARCH.rglob('*.json'):read(p)
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    print(json.dumps({'full_text':191,'text_and_figures':177,'priority_text':full,'priority_figures':complete,
        'renders':sum(counts.values()),'pngs':png_count,'cards':62,'metadata':{'registries':len(checks),
        'records':sum(d['metadata_records'] for d in checks),'references':sum(d['claim_references_resolved'] for d in checks)}}))


if __name__=='__main__':main()
