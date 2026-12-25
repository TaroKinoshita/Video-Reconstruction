"""Persist 06A reading/probe/render evidence and independently computed counts."""
import ast
import json
from pathlib import Path
import cv2
import numpy as np
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE='2026-12-06'
REVIEWS={
 'scene_layout/object/origin.html':['Operator modes, shape keys/shared meshes/parented rebasing and center-of-mass cases'],
 'scene_layout/object/properties/transforms.html':['Delta channels, other rotation modes/dimensions, animation/constraints and other lock channels'],
 'scene_layout/object/editing/duplicate.html':['Actual duplicate operator/preferences, Actions and non-mesh dependencies; explicit data copies tested only'],
 'scene_layout/object/editing/duplicate_linked.html':['Actual duplicate-linked operator, Action behavior and external-library duplicates'],
 'scene_layout/object/editing/parent.html':['Bone/vertex/relative/constraints/singular transforms, parent operators; bake repair for sheared unparenting'],
 'scene_layout/collections/introduction.html':['Multiple-scene relationships, tags and more complex nested membership'],
 'scene_layout/collections/collections.html':['Visibility/View Layer/exclusion/holdout/indirect combinations, exporters/Line Art/custom properties and menu operators'],
 'scene_layout/object/properties/instancing/collection.html':['Recursive/external-library/animated instances and larger placements'],
 'scene_layout/object/editing/relations/make_single_user.html':['Actual single-user operator, dependencies beyond explicit mesh/material copies'],
 'scene_layout/object/editing/apply.html':['Multi-user/negative scale/children/rigs, deltas/visual mesh/visual objects/Parent Inverse Apply; advanced recursive realization'],
}
REVISITS={
 'scene_layout/object/origin.html':'CONSTRUCTION_READING.md',
 'scene_layout/object/editing/duplicate_linked.html':'CONSTRUCTION_READING.md',
 'scene_layout/object/editing/apply.html':'PREREQUISITES_READING.md',
}


def main():
    ledger=read(RESEARCH/'reading_ledger.json');entries={p['page']:p for p in ledger['pages']}
    figure_hashes={}
    for page,pending in REVIEWS.items():
        extracted=read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
        assert not any(n.endswith('.svg') for n in names)
        figure_hashes[page]={n:sha(SOURCE/'_images'/n) for n in names}
        prior=entries.get(page)
        entries[page]={'page':page,'sha256':extracted['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'06A','reviewed_on':DATE,
            'figure_count':len(extracted['images']),'unique_figure_count':len(names),'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in extracted['headings']],'notes':'LAYOUT_READING.md',
            'documentation_scope':'Entire text and all 20 batch raster figures inspected. Source Venn labels overprinted; use article text and probe for semantics. External demo/library files not fetched.',
            'api_evidence':['evidence/layout_rna_5_2_0.json','evidence/layout_probe_5_2_0.json'],
            'render_evidence':'evidence/layout_renders_5_2_0.json',
            'render_validation':'Selected door pivot/shared-mesh/local collection-realization controls only. Ordinary parenting/origin/scale/membership/shear checked numerically, not a render for every operation.',
            'pending':pending}
        if page in REVISITS:
            entries[page]['earlier_review_references']=[{'notes':REVISITS[page],
                'counting':'Previously full-text/figure reviewed; 06A is a revisit, not an additional article.'}]
        if prior and prior.get('batch')!='06A':
            entries[page]['prior_review_record']=prior
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews']=sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['06A']='complete bounded organization study: 7 new full text/figure reviews + 3 revisits, 20 figures, numeric identity/transform/hierarchy probes, 6 renders and 3 cards; advanced/library/animation scopes pending'
    ledger['next_action']='06B: procedural placement/instancing/random variation and realization prerequisites; retain broader libraries/Cloth and advanced Cycles/SVG work pending. Continue metadata normalization without claiming a deployed MCP server.'
    write(RESEARCH/'reading_ledger.json',ledger)
    path=RESEARCH/'evidence/layout_renders_5_2_0.json';manifest=read(path)
    sources=['src/vrecon/scene/manual_layout.py','src/vrecon/scene/manual_construction.py']
    manifest['source_sha256']={p:sha(ROOT/p) for p in sources}
    manifest['execution']='Unchanged ResearchScene extracted by AST and concatenated with new module excluding its project import; directly submitted to Blender MCP.'
    manifest['source_figures_reviewed']=figure_hashes
    experiment=GENERATED/'experiments/layout_06'
    manifest['comparisons_reviewed']={p.name:sha(p) for p in experiment.glob('*comparison.png')}
    for record in manifest['records']:
        p=Path(record['image'])
        if not p.is_absolute():p=ROOT/p
        record['image'],record['sha256']=p.relative_to(ROOT).as_posix(),sha(p)
    images=[cv2.imdecode(np.frombuffer((ROOT/manifest['records'][i]['image']).read_bytes(),np.uint8),1) for i in [4,5]]
    assert all(im is not None and im.shape==(400,480,3) for im in images)
    difference=np.abs(images[0].astype(np.int16)-images[1].astype(np.int16))
    manifest['instance_real_comparison']={'records':[4,5],'decoded_rgb_max_absolute_byte_difference':int(difference.max()),
        'different_rgb_components':int(np.count_nonzero(difference)),
        'scope':'Same fixed-seed/settings local two-mesh fixture; appearance equality does not prove data independence.'}
    assert difference.max()==0
    manifest['final_state']=read(RESEARCH/'evidence/layout_final_state_5_2_0.json')
    manifest['limits']=['Six actual Cycles CPU renders, 4 threads, 32 fixed samples, seed 0, CPU OIDN/AgX, 480x400.',
        'Local static fixtures only; no external libraries, bone/vertex/Action/constraints/recursive realization certification.',
        'Door dimensions and rotations are diagnostic choices, not manual building specifications or production presets.',
        'Image equality is not independent object/mesh identity; numerical/API probes establish selected data relationships.',
        'No speed/memory or general reconstruction-quality improvement measured.']
    write(path,manifest)
    probe_path=RESEARCH/'evidence/layout_probe_5_2_0.json';probe=read(probe_path)
    probe.update(observed_on=DATE,source_sha256=manifest['source_sha256'],final_state=manifest['final_state'])
    write(probe_path,probe)
    inventory={p['page']:p for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()]}
    priority={page for page,data in inventory.items() if data.get('priority') is not None}
    full=sum(p['page'] in priority and p.get('text_read')=='entire article' for p in ledger['pages'])
    figures=sum(p['page'] in priority and p['status']=='documentation_reviewed' for p in ledger['pages'])
    counts,pngs={},0
    for path in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        data=read(path);records=data.get('records',data.get('renders',[]))
        counts[path.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    cards=list((RESEARCH/'cards').glob('*.md'))
    progress={'date':DATE,'last_batch':'06A','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],'initial_priority_full_text_articles':full,
        'initial_priority_text_and_figures_articles':figures,'initial_priority_reading_percent':round(full/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'actual_render_invocations':sum(counts.values()),
        'final_display_png_outputs':pngs,'cards':len(cards),'overall_completion_percent':None,
        'mcp_delivery':'Official-source design/static contract plus 3 local 06A card metadata records; no knowledge server, retrieval ranking or provider/model integration.',
        'reason':'Page coverage is not weighted work completion; requested feature/recipe coverage and production retrieval/MCP remain unfinished.'}
    write(RESEARCH/f'evidence/progress_{DATE.replace("-","_")}.json',progress)
    assert ledger['text_read_pages']==105 and ledger['completed_close_reviews']==92
    assert sum(counts.values())==111 and pngs==117 and len(cards)==34
    assert len(manifest['records'])==6 and len(manifest['comparisons_reviewed'])==3
    assert sum(len(v) for v in figure_hashes.values())==20
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    for p in [ROOT/sources[0],Path(__file__),RESEARCH/'build_layout_metadata.py']:ast.parse(p.read_text(encoding='utf-8'))
    final=manifest['final_state']
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['owned_research_blocks'].values())
    print(json.dumps(progress,indent=2))


if __name__=='__main__':main()
