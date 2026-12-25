"""Persist 07A curve sweep findings without recounting the two 03B source reviews."""
import ast
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE='2026-12-06'
PAGES=['modeling/curves/properties/geometry.html','modeling/curves/properties/shape.html',
       'modeling/geometry_nodes/curve/operations/curve_to_mesh.html',
       'modeling/geometry_nodes/curve/write/set_curve_radius.html',
       'modeling/geometry_nodes/curve/primitives/curve_circle.html']


def near(value,target):assert abs(value-target)<2e-6,(value,target)


def main():
    exp=GENERATED/'experiments/curves_07'
    ledger=read(RESEARCH/'reading_ledger.json');entries={p['page']:p for p in ledger['pages']}
    prior_path=exp/'prior_review_records.json'
    if not prior_path.exists():write(prior_path,{p:entries[p] for p in PAGES if p in entries})
    prior=read(prior_path);assert len(prior)==2
    probe=read(RESEARCH/'evidence/curves_probe_5_2_0.json');cases=probe['cases']
    assert len(cases)==20 and len(probe['taper_controls'])==4
    assert probe['profile_modifier_path_exact_match']
    assert probe['legacy_caps_welded_copy']['boundary_edges']==probe['legacy_caps_welded_copy']['nonmanifold_edges']==0
    assert cases['legacy_capped']['boundary_edges']==40
    near(cases['legacy_capped']['endpoint_rings']['start']['max_radial_distance'],.08)
    assert cases['legacy_path_low']['vertices']<cases['legacy_path_high']['vertices']
    for name,radii in [('legacy_taper_override',(.02,.08)),('legacy_taper_multiply',(.01,.04)),('legacy_taper_add',(.06,.12))]:
        for endpoint,value in zip(('start','end'),radii):near(cases[name]['endpoint_rings'][endpoint]['max_radial_distance'],value)
    for kind in ('POLY','BEZIER'):
        near(probe['taper_controls'][kind+'_ascending']['endpoint_rings']['start']['max_radial_distance'],.02)
        near(probe['taper_controls'][kind+'_descending']['endpoint_rings']['start']['max_radial_distance'],.08)
    for case,radius in [('gn_default',.08),('gn_radius_half',.08),('gn_set_radius_half',.08),('gn_radius_half_scale_two',.16),('gn_radius_field',.04)]:
        near(cases[case]['endpoint_rings']['start']['max_radial_distance'],radius)
    assert cases['gn_default']['boundary_edges']==cases['gn_default']['nonmanifold_edges']==0
    assert cases['gn_open_profile']['boundary_edges']==6 and cases['gn_no_profile']['faces']==0
    assert cases['gn_no_profile']['nonmanifold_edges']==1
    final=read(RESEARCH/'evidence/curves_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert not any(final['research_names'].values())
    figures={}
    for page in PAGES:
        data=read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in data['images']))
        assert not any(n.endswith('.svg') for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entry={'page':page,'sha256':data['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'07A','reviewed_on':DATE,
            'figure_count':len(data['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in data['headings']],
            'notes':'CURVE_SWEEP_READING.md','documentation_scope':'Entire text and all 24 unique supplied raster figures reread/read; Geometry/Shape are revisits, not new counts.',
            'api_evidence':['evidence/curves_api_5_2_0.json','evidence/curves_probe_5_2_0.json'],
            'render_evidence':'evidence/curves_renders_5_2_0.json',
            'render_validation':'Six straight-path cap/taper/explicit-field controls; custom trim, LOD path and profile-modifier tests are numeric-only.',
            'pending':['Arbitrary path/profile frame/twist, zero/negative taper, Map Taper/partial spans, evaluated GN-profile workaround, branch junctions/intersections, attribute/UV/material transfer and production performance.']}
        if page in prior:entry['prior_review_record']=prior[page]
        entries[page]=entry
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values())
    ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert ledger['text_read_pages']==147 and ledger['completed_close_reviews']==134
    ledger['batches']['07A']='complete bounded curve sweep study: 3 new full articles + 2 revisits, 24 unique rasters, 20 numeric cases + 4 taper controls and welded-cap copy, 6 final renders, 3 cards'
    ledger['next_action']='07B: curve evaluation/resampling and tangent/normal/orientation prerequisites for curved stems/trim and distribution; retain pending arbitrary topology/material/animation/library/SVG work.'
    manifest_path=RESEARCH/'evidence/curves_renders_5_2_0.json';manifest=read(manifest_path)
    assert len(manifest['records'])==6
    for item in manifest['records']:
        # Node-graph instrumentation was added after rendering, with geometry unchanged.
        for key,value in item['parameters'].items():assert cases[item['case']][key]==value,(item['case'],key)
        p=Path(item['image']);item['image']=p.relative_to(ROOT).as_posix();item['sha256']=sha(p)
    files=['src/vrecon/scene/manual_curves.py','src/vrecon/scene/manual_construction.py',
           'scripts/knowledge/research/checkpoint_curves.py','scripts/knowledge/research/build_curves_metadata.py']
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    manifest.update(observed_on=DATE,source_sha256={p:sha(ROOT/p) for p in files},
        manual_source_sha256={p:entries[p]['sha256'] for p in PAGES},source_figures_reviewed=figures,
        source_figure_occurrences=27,unique_source_figures_reviewed=24,
        source_contact_sheets_reviewed={p.name:sha(p) for p in exp.glob('source_figures_*.png')},
        comparisons_reviewed={p.name:sha(p) for p in exp.glob('*comparison.png')},
        probe_sha256=sha(RESEARCH/'evidence/curves_probe_5_2_0.json'),
        api_sha256=sha(RESEARCH/'evidence/curves_api_5_2_0.json'),final_state=final,
        final_render_invocations=6,physical_renderer_invocations_this_batch=6,excluded_initial_render_trials=0,
        probe_executions={'setup_failure':1,'initial_geometry':1,'corrected_geometry':1,'supplemental_node_graphs':1},
        instrumentation='Node graph scalar inputs/links added after renders; every earlier recorded render parameter exactly matches final numeric probe.',
        execution='Unchanged ResearchScene helper extracted by AST; full new module submitted directly to Blender MCP with project import removed; explicit curves ownership cleanup.',
        limits=['Selected straight two-point POLY and three-point AUTO Bezier curves; actual render snapshots, not arbitrary Curve-to-Mesh certificates.',
                'Cap/edge checks do not certify thickness, orientation, self-intersections or a fluid-ready solid; render objects are not hollow-wall pipes.',
                'Ascending-X taper controls worked, contrary to source descending-first instruction in these cases. No universal taper rule asserted.',
                'Custom profile/tilt/modifier-ignore and path LOD tests numeric-only; partial maps, branch junctions, material/UV transfer and performance pending.'])
    assert sum(map(len,figures.values()))==24 and len(manifest['comparisons_reviewed'])==3
    priority={p['page'] for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()] if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items())
    complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        data=manifest if p==manifest_path else read(p);records=data.get('records',data.get('renders',[]))
        counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==51
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    assert sum(counts.values())==145 and pngs==151
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='07A',full_text_articles=147,text_and_figures_articles=134,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,
        initial_priority_reading_percent=round(full/len(priority)*100,2),cards=51,
        original_render_records_by_manifest=counts,actual_render_invocations=145,final_display_png_outputs=151,
        physical_renderer_invocations_this_batch=6,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 20 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    write(RESEARCH/'reading_ledger.json',ledger);write(manifest_path,manifest)
    write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    print(json.dumps({'full_text':147,'text_and_figures':134,'new_articles':3,'revisits':2,
        'priority_text':full,'priority_figures':complete,'priority_percent':progress['initial_priority_reading_percent'],
        'renders':145,'display_pngs':151,'cards':51}))


if __name__=='__main__':main()
