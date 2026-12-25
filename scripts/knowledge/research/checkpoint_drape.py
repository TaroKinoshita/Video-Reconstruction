"""Persist 08A reading, actual Cloth evidence, retained failed trials and counts."""
import ast
import json
from pathlib import Path
import cv2
import numpy as np
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE='2026-12-06'
REVIEWS={
 'physics/cloth/introduction.html':['Topology/material convergence, deforming/animated mesh interactions, production workflow'],
 'physics/cloth/settings/physical_properties.html':['Pressure/internal springs, mechanical calibration, other bending models and property sweeps'],
 'physics/cloth/settings/shape.html':['Partial/moving pins, sewing/shrink, Dynamic Mesh/rest shape key and character/armature cases'],
 'physics/cloth/settings/collisions.html':['Actual self-contact, tight-fold/high-speed contact, collection/exclusion/clamp/quality/distance sweeps'],
 'physics/cloth/settings/cache.html':['Disk/persistence/reopen, stale invalidation isolation, level changes and editing-current-status research'],
 'physics/cloth/settings/property_weights.html':['Actual structural/shear/bending/shrink group weighting'],
 'physics/cloth/settings/field_weights.html':['Other effectors and field-weight behavior beyond assigning gravity weight'],
 'modeling/modifiers/physics/cloth.html':['Other stack orders, dynamic extraction/rig/shape-key preservation and production detail policy'],
 'physics/cloth/examples.html':['Actual character/wind/animated-goal/Dynamic Paint/internal-pressure examples; no regression blend downloaded'],
 'physics/collision.html':['Other physics systems, collider friction/normal/culling/margins/deformations/collection sweeps'],
 'physics/particles/emitter/cache.html':['Particle-specific editing, disk paths, writable/persistence and cache step cases'],
 'physics/baking.html':['Full bake operator, disk/external/library override/multiple-cache naming/persistence and universal freshness checks'],
}


def main():
    ledger=read(RESEARCH/'reading_ledger.json');entries={p['page']:p for p in ledger['pages']}
    root=GENERATED/'experiments/drape_08';prior=read(root/'prior_review_records.json')
    assert not prior
    figures={}
    for page,pending in REVIEWS.items():
        extracted=read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
        assert not any(n.endswith('.svg') for n in names)
        figures[page]={n:sha(SOURCE/'_images'/n) for n in names}
        entries[page]={'page':page,'sha256':extracted['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'08A','reviewed_on':DATE,
            'figure_count':len(extracted['images']),'unique_figure_count':len(names),'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in extracted['headings']],
            'notes':'DRAPE_READING.md','documentation_scope':'Entire text and all raster figures inspected; external regression files and issue tracker current status not included.',
            'api_evidence':['evidence/drape_rna_5_2_0.json','evidence/drape_probe_5_2_0.json'],
            'render_evidence':'evidence/drape_renders_5_2_0.json',
            'render_validation':'Selected static pins/object contact/memory-cache/time/static-pose cases only. All self-collision off; disk/pressure/character and other settings remain pending.',
            'pending':pending}
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews']=sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['08A']='complete bounded actual Cloth study: 12 new text/figure articles, 15 unique images (18 occurrences), pins/contact/time/memory/static probes, 6 corrected final renders plus 6 retained initial context trials, 3 cards; self-contact/pressure/disk/characters pending'
    ledger['next_action']='08B: isolate actual self-contact in small folded-sheet fixtures and assess collision distances/quality, keeping pressure/internal springs/animated pins/disk persistence and advanced GN/library/Cycles/SVG tasks pending.'
    assert ledger['text_read_pages']==130 and ledger['completed_close_reviews']==117
    sources=['src/vrecon/scene/manual_drape.py','src/vrecon/scene/manual_layout.py','src/vrecon/scene/manual_construction.py']
    hashes={p:sha(ROOT/p) for p in sources}
    manifest_path=RESEARCH/'evidence/drape_renders_5_2_0.json';manifest=read(manifest_path)
    manifest['source_sha256']=hashes
    manifest['execution']='Unchanged ResearchScene/LayoutScene/update extracted by AST; new module project imports removed; submitted directly to Blender MCP. Final renders explicitly override scene/View Layer context.'
    manifest['source_figures_reviewed']=figures
    manifest['unique_source_figures_reviewed']=len({n for names in figures.values() for n in names})
    manifest['comparisons_reviewed']={p.name:sha(p) for p in root.glob('*comparison.png')}
    manifest['final_state']=read(RESEARCH/'evidence/drape_final_state_5_2_0.json')
    for record in manifest['records']:
        p=Path(record['image'])
        if not p.is_absolute():p=ROOT/p
        record['image'],record['sha256']=p.relative_to(ROOT).as_posix(),sha(p)
        assert record['parameters']['frame_before_render']==record['parameters']['frame_after_render']==record['parameters']['frame']
    a,b=[cv2.imdecode(np.frombuffer((ROOT/next(x['image'] for x in manifest['records'] if x['case']==case)).read_bytes(),np.uint8),1) for case in ['cloth_collision','cloth_frozen']]
    assert a.shape==b.shape==(400,480,3)
    difference=np.abs(a.astype(np.int16)-b.astype(np.int16))
    assert difference.max()==0
    manifest['freeze_comparison']={'cases':['cloth_collision','cloth_frozen'],'max_absolute_byte_difference':int(difference.max()),
        'different_rgb_components':int(np.count_nonzero(difference)),
        'scope':'Selected local pose with identical post-simulation display stack/settings, not preserved dynamics.'}
    trial_root=root/'initial_unscoped';trials=read(trial_root/'records.json')
    trial_records=[]
    for record in trials['records']:
        p=Path(record['image']);p=p if p.is_absolute() else ROOT/p
        assert sha(p)==record['sha256']
        trial_records.append({'case':record['case'],'image':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'render_invocations':1})
    issue={'version':'5.2.0 LTS','observed_on':DATE,'trial_render_invocations':6,
        'issue':'Dynamic Cloth appeared flat under scene-argument-only rendering despite deformed evaluated samples; static extraction displayed the pose.',
        'repair':'Explicit temporary scene/View Layer context around render; all corrected final frames and images inspected.',
        'limits':'Context-dependent failure in this session; exact internal renderer/cache cause not isolated. Do not infer a blanket scene-argument bug.',
        'initial_source':(trial_root/'manual_drape.py').relative_to(ROOT).as_posix(),'initial_source_sha256':sha(trial_root/'manual_drape.py'),
        'trial_records':trial_records,'included_in_final_diagnostic_render_counts':False}
    manifest['retained_initial_trial_issue']='evidence/drape_initial_render_issue_5_2_0.json'
    manifest['physical_renderer_invocations_this_batch']=12
    manifest['final_diagnostic_render_invocations_this_batch']=6
    manifest['limits']=['Six final corrected Cycles CPU renders, 4 threads/32 fixed samples/seed 0/CPU OIDN/AgX/480x400; six initial context trials separately retained/excluded from final counts.',
        'Local static Cloth: all self-collision off; no pressure/internal springs/garment/animated pin/disk/reopen/library/physical fabric calibration.',
        'Numeric grids differ from display grid; fixed per-vertex mass does not preserve total mass across resolutions. No convergence or performance benchmark.',
        'Baked and outdated can both be true after rendering; exact invalidating events were not isolated. Checked output/frames/frozen comparison do not certify universal cache freshness.',
        'Static extraction retains selected local mesh pose, not future dynamics/rig/shape-key preservation.']
    assert len(manifest['records'])==6 and len(manifest['comparisons_reviewed'])==3
    assert manifest['unique_source_figures_reviewed']==15 and sum(len(v) for v in figures.values())==18
    final=manifest['final_state']
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['owned_research_blocks'].values())
    probe=read(RESEARCH/'evidence/drape_probe_5_2_0.json')
    probe.update(observed_on=DATE,source_sha256=hashes,final_state=final,
        final_source_probe_revalidated=True,revalidation_scope='Same probe_small function passed again after final render-context source fix; arrays retained from matching earlier successful probe.')
    schema=read(RESEARCH/'evidence/drape_rna_5_2_0.json');schema['settings']['mass']['unit']=final['mass_property_unit']
    inventory={p['page']:p for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()]}
    priority={p for p,data in inventory.items() if data.get('priority') is not None}
    full=sum(p['page'] in priority and p.get('text_read')=='entire article' for p in ledger['pages'])
    complete=sum(p['page'] in priority and p['status']=='documentation_reviewed' for p in ledger['pages'])
    counts,pngs={},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        d=manifest if p==manifest_path else read(p);records=d.get('records',d.get('renders',[]))
        counts[p.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    cards=list((RESEARCH/'cards').glob('*.md'))
    assert len(cards)==40 and sum(counts.values())==124 and pngs==130
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    for p in [ROOT/sources[0],Path(__file__)]:ast.parse(p.read_text(encoding='utf-8'))
    progress={'date':DATE,'last_batch':'08A','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],'initial_priority_full_text_articles':full,
        'initial_priority_text_and_figures_articles':complete,'initial_priority_reading_percent':round(full/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'actual_render_invocations':sum(counts.values()),
        'final_display_png_outputs':pngs,'cards':len(cards),'overall_completion_percent':None,
        'physical_renderer_invocations_this_batch':12,'excluded_initial_render_trials_this_batch':6,
        'mcp_delivery':'Official-source design/static contract plus local 06A/06B/08A metadata (9 cards); no knowledge server, retrieval ranking or provider/model integration.',
        'reason':'Page coverage is not weighted work completion; final-diagnostic counts exclude separately retained failed context trials; broader verification/recipes/production retrieval remain unfinished.'}
    write(RESEARCH/'reading_ledger.json',ledger);write(manifest_path,manifest)
    write(RESEARCH/'evidence/drape_probe_5_2_0.json',probe);write(RESEARCH/'evidence/drape_rna_5_2_0.json',schema)
    write(RESEARCH/'evidence/drape_initial_render_issue_5_2_0.json',issue)
    write(RESEARCH/f'evidence/progress_{DATE.replace("-","_")}.json',progress)
    print(json.dumps(progress,indent=2))


if __name__=='__main__':main()
