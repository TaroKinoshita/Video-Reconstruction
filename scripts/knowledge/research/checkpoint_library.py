"""Publish the bounded 09A asset/library checkpoint after explicit inspections."""
import ast
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE='2026-12-06'
PAGES=['files/asset_libraries/introduction.html','files/linked_libraries/link_append.html',
       'files/linked_libraries/library_overrides.html']


def main():
    ledger=read(RESEARCH/'reading_ledger.json');entries={p['page']:p for p in ledger['pages']}
    root=GENERATED/'experiments/library_09'
    prior_path=root/'prior_review_records.json'
    if not prior_path.exists():write(prior_path,{p:entries[p] for p in PAGES if p in entries})
    prior=read(prior_path);figures={}
    for p in PAGES:
        data=read(GENERATED/'pages'/Path(p).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in data['images']))
        assert not any(n.endswith('.svg') for n in names)
        figures[p]={n:sha(SOURCE/'_images'/n) for n in names}
        entry={'page':p,'sha256':data['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'09A','reviewed_on':DATE,
            'figure_count':len(data['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in data['headings']],
            'notes':'LIBRARY_READING.md','documentation_scope':'Entire text and both supplied rasters inspected.',
            'api_evidence':['evidence/library_api_5_2_0.json','evidence/library_probe_5_2_0.json'],
            'render_validation':'No renders: identity, editability and actual mode attempt are data-level checks.',
            'pending':['Catalog/browser publishing, nested/indirect library chains, packing/images, source reload/relocate and save/reopen persistence; animation/resync/remote libraries not tested.']}
        if p in prior:entry['prior_review_record']=prior[p]
        entries[p]=entry
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(p.get('text_read')=='entire article' for p in entries.values())
    ledger['completed_close_reviews']=sum(p['status']=='documentation_reviewed' for p in entries.values())
    ledger['batches']['09A']='complete bounded asset/ownership study: 3 new full articles, 2 raster figures, 13 data-level cases plus asset lifecycle checks, 2 cards, no renders; publishing/persistence/nested dependencies pending'
    ledger['next_action']='09B: Asset Browser/catalogs/import methods, dependency packaging and source/persistence audit with bounded original fixtures. Continue pending advanced modeling/GN/Cycles/Cloth and SVG work later.'
    assert len(prior)==0 and ledger['text_read_pages']==140 and ledger['completed_close_reviews']==127
    probe_path=RESEARCH/'evidence/library_probe_5_2_0.json';probe=read(probe_path);c=probe['cases']
    assert c['append']['edit_seen_by_other_object']==0.25 and c['append']['shared_mesh']
    assert not c['unique_mesh']['shared_mesh'] and c['unique_mesh']['shared_material']
    assert c['reuse_enabled_from_start']=={'same_collection':False,'same_object':False,'same_mesh':True,'same_material':True}
    assert c['indirect_make_local_attempt']['object']['library'] is not None
    assert c['local_dependencies']['linked_original_z']==0 and c['local_dependencies']['local_vertex_z']==0.5
    assert all(c['local_dependencies'][k]['library'] is None for k in ['object','mesh','material'])
    assert c['override_edit']['source_location']==[0,0,0] and c['override_edit']['location']==[0,0,0.75]
    assert c['override_edit']['edit_mode_operator_poll'] and 'not editable' in c['override_edit']['edit_mode_error']
    final=probe['final_state'];assert final['original_ids_retained'] and not any(final['new_datablocks'].values())
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    files=['src/vrecon/scene/manual_library.py','scripts/knowledge/research/checkpoint_library.py',
           'scripts/knowledge/research/build_library_metadata.py']
    for p in files:ast.parse((ROOT/p).read_text(encoding='utf-8'))
    manifest={'batch':'09A','observed_on':DATE,'runtime':probe['version'],
        'source_sha256':{p:sha(ROOT/p) for p in files},
        'manual_source_sha256':{p:entries[p]['sha256'] for p in PAGES},
        'source_figures_reviewed':figures,'unique_source_figures_reviewed':2,
        'fixture':{'path':(root/'original_fixture.blend').relative_to(ROOT).as_posix(),
                   'sha256':sha(root/'original_fixture.blend'),'original_content':True},
        'probe_sha256':sha(probe_path),'api_sha256':sha(RESEARCH/'evidence/library_api_5_2_0.json'),
        'final_state':final,'render_invocations':0,'physical_probe_runs':3,
        'initial_trial':'evidence/library_initial_trial_5_2_0.json',
        'execution':'Direct complete source submitted via Blender MCP; explicit new-ID set cleanup between phases; original file never saved/opened.',
        'limits':['One original static two-object, one shared mesh/material collection. No images/nodes/rig/animation/scene systems.',
                  'No source reload, persistent save/reopen, resync, nested library, packaging/catalog/UI/remote-library validation.',
                  'Initial corrected trial excluded from final claims; expected linked-Mesh Edit Mode error is retained as final evidence.']}
    inventory=[json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()]
    priority={p['page'] for p in inventory if p.get('priority') is not None}
    full=sum(p in priority and e.get('text_read')=='entire article' for p,e in entries.items())
    complete=sum(p in priority and e['status']=='documentation_reviewed' for p,e in entries.items())
    progress=read(RESEARCH/'evidence/progress_2026_12_06.json')
    progress.update(last_batch='09A',full_text_articles=140,text_and_figures_articles=127,
        initial_priority_full_text_articles=full,initial_priority_text_and_figures_articles=complete,
        initial_priority_reading_percent=round(full/len(priority)*100,2),cards=46,
        physical_renderer_invocations_this_batch=0,excluded_initial_render_trials_this_batch=0,
        mcp_delivery='Official-source design/static contract plus 15 local card metadata records; no knowledge server, retrieval ranking or provider/model integration.')
    cards=list((RESEARCH/'cards').glob('*.md'));assert len(cards)==46
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    assert progress['actual_render_invocations']==139 and progress['final_display_png_outputs']==145
    write(RESEARCH/'reading_ledger.json',ledger);write(RESEARCH/'evidence/library_manifest_5_2_0.json',manifest)
    write(RESEARCH/'evidence/progress_2026_12_06.json',progress)
    print(json.dumps({'progress':progress,'new_articles':len(PAGES)-len(prior),'figures':2},indent=2))


if __name__=='__main__':main()
