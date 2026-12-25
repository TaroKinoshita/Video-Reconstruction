"""Persist bounded 06B reviews, exact evidence, and deduplicated progress."""
import ast
import json
from pathlib import Path
import cv2
import numpy as np
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE='2026-12-06'
BASE='modeling/geometry_nodes/'
REVIEWS={
 'fields':['Other consumer contexts, Capture/Sample/Statistic execution and field-to-single-value workflows'],
 'point/distribute_points_on_faces':['Deformation/density survivor IDs, normals/slopes, transforms/physical unit scale, zero spacing and performance'],
 'utilities/random_value':['Non-FLOAT modes, negative/duplicate IDs, animation/cross-version identity and statistical quality'],
 'geometry/write/set_id':['Partial selection/default-zero and semantic persistence across upstream regeneration'],
 'geometry/read/id':['Other domains and missing-ID/collision cases beyond the point fixture'],
 'geometry/read/input_index':['Topology and cross-version stability beyond fixed inputs'],
 'instances/rotate_instances':['Nonlocal space/transformed owner/pivot/selection and arbitrary rotation fields'],
 'instances/scale_instances':['Nonlocal space/transformed owner/center/selection and nonuniform fields'],
 'instances/instance_on_points':['Pick/wrapped-index, nested/curve/light cases and arbitrary attribute propagation'],
 'instances/realize_instances':['Depth/selection/nesting/volumes/attribute conflicts and evaluated-geometry extraction'],
 'input/scene/object_info':['Relative/transformed references, source modifiers/nongeometry objects and libraries'],
 'attribute/store_named_attribute':['Other components/domains/types, partial selection, built-in conflicts and attribute collisions'],
 'geometry/operations/delete_geometry':['Other domains/modes, multiple components and animation'],
 'geometry/read/named_attribute':['Actual lookup/Exists/missing-name and domain/type conversions'],
 'utilities/math/compare':['Other types/operations/vector modes/epsilon, angle and datablock comparisons'],
}


def main():
    ledger=read(RESEARCH/'reading_ledger.json');entries={p['page']:p for p in ledger['pages']}
    root=GENERATED/'experiments/scatter_06'
    # Exact pre-batch records were captured before any ledger mutation.
    prior=read(root/'prior_review_records.json')
    assert len(prior)==2
    figure_hashes={}
    for relative,pending in REVIEWS.items():
        page=BASE+relative+'.html'
        extracted=read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names=list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
        assert not any(n.endswith('.svg') for n in names)
        figure_hashes[page]={n:sha(SOURCE/'_images'/n) for n in names}
        review={'page':page,'sha256':extracted['source_sha256'],'status':'documentation_reviewed',
            'text_read':'entire article','batch':'06B','reviewed_on':DATE,
            'figure_count':len(extracted['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'figures_pending':[],
            'sections_read':[h['text'] for h in extracted['headings']],
            'notes':'SCATTER_READING.md','documentation_scope':'Entire text and all supplied raster figures inspected; external linked resources not included.',
            'api_evidence':['evidence/scatter_rna_5_2_0.json','evidence/scatter_probe_5_2_0.json'],
            'render_evidence':'evidence/scatter_renders_5_2_0.json',
            'render_validation':'Selected flat scatter, ID/Index marker and output representation cases only; individual documentation/API/numeric/visual scopes remain in notes.',
            'pending':pending}
        if page in prior:review['prior_review_record']=prior[page]
        entries[page]=review
    ledger['updated_on']=DATE;ledger['pages']=sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages']=sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews']=sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['06B']='complete bounded fields/scatter study: 13 new full-text/figure articles + 2 revisits, 20 rasters, ID/distribution/output probes, 7 renders and 3 cards; advanced domains/identity/space/library/performance remain pending'
    ledger['next_action']='08A: Cloth setup, collision/self-collision and cache prerequisites with small bounded reproducible fixtures; continue recipe metadata, retaining advanced GN/library/Cycles/SVG tasks pending.'
    # Check before publishing any progress counts.
    assert ledger['text_read_pages']==118 and ledger['completed_close_reviews']==105
    assert len(entries)==len(ledger['pages'])
    manifest_path=RESEARCH/'evidence/scatter_renders_5_2_0.json';manifest=read(manifest_path)
    sources=['src/vrecon/scene/manual_scatter.py','src/vrecon/scene/manual_layout.py','src/vrecon/scene/manual_construction.py']
    manifest['source_sha256']={p:sha(ROOT/p) for p in sources}
    manifest['execution']='Unchanged ResearchScene/LayoutScene/update/instance_records extracted by AST; new module project imports removed; concatenated source directly submitted to Blender MCP.'
    manifest['source_figures_reviewed']=figure_hashes
    manifest['comparisons_reviewed']={p.name:sha(p) for p in root.glob('*comparison.png')}
    manifest['final_state']=read(RESEARCH/'evidence/scatter_final_state_5_2_0.json')
    for record in manifest['records']:
        p=Path(record['image'])
        if not p.is_absolute():p=ROOT/p
        record['image'],record['sha256']=p.relative_to(ROOT).as_posix(),sha(p)
    baseline=next(i for i,r in enumerate(manifest['records']) if r['case']=='scatter_poisson')
    a=cv2.imdecode(np.frombuffer((ROOT/manifest['records'][baseline]['image']).read_bytes(),np.uint8),1)
    comparisons={}
    for i,record in enumerate(manifest['records']):
        if record['case'] not in ['scatter_realized','scatter_objects']:continue
        b=cv2.imdecode(np.frombuffer((ROOT/record['image']).read_bytes(),np.uint8),1)
        assert a.shape==b.shape==(400,480,3)
        diff=np.abs(a.astype(np.int16)-b.astype(np.int16))
        comparisons[record['case']]={'records':[baseline,i],'max_absolute_byte_difference':int(diff.max()),
            'mean_absolute_byte_difference':float(diff.mean()),'different_rgb_components':int(np.count_nonzero(diff)),
            'scope':'Fixed-seed denoised display PNG comparison only; not a geometry/identity/performance certificate.'}
    manifest['appearance_comparisons']=comparisons
    manifest['limits']=['Seven actual renders/PNG outputs, CPU four threads, fixed 32 samples, seed 0, CPU OIDN/AgX, 480x400.',
        'Same-runtime static local prototype, flat emitter and fixed six-point identity fixture; no semantic/cross-version/animation guarantee.',
        'Spacing measures centers, not shape collision; density/scale/unit changes and arbitrary slopes/fields remain pending.',
        'Realize node gives geometry inside one Object; Make Instances Real retained active GN until explicit shutdown; separate mesh copies verified locally.',
        'No complete scene, production scatter/collision/LOD system, speed/memory or model-quality improvement claimed.']
    assert len(manifest['records'])==7 and len(manifest['comparisons_reviewed'])==3
    assert sum(len(v) for v in figure_hashes.values())==20
    final=manifest['final_state']
    assert final['scene']=='Scene' and final['filepath']=='' and final['object_count']==3
    assert final['working_space']=='Linear Rec.709' and not any(final['owned_research_blocks'].values())
    probe=read(RESEARCH/'evidence/scatter_probe_5_2_0.json')
    probe.update(observed_on=DATE,source_sha256=manifest['source_sha256'],final_state=final)
    inventory={p['page']:p for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()]}
    priority={p for p,data in inventory.items() if data.get('priority') is not None}
    full=sum(p['page'] in priority and p.get('text_read')=='entire article' for p in ledger['pages'])
    figures=sum(p['page'] in priority and p['status']=='documentation_reviewed' for p in ledger['pages'])
    counts,pngs={},0
    for path in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        data=manifest if path==manifest_path else read(path);records=data.get('records',data.get('renders',[]))
        counts[path.stem]=sum(x.get('render_invocations',1) for x in records)
        pngs+=sum(len(x['display_exports']) if 'display_exports' in x else int(x['image'].endswith('.png')) for x in records)
    cards=list((RESEARCH/'cards').glob('*.md'))
    assert len(cards)==37 and sum(counts.values())==118 and pngs==124
    for p in cards:assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    for p in [ROOT/sources[0],Path(__file__)]:ast.parse(p.read_text(encoding='utf-8'))
    progress={'date':DATE,'last_batch':'06B','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],'initial_priority_full_text_articles':full,
        'initial_priority_text_and_figures_articles':figures,'initial_priority_reading_percent':round(full/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'actual_render_invocations':sum(counts.values()),
        'final_display_png_outputs':pngs,'cards':len(cards),'overall_completion_percent':None,
        'mcp_delivery':'Official-source design/static contract plus 06A/06B local metadata (6 cards); no knowledge server, retrieval ranking or provider/model integration.',
        'reason':'Page coverage is not weighted work completion; requested feature/recipe coverage and production retrieval/MCP remain unfinished.'}
    write(RESEARCH/'reading_ledger.json',ledger);write(manifest_path,manifest)
    write(RESEARCH/'evidence/scatter_probe_5_2_0.json',probe)
    write(RESEARCH/f'evidence/progress_{DATE.replace("-","_")}.json',progress)
    print(json.dumps(progress,indent=2))


if __name__=='__main__':main()
