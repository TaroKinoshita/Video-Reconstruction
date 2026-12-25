"""Publish the explicitly read and verified 09B checkpoint."""
import ast
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

PAGES=['files/asset_libraries/catalogs.html','editors/asset_browser.html',
       'editors/preferences/asset_libraries.html','files/blend/packed_data.html']
DATE='2026-12-06'


def near(value,target):assert abs(value-target)<1e-6,(value,target)


def main():
    exp=GENERATED/'experiments/catalog_09'
    ledger=read(RESEARCH/'reading_ledger.json');entries={p['page']:p for p in ledger['pages']}
    prior_path=exp/'prior_review_records.json'
    if not prior_path.exists():write(prior_path,{p:entries[p] for p in PAGES if p in entries})
    prior=read(prior_path);assert len(prior)==0
    evidence=RESEARCH/'evidence/catalog_persistence_5_2_0.json';probe=read(evidence)
    baseline,changed,missing=(probe[k] for k in ('baseline','after_source_change','missing_source'))
    for case,data in baseline.items():
        assert data['images'][0]['has_data'] and data['images'][0]['size']==[4,4]
        assert all(o['vertices']==3 for o in data['objects'])
        assert data['assets'][0]['catalog_id']=='c5199236-cda5-4eb6-a09e-5d4a0f4e090b'
        assert data['assets'][0]['preferred']=='APPEND' and data['assets'][0]['use_preferred']
        assert data['assets']==changed[case]['assets']
    near(changed['link']['objects'][0]['first_z'],0.3)
    near(changed['link']['objects'][0]['location'][0],0.2)
    for case in ('append_external','append_packed_image','packed_library'):
        near(changed[case]['objects'][0]['first_z'],0.1)
        near(missing[case]['objects'][0]['first_z'],0.1)
    assert missing['link']['objects']==[] and missing['link']['libraries'][0]['missing']
    assert not missing['append_external']['images'][0]['has_data']
    assert not missing['packed_library']['images'][0]['has_data']
    packed=missing['append_packed_image']['images'][0]
    assert packed['packed'] and packed['size']==[4,4] and packed['pixels']==[1,0,0,1]
    p=missing['packed_library']['objects'][0];assert p['linked_packed'] and not p['editable']
    override=next(o for o in changed['override']['objects'] if o['override'])
    near(override['first_z'],0.3);assert override['location']==[0,0,0.75]
    near(override['reference_location'][0],0.2)
    absent_override=missing['override']['objects'][0]
    assert absent_override['override'] and absent_override['vertices']==0 and absent_override['mesh_missing']
    assert probe['original_sources_restored'] and probe['child_processes']==17
    assert all(sha(exp/name)==value for name,value in probe['fixture_sha256'].items())
    final=read(RESEARCH/'evidence/catalog_live_final_state_5_2_0.json')
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['research_names'].values())
    figures={}
    for page in PAGES:
        data=read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in data['images']))
        assert not any(n.endswith('.svg') for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entries[page]={'page':page,'sha256':data['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'09B','reviewed_on':DATE,
            'figure_count':len(data['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in data['headings']],
            'notes':'CATALOG_PACKING_READING.md','documentation_scope':'Entire text and seven rasters inspected; transparent light diagram also viewed over white.',
            'api_evidence':['evidence/catalog_api_5_2_0.json','evidence/catalog_persistence_5_2_0.json'],
            'render_validation':'No renders: independent saved-file opens, data ownership, missing-source and numeric image checks.',
            'pending':['Browser catalog parsing/display/save/merge and drag/drop policy; actual library Pack operator vs low-level packed-ID path; nested libraries, full packaging, relocation/unpack, resync/animation.']}
    for page in ('files/linked_libraries/link_append.html','files/linked_libraries/library_overrides.html'):
        entries[page]['follow_up_evidence_09B']='evidence/catalog_persistence_5_2_0.json: selected source-change and save/reopen/absence checks; not full relocation/resync validation.'
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(e.get('text_read')=='entire article' for e in entries.values())
    ledger['completed_close_reviews']=sum(e['status']=='documentation_reviewed' for e in entries.values())
    assert ledger['text_read_pages']==144 and ledger['completed_close_reviews']==131
    ledger['batches']['09B']='complete bounded catalog/packing study: 4 new full articles, 7 figures, 5 original fixtures across 17 isolated Blender processes, 2 cards, no renders; Browser publication/nested/full packaging still pending'
    ledger['next_action']='07A: curve bevel/taper and Curve-to-Mesh prerequisites for editable pipes, trim and stems, using bounded geometry diagnostics. Retain advanced libraries/Browser and other listed work pending.'
    files=['scripts/knowledge/research/'+n+'.py' for n in ['library_persistence_worker','run_library_persistence','checkpoint_catalog','build_catalog_metadata']]
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    assert sum(map(len,figures.values()))==7
    manifest={'batch':'09B','observed_on':DATE,'runtime':probe['baseline']['link']['version'],
        'source_sha256':{p:sha(ROOT/p) for p in files},
        'manual_source_sha256':{p:entries[p]['sha256'] for p in PAGES},
        'source_figures_reviewed':figures,'source_figure_occurrences':7,'unique_source_figures_reviewed':7,
        'figure_white_composite':{'path':(exp/'catalog_figure_white.png').relative_to(ROOT).as_posix(),'sha256':sha(exp/'catalog_figure_white.png')},
        'evidence_sha256':sha(evidence),'api_sha256':sha(RESEARCH/'evidence/catalog_api_5_2_0.json'),
        'fixture_sha256':probe['fixture_sha256'],
        'log_sha256':{p.name:sha(p) for p in exp.glob('*.log')},
        'child_processes':17,'render_invocations':0,'live_final_state':final,
        'execution':'Installed Blender executable discovered read-only via MCP; isolated --background --factory-startup --disable-autoexec processes; live project never saved/opened.',
        'limits':['One triangle Mesh, one material/image node, external 4x4 PNG and catalog UUID; five clients; baseline/source-change/source-absent opens.',
                  'No Browser/CDF-service resolution or publishing, nested libraries, cache/movie/animation/relocation/unpack/full packaging certificate.',
                  'Pack is low-level libraries.load(link=True, pack=True), not the separate File Pack Linked Libraries operator.',
                  'Override scene deliberately recorded both linked reference and override memberships; no production duplicate-removal implementation.',
                  'Denied extension-cache writes and Material.use_nodes future-deprecation warnings retained in logs; all processes exited zero.']}
    inventory=[json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()]
    priority={p['page'] for p in inventory if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items())
    complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='09B',full_text_articles=144,text_and_figures_articles=131,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,
        initial_priority_reading_percent=round(full/len(priority)*100,2),cards=48,
        physical_renderer_invocations_this_batch=0,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 17 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==48
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    assert progress['actual_render_invocations']==139 and progress['final_display_png_outputs']==145
    write(RESEARCH/'reading_ledger.json',ledger);write(RESEARCH/'evidence/catalog_manifest_5_2_0.json',manifest)
    write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    print(json.dumps({'full_text':144,'text_and_figures':131,'priority_text':full,'priority_figures':complete,
                      'priority_percent':progress['initial_priority_reading_percent'],'cards':48,'child_processes':17}))


if __name__=='__main__':main()
