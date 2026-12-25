"""03G normal/geometry evidence and static application-condition walkthrough."""
import ast
import json
import math
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE
from build_layout_metadata import validate

PAGES=['modeling/meshes/editing/edge/edge_data.html','modeling/meshes/selecting/loops.html',
 'modeling/meshes/editing/mesh/normals.html','modeling/meshes/editing/vertex/vertex_crease.html',
 'modeling/modifiers/generate/edge_split.html','modeling/modifiers/normals/smooth_by_angle.html',
 'modeling/meshes/editing/face/shading.html']
DATE='2026-12-06'


def near(a,b):
    assert abs(a-b)<1e-5,(a,b)


def main():
    exp=GENERATED/'experiments/normals_03';ledger=read(RESEARCH/'reading_ledger.json')
    entries={p['page']:p for p in ledger['pages']};prior=exp/'prior_review_records.json'
    if not prior.exists():write(prior,{p:entries[p] for p in PAGES if p in entries})
    previous=read(prior);assert list(previous)==[PAGES[2]]
    probe=read(RESEARCH/'evidence/normal_policy_probe_5_2_0.json');cases=probe['cases'].copy();assert len(cases)==15
    cases['custom_faces']=read(RESEARCH/'evidence/normal_policy_custom_faces_5_2_0.json')['case'];assert len(cases)==16
    assert probe['new_node_groups_after_cleanup']==[]
    positions=sorted(map(tuple,cases['flat']['source']['positions']))
    for row in cases.values():assert sorted(map(tuple,row['source']['positions']))==positions
    for key in ['flat','smooth','sharp','seam','custom','custom_faces','flipped','recalculated','angle_keep','angle_override','angle_low']:
        c=cases[key]['evaluated'];assert c['vertices']==8 and c['faces']==6 and c['component_vertex_counts']==[8]
        assert c['boundary_edges']==c['nonmanifold_edges']==c['zero_length_edges']==c['zero_area_faces']==0
    for key in ['flat','sharp','custom_faces','angle_keep','angle_low']:
        for value in cases[key]['evaluated']['normal_face_dot_range']:near(value,1)
    for key in ['smooth','seam','angle_override']:
        for value in cases[key]['evaluated']['normal_face_dot_range']:near(value,1/math.sqrt(3))
    assert cases['custom']['evaluated']['has_custom_normals'] and cases['custom']['evaluated']['normal_face_dot_range'][0]<-.99
    near(cases['flipped']['evaluated']['signed_volume'],-8);near(cases['recalculated']['evaluated']['signed_volume'],8)
    split=cases['edge_split'];assert split['source']['vertices']==8 and split['source']['boundary_edges']==0
    assert split['evaluated']['vertices']==24 and split['evaluated']['component_vertex_counts']==[4]*6 and split['evaluated']['boundary_edges']==24
    assert [cases[k]['evaluated']['sharp_edges'] for k in ['angle_keep','angle_override','angle_low']]==[12,0,12]
    for key in ['crease_zero','crease_one','crease_disabled','vertex_crease']:
        c=cases[key]['evaluated'];assert c['vertices']==98 and c['faces']==96 and c['boundary_edges']==c['nonmanifold_edges']==0
    near(cases['crease_one']['evaluated']['signed_volume'],8)
    near(cases['crease_zero']['evaluated']['signed_volume'],cases['crease_disabled']['evaluated']['signed_volume'])
    near(cases['crease_one']['evaluated']['nearest_corner_distance'],0);near(cases['vertex_crease']['evaluated']['nearest_corner_distance'],0)
    assert cases['vertex_crease']['evaluated']['signed_volume']<cases['crease_one']['evaluated']['signed_volume']-1
    assert cases['crease_one']['settings']['attribute']=='crease_edge' and cases['crease_one']['settings']['domain']=='EDGE'
    assert cases['vertex_crease']['settings']['attribute']=='crease_vert' and cases['vertex_crease']['settings']['domain']=='POINT'
    images=read(RESEARCH/'evidence/normal_policy_image_comparison_5_2_0.json')
    assert images['smooth_vs_sharp']['max_rgb_difference']==images['sharp_vs_sharp_refresh_control']['max_rgb_difference']==0
    assert images['flat_control_vs_custom_faces']['max_rgb_difference']==1
    summary={'version':probe['version'],'cases':{key:{**row,'source':{k:v for k,v in row['source'].items() if k not in ['positions','normal_samples']},
        'evaluated':{k:v for k,v in row['evaluated'].items() if k not in ['positions','normal_samples']}} for key,row in cases.items()},
        'image_comparisons':images,'new_node_groups_after_cleanup':probe['new_node_groups_after_cleanup'],
        'scope':'15 initial cube controls + explicit face-corner-normal follow-up; 7 retained diagnostic renders. Angle asset/Edge Split/vertex crease numeric-only.',
        'unresolved':'Sharp-only queried normals changed but Cycles RGB equaled Smooth; explicit refresh did not fix it. Cause not diagnosed.',
        'metric_limit':'Display PNG comparison is not radiometry/quality. Nearest evaluated vertex distance is not a radius or global surface-error metric.'}
    write(RESEARCH/'evidence/normal_policy_summary_5_2_0.json',summary)
    final=read(RESEARCH/'evidence/normal_policy_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and final['context_mode']=='OBJECT' and not any(final['research_names'].values())
    hashes,figures={},{}
    for page in PAGES:
        d=read(GENERATED/'pages'/Path(page).with_suffix('.json'));hashes[page]=d['source_sha256'];assert sha(SOURCE/page)==hashes[page]
        names=list(dict.fromkeys(Path(im['src']).name for im in d['images']));assert all(Path(n).suffix=='.png' for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entries[page]={'page':page,'sha256':hashes[page],'status':'documentation_reviewed','text_read':'entire article',
            'batch':'03G','reviewed_on':DATE,'figure_count':len(d['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],'sections_read':[h['text'] for h in d['headings']],
            'notes':'NORMAL_POLICY_READING.md','documentation_scope':'Entire text and all supplied rasters; interactive normal/loop/selection operations not executed.',
            'api_evidence':['evidence/normal_policy_api_5_2_0.json','evidence/normal_policy_probe_5_2_0.json','evidence/normal_policy_custom_faces_5_2_0.json','evidence/normal_policy_summary_5_2_0.json'],
            'render_evidence':'evidence/normal_policy_renders_5_2_0.json','render_validation':'Whole-cube Smooth/Sharp discrepancy, Flat/explicit-normal controls, and crease0/1 only.',
            'pending':['Renderer cause, selective curved sharp boundaries/custom data, arbitrary cavities/poles/deformation, angle-asset appearance, loop selection and advanced normal operators.']}
        if page in previous:entries[page]['prior_review']=previous[page]
    assert len({n for v in figures.values() for n in v})==sum(map(len,figures.values()))==16
    path=RESEARCH/'evidence/normal_policy_renders_5_2_0.json';manifest=read(path);assert len(manifest['records'])==7
    for row in manifest['records']:
        expected=cases[row['case']]
        for stage in ['source','evaluated']:
            for field in ['vertices','edges','faces','component_vertex_counts','boundary_edges','nonmanifold_edges','has_custom_normals']:assert row['parameters'][stage][field]==expected[stage][field]
            near(row['parameters'][stage]['signed_volume'],expected[stage]['signed_volume'])
        image=Path(row['image']);image=image if image.is_absolute() else ROOT/image
        row['image'],row['sha256']=image.relative_to(ROOT).as_posix(),sha(image)
    files=['src/vrecon/scene/manual_normal_policy.py','src/vrecon/scene/manual_construction.py','src/vrecon/scene/manual_editmesh.py','scripts/knowledge/research/checkpoint_normal_policy.py']
    manifest.update(observed_on=DATE,manual_source_sha256=hashes,source_sha256={p:sha(ROOT/p) for p in files},
        source_figures_reviewed=figures,unique_source_figures_reviewed=16,
        source_contact_sheets_reviewed={p.name:sha(p) for p in exp.glob('*.png') if p.stem.rsplit('_',1)[-1].isdigit()},
        comparisons_reviewed={'normal_policy_comparison.png':sha(exp/'normal_policy_comparison.png')},
        refresh_control_source={'path':(exp/'refresh_control_payload.py').relative_to(ROOT).as_posix(),'sha256':sha(exp/'refresh_control_payload.py')},
        final_render_invocations=7,physical_renderer_invocations_this_batch=7,excluded_initial_render_trials=0,
        numeric_execution='15 cube cases first pass + 1 explicit-normal follow-up; all 7 renders retained, including refresh/flat diagnostic controls.',
        introspection_correction='Class-level Mesh method lookup failed; actual Mesh instance exposed the APIs. No method-removal claim.',
        probe_sha256=sha(RESEARCH/'evidence/normal_policy_probe_5_2_0.json'),summary_sha256=sha(RESEARCH/'evidence/normal_policy_summary_5_2_0.json'),
        api_sha256=sha(RESEARCH/'evidence/normal_policy_api_5_2_0.json'),image_comparison_sha256=sha(RESEARCH/'evidence/normal_policy_image_comparison_5_2_0.json'),
        custom_control_sha256=sha(RESEARCH/'evidence/normal_policy_custom_faces_5_2_0.json'),final_state=final,
        execution='Unchanged ResearchScene/metrics extracted by AST; full original source via Blender MCP. Explicit render scene/view-layer override. Refresh variant separately retained.',
        limits=['Sharp-only no-change is a measured/rendered discrepancy with unresolved cause, not a universal renderer claim.',
            'Whole-cube flat-face alternatives only; no selective curved-boundary repair, exact radius, ground-contact or all-view guarantee.'])
    assert len(manifest['source_contact_sheets_reviewed'])==6;write(path,manifest)
    base='evidence/normal_policy_summary_5_2_0.json#/cases/'
    render='evidence/normal_policy_renders_5_2_0.json#/records/'
    def claim(cid,text,keys,visual=False,extra=None):
        return {'id':cid,'statement':text,'documented':False,'api_checked':True,'numerically_checked':True,'visually_checked':visual,
            'evidence_ref':base+keys[0],'supporting_evidence_refs':[base+k for k in keys[1:]]+(extra or [])}
    claims=[claim('sharp-render-discrepancy','Marked-Sharp queried normals changed but Cycles display PNG equaled Smooth, including explicit refresh control; cause unresolved.',
        ['smooth','sharp'],visual=True,extra=['evidence/normal_policy_image_comparison_5_2_0.json#/smooth_vs_sharp',render+'0',render+'1',render+'5']),
        claim('scoped-flat-controls','Flat flags and explicit face-corner normals rendered flat whole-cube faces without geometric change, with at most 1/255 display-channel difference.',
            ['flat','custom_faces'],visual=True,extra=[render+'4',render+'6','evidence/normal_policy_image_comparison_5_2_0.json#/flat_control_vs_custom_faces']),
        claim('split-topology','Sharp-only retained a welded cube, while sharp-driven Edge Split produced six disconnected open faces.', ['sharp','edge_split']),
        claim('angle-policy','Installed Smooth by Angle retained or overrode marks according to selected angle/Ignore Sharpness controls.', ['angle_keep','angle_override','angle_low']),
        claim('crease-shape','Edge crease 0/1 changed the selected level-2 Catmull-Clark surface, distinct from its face shading.', ['crease_zero','crease_one'],visual=True,extra=[render+'2',render+'3']),
        claim('crease-consumer-domain','Disabling the crease consumer restored rounding; vertex crease retained corner samples but produced a different surface from edge crease.', ['crease_disabled','vertex_crease','crease_one']),
        claim('normals-orientation','Custom shading vectors could oppose face normals on intact geometry; simple winding flip/recalculate changed orientation independently.', ['custom','flipped','recalculated'])]
    card='cards/normal_geometry_policy.md'
    meta={'schema_version':'1.0-draft','batch':'03G','status':'local_metadata_only_no_server',
        'coverage':'One new card; 35 of 66 cards normalized across nineteen registries.',
        'alias_status':'Project vocabulary, not model/retrieval-quality evaluated.',
        'entries':[{'id':'normal_geometry_policy','card':card,'card_sha256':sha(RESEARCH/card),
            'tags':['normals','sharp','crease','smooth by angle','edge split','shading versus geometry'],
            'japanese_aliases':['角を立てたい','陰影が膨らむ','シャープが効かない','クリース','法線','接続が切れる'],
            'symptoms':['Sharp RNA looks correct but render is unchanged','Crease changes outline but shading stays swollen','Stored crease has no effect','Shading repair disconnects a solid'],
            'target_manual_version':'5.2','tested_runtime':'5.2.0 LTS','tested_engine':'CYCLES',
            'mechanism_probe_engine_scope':'15 initial cube controls + explicit-normal follow-up; seven retained Cycles diagnostics. Angle asset/Edge Split/vertex crease numeric-only.',
            'mandatory_conditions':['Identify desired shading, geometric silhouette or disconnection effect and eligible features before choosing an operation.',
                'Do not infer rendered improvement from queried normals/assigned sharp flags; preserve the observed Cycles discrepancy and inspect actual output.',
                'Respect custom-normal data, crease domain/active consumer and closed topology. Whole-cube flat alternatives are not arbitrary curved-edge repairs.'],
            'source_sha256':hashes,'detail_notes':'NORMAL_POLICY_READING.md','pitfalls_and_checks':'NORMAL_POLICY_READING.md','claims':claims}]}
    write(RESEARCH/'normal_policy_recipe_metadata_v1.json',meta)
    write(RESEARCH/'evidence/normal_policy_metadata_validation_v1.json',validate(meta,expected_records=1))
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values());ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert (ledger['text_read_pages'],ledger['completed_close_reviews'])==(213,199)
    ledger['batches']['03G']='complete bounded normal/crease study: 6 new entire articles + 1 revisit, 16 figures, 16 cube controls, 7 retained renders, one concise card; static application-condition checklist'
    ledger['next_action']='Broaden UV/seam/attribute propagation for reusable surfaces; normal renderer cause, selective/loop operations and applicability/search implementation remain pending. Comparison paused.'
    write(RESEARCH/'reading_ledger.json',ledger)
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        d=read(p);records=d.get('records',d.get('renders',[]));counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    priority={p['page'] for p in map(json.loads,(GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()) if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items());complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='03G',full_text_articles=213,text_and_figures_articles=199,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,initial_priority_reading_percent=round(full/len(priority)*100,2),cards=66,
        original_render_records_by_manifest=counts,actual_render_invocations=sum(counts.values()),final_display_png_outputs=pngs,
        physical_renderer_invocations_this_batch=7,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/application checklist and static contract plus 35 local card metadata records; no knowledge server, retrieval ranking/provider integration or model evaluation.')
    assert sum(counts.values())==186 and pngs==192;write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==66 and all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    checks=[]
    for p in RESEARCH.glob('*recipe_metadata_v1.json'):
        d=read(p);checks.append(validate(d,expected_records=len(d['entries'])))
    assert len(checks)==19 and sum(d['metadata_records'] for d in checks)==35
    write(RESEARCH/'evidence/application_condition_checklist_2026_12_06.json',{'observed_on':DATE,'status':'static_design_walkthrough_only',
        'artifact_sha256':{p:sha(RESEARCH/p) for p in ['APPLICATION_CONDITION_CHECKLIST.md',card,'normal_policy_recipe_metadata_v1.json']},
        'example_card':'normal_geometry_policy','basis':'Observed corner-normal/render discrepancy, crease consumer and disconnected topology controls.',
        'contract_changed':False,'applicability_engine_implemented':False,'retrieval_ranking_evaluated':False,'model_calls':0,'comparison':'paused'})
    for p in RESEARCH.rglob('*.json'):read(p)
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    ast.parse((exp/'refresh_control_payload.py').read_text(encoding='utf-8'))
    print(json.dumps({'full_text':213,'text_and_figures':199,'priority_text':full,'priority_figures':complete,
        'renders':sum(counts.values()),'pngs':pngs,'cards':66,'registries':len(checks),'metadata_records':35,
        'references':sum(d['claim_references_resolved'] for d in checks),'application_checklist':'static_design_only'}))


if __name__=='__main__':main()
