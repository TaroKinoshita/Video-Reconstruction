"""Persist 07E connectivity/handle evidence without recounting Curve Structure."""
import ast
import json
import math
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE='2026-12-06'
PAGES=['modeling/geometry_nodes/geometry/join_geometry.html',
 'modeling/geometry_nodes/geometry/operations/merge_by_distance.html',
 'modeling/geometry_nodes/curve/write/set_handle_type.html',
 'modeling/geometry_nodes/curve/write/set_handle_positions.html',
 'modeling/geometry_nodes/curve/read/curve_handle_positions.html',
 'modeling/geometry_nodes/curve/read/handle_type_selection.html',
 'modeling/geometry_nodes/mesh/operations/mesh_to_curve.html',
 'modeling/geometry_nodes/curve/write/set_spline_type.html']
STRUCTURE='modeling/curves/structure.html'


def norm(v):return math.sqrt(sum(x*x for x in v))
def sub(a,b):return [x-y for x,y in zip(a,b)]


def main():
    exp=GENERATED/'experiments/join_07';ledger=read(RESEARCH/'reading_ledger.json')
    entries={p['page']:p for p in ledger['pages']};prior_path=exp/'prior_review_records.json'
    if not prior_path.exists():write(prior_path,{p:entries[p] for p in PAGES if p in entries})
    assert read(prior_path)=={}
    structure_prior=exp/'prior_structure_review_record.json'
    if not structure_prior.exists():write(structure_prior,entries[STRUCTURE])
    probe=read(RESEARCH/'evidence/join_probe_5_2_0.json');cases=probe['cases'];assert len(cases)==21
    for case in ('join_curves','join_curve_merge_direct','join_mesh_no_merge','join_mesh_connected','join_gap_large','join_one_side'):
        assert cases[case]['main']['vertex_count']==4 and cases[case]['main']['components']==2
    for case in ('join_mesh_all','join_gap_small'):
        assert cases[case]['main']['vertex_count']==3 and cases[case]['main']['components']==1
    branch=cases['join_branch'];assert branch['auxiliary']['vertex_count']==4 and branch['auxiliary']['components']==1
    assert max(branch['auxiliary']['degrees'])==3
    assert branch['main']['vertex_count']==6 and branch['main']['components']==3
    summary={'version':probe['version'],'connectivity':{},'materials_and_attributes':{},'handles':{},'scope':probe['scope']}
    for case,data in cases.items():
        if case.startswith('join_'):
            m=data['main'];ids=m['attributes']['probe_spline_index']['values']
            summary['connectivity'][case]={'vertices':m['vertex_count'],'edges':m['edge_count'],'components':m['components'],
                'spline_count':len(set(ids)),'positions':m['positions'],
                'weight_type':m['attributes']['probe_weight']['type'],'weight_values':m['attributes']['probe_weight']['values'],
                'intermediate_mesh':{k:data['auxiliary'][k] for k in ('vertex_count','edge_count','components','degrees')} if data['auxiliary'] else None}
        elif case.startswith('mesh_join'):
            m=data['main'];summary['materials_and_attributes'][case]={'vertices':m['vertex_count'],'materials':m['materials'],
                'face_material_indices':m['face_material_indices'],'weight':m['attributes']['probe_weight'],'links':data['multi_input_links']}
        else:
            aux=data['auxiliary'];assert aux['vertex_count']==3
            attrs=aux['attributes'];center={'position':aux['positions'][1],'world_position':aux['world_positions'][1]}
            for name in ('abs_left','abs_right','rel_left','rel_right'):center[name]=attrs['probe_'+name]['values'][1]
            for side in ('left','right','either'):
                center[side+'_types']=[typ for typ in ('FREE','AUTO','VECTOR','ALIGN') if attrs['probe_type_'+side+'_'+typ]['values'][1]]
            summary['handles'][case]={'evaluated_vertices':data['main']['vertex_count'],'control_vertices':aux['vertex_count'],'center':center}
    h=summary['handles'];center=lambda key:h[key]['center']
    assert center('handles_auto_offset')['left_types']==center('handles_auto_offset')['right_types']==['ALIGN']
    assert center('handles_vector_offset')['left_types']==['FREE'] and center('handles_vector_offset')['right_types']==['VECTOR']
    assert center('handles_flags')['either_types']==['FREE','VECTOR']
    assert center('handles_flags')['right_types']==['VECTOR']
    assert center('handles_free_offset')['abs_right']==center('handles_auto')['abs_right']
    assert center('handles_auto_offset')['abs_right']!=center('handles_auto')['abs_right']
    expected=[.2+center('handles_auto')['rel_left'][0],.9+center('handles_auto')['rel_left'][1],.1+center('handles_auto')['rel_left'][2]]
    assert norm(sub(center('handles_simultaneous')['abs_left'],expected))<1e-6
    assert norm(sub(center('handles_simultaneous_default')['abs_left'],expected))>.1
    assert center('handles_translated')['abs_left']==center('handles_auto_offset')['abs_left']
    delta=sub(center('handles_translated')['world_position'],center('handles_auto_offset')['world_position'])
    assert norm(sub(delta,[3,-2,.5]))<1e-6
    assert h['handles_auto']['evaluated_vertices']==25 and h['handles_vector']['evaluated_vertices']==3
    summary['handle_checks']={'explicit_position_expected':expected,'explicit_position_error':norm(sub(center('handles_simultaneous')['abs_left'],expected)),
        'translation_world_delta':delta,'translation_local_left_equal':center('handles_translated')['abs_left']==center('handles_auto_offset')['abs_left'],
        'free_opposite_unchanged':center('handles_free_offset')['abs_right']==center('handles_auto')['abs_right']}
    m=summary['materials_and_attributes'];assert len(m['mesh_join']['materials'])==2
    assert set(m['mesh_join']['face_material_indices'])=={0,1}
    assert m['mesh_join']['weight']['type']=='FLOAT_VECTOR'
    assert m['mesh_join_muted']['materials'][0].endswith('Blue') and m['mesh_join_muted_swapped']['materials'][0].endswith('Red')
    final=read(RESEARCH/'evidence/join_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['research_names'].values())
    figures={}
    for page in PAGES:
        data=read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in data['images']))
        assert not any(n.endswith('.svg') for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entries[page]={'page':page,'sha256':data['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'07E','reviewed_on':DATE,
            'figure_count':len(data['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in data['headings']],
            'notes':'CURVE_JOIN_READING.md','documentation_scope':'Entire text and all ten supplied raster figures inspected; separate Structure Handle Types section revisited only.',
            'api_evidence':['evidence/join_api_5_2_0.json','evidence/join_probe_5_2_0.json','evidence/join_summary_5_2_0.json'],
            'render_evidence':'evidence/join_renders_5_2_0.json',
            'render_validation':'Four coincident-vs-welded and Vector-vs-Auto sweep controls; gaps, modes, branch, attributes, flags/defaults/translation numeric-only.',
            'pending':['General curved/closed joins, source control retention and attribute policies, branch/surface junctions, material/volume/vertex-group edge cases, NURBS conversion, world rotation/scale/stack behavior, continuity and animation.']}
    entries[STRUCTURE]['follow_up_sections_07E']={'sections':['Handle Types'],'scope':'Section and one handle-type figure consulted, not whole article reread.',
        'notes':'CURVE_JOIN_READING.md','evidence':'evidence/join_summary_5_2_0.json'}
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values())
    ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert ledger['text_read_pages']==174 and ledger['completed_close_reviews']==161
    ledger['batches']['07E']='complete bounded joining/handle study: 8 new entire articles, 10 figures plus one prior section figure, 21 numeric cases, 4 final renders, 2 cards; branch/surface union and general controls pending'
    ledger['next_action']='07F: Points to Curves / Curve to Points / sorting and grouping prerequisites for editable branch/leaf path assembly; retain general topology, materials/Cloth/libraries/SVG and production knowledge-service work pending.'
    path=RESEARCH/'evidence/join_renders_5_2_0.json';manifest=read(path);assert len(manifest['records'])==4
    for item in manifest['records']:
        assert item['parameters']==cases[item['case']]
        image=Path(item['image']);item['image']=image.relative_to(ROOT).as_posix();item['sha256']=sha(image)
    files=['src/vrecon/scene/manual_curve_join.py','src/vrecon/scene/manual_curves.py','src/vrecon/scene/manual_construction.py',
           'scripts/knowledge/research/checkpoint_join.py','scripts/knowledge/research/build_join_metadata.py']
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    manifest.update(observed_on=DATE,source_sha256={p:sha(ROOT/p) for p in files},
        manual_source_sha256={p:entries[p]['sha256'] for p in PAGES+[STRUCTURE]},source_figures_reviewed=figures,
        supplemental_section_figure={STRUCTURE:{'modeling_curves_structure_bezier-handle-types.png':sha(SOURCE/'_images/modeling_curves_structure_bezier-handle-types.png')}},
        source_figure_occurrences=10,supplemental_section_figure_occurrences=1,unique_source_figures_reviewed=11,
        comparisons_reviewed={p.name:sha(p) for p in exp.glob('*comparison.png')},
        probe_sha256=sha(RESEARCH/'evidence/join_probe_5_2_0.json'),api_sha256=sha(RESEARCH/'evidence/join_api_5_2_0.json'),
        final_state=final,final_render_invocations=4,physical_renderer_invocations_this_batch=4,excluded_initial_render_trials=0,
        execution='Unchanged ResearchScene/CurveScene/curve/node_tree extracted by AST; full new module submitted directly via Blender MCP. Output branch temporarily switched for exact control/mesh diagnostics then restored.',
        limits=['Selected POLY segment/gap/degree-three branch fixtures, two mesh faces, one three-control Bezier; no general spline welding, branch union or continuity certificate.',
                'Mesh bridge returns POLY; preserve source controls and separate props. Handle type, default field link, local coordinate and opposite-side coupling are mandatory conditions.',
                'One initial Mesh/Curve scope-label error corrected before rendering. Four final renders; later nonvisual order/default/translation controls do not change recorded render parameters.'])
    assert sum(map(len,figures.values()))==10 and len(manifest['comparisons_reviewed'])==2
    priority={p['page'] for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()] if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items())
    complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        data=manifest if p==path else read(p);records=data.get('records',data.get('renders',[]))
        counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==59
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    assert sum(counts.values())==162 and pngs==168
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='07E',full_text_articles=174,text_and_figures_articles=161,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,
        initial_priority_reading_percent=round(full/len(priority)*100,2),cards=59,
        original_render_records_by_manifest=counts,actual_render_invocations=162,final_display_png_outputs=168,
        physical_renderer_invocations_this_batch=4,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 28 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    write(RESEARCH/'evidence/join_summary_5_2_0.json',summary)
    manifest['summary_sha256']=sha(RESEARCH/'evidence/join_summary_5_2_0.json')
    write(RESEARCH/'reading_ledger.json',ledger);write(path,manifest)
    write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    print(json.dumps({'full_text':174,'text_and_figures':161,'priority_text':full,'priority_figures':complete,
        'priority_percent':progress['initial_priority_reading_percent'],'renders':162,'display_pngs':168,'cards':59}))


if __name__=='__main__':main()
