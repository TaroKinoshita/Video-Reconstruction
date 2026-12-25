"""Record the completed 03B review; never infer reading from extraction alone.

Run only after completing the named text/figure reviews and render inspection.
The explicit review list below records human-visible work done in this batch.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[3]
RESEARCH = Path(__file__).resolve().parent
GENERATED = ROOT / 'runs/manual_5_2'
SOURCE = Path('C:/Users/kinos/Downloads/blender_manual_v520_en.html')
REVIEWED = {
    'modeling/modifiers/deform/displace.html': ['UV/Object/Global coordinates under transforms; custom normals; RGB vector displacement'],
    'modeling/modifiers/generate/screw.html': ['Axis Object/Object Screw, helices, partial turns, UV stretching, difficult profiles'],
    'modeling/modifiers/generate/skin.html': ['Loose vertices, difficult junctions/graphs, branch smoothing extremes, armature/animation'],
    'modeling/modifiers/generate/curve_to_tube.html': ['Custom profiles/caps, round caps, Auto/Length resampling, UV/material behavior, pre-beveled input'],
    'modeling/geometry_nodes/generate/curve_to_tube.html': ['Embedded node graph field behavior and advanced asset inputs'],
    'modeling/curves/properties/geometry.html': ['Custom bevel/profile, taper mapping/modes, partial sweeps, tilt; arbitrary endpoint conversion'],
    'modeling/curves/properties/shape.html': ['2D fills/holes, twist methods, deform options under transforms'],
    'modeling/modifiers/common_options.html': ['UV seam sampling/fallbacks, object-coordinate parenting, channels/gamma, invert masks'],
    'render/materials/components/displacement.html': ['True shader displacement rendering, adaptive geometry, instance limits and alternate engines'],
    'render/shader_nodes/displacement/displacement.html': ['Object/world space render comparison, bit-depth/interpolation study, non-default normal input'],
    'render/materials/legacy_textures/introduction.html': ['Runtime comparison of noise bases/derivatives/filtering; obsolete UI terms not mapped to modern APIs'],
    'render/materials/legacy_textures/types/clouds.html': ['Hard/color/basis variation and coordinate-scale behavior'],
    'render/materials/legacy_textures/types/blend.html': ['All progression modes runtime-pending'],
    'modeling/meshes/editing/mesh/transform/skin_resize.html': ['Interactive resize operator/context; tested direct per-vertex API and deletion lifetime only'],
    'modeling/curves/structure.html': ['NURBS weights/order/knots, nonautomatic Bezier handles, editing/deformation operators'],
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ledger_path = RESEARCH / 'reading_ledger.json'
    ledger = read(ledger_path)
    by_page = {entry['page']:entry for entry in ledger['pages']}
    review_images = {}
    for page, pending in REVIEWED.items():
        extracted = read(GENERATED / 'pages' / Path(page).with_suffix('.json'))
        image_names = list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
        review_images[page] = {name:digest(SOURCE/'_images'/name) for name in image_names}
        by_page[page] = {
            'page':page, 'sha256':extracted['source_sha256'],
            'status':'documentation_reviewed','text_read':'entire article',
            'figure_count':len(extracted['images']), 'unique_figure_count':len(image_names),
            'figures_reviewed':image_names,'sections_read':[h['text'] for h in extracted['headings']],
            'notes':'SURFACE_READING.md','batch':'03B',
            'documentation_scope':'Entire text and all supplied figures inspected; external linked pages not implied.',
            'api_evidence':['evidence/surface_rna_5_2_0.json','evidence/surface_probe_5_2_0.json'],
            'render_evidence':'evidence/surface_renders_5_2_0.json',
            'render_validation':'Only applicable controlled cases in SURFACE_READING.md were rendered; several pages remain documentation/schema-only.',
            'pending':pending,
        }
    subdivision = by_page['modeling/modifiers/generate/subdivision_surface.html']
    subdivision.setdefault('additional_evidence', {})['03B'] = {
        'reading':'Entire article reread; six figures already reviewed in 02A',
        'api':'evidence/surface_rna_5_2_0.json',
        'geometry':'evidence/surface_probe_5_2_0.json',
        'renders':'evidence/surface_renders_5_2_0.json',
        'pending':'Adaptive rendering/performance and arbitrary topology remain pending',
    }
    ledger['pages'] = sorted(by_page.values(),key=lambda x:x['page'])
    ledger['text_read_pages'] = sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews'] = sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['03B'] = 'complete: 15 new full article/figure reviews, subdivision reread, controlled surface probes and 13 renders; advanced cases pending'
    ledger['next_action'] = 'Batch 04A: Principled/coordinate/Noise/Voronoi material fundamentals; preserve pending true/adaptive displacement for the Cycles batch.'
    write(ledger_path,ledger)
    manifest_path = RESEARCH / 'evidence/surface_renders_5_2_0.json'
    manifest = read(manifest_path)
    manifest.pop('provenance_pending',None)
    manifest.update(schema_version=1,observed_on='2026-12-05',runtime='Blender 5.2.0 LTS')
    source_paths = ['src/vrecon/scene/manual_surfaces.py','src/vrecon/scene/manual_construction.py']
    manifest['source_sha256'] = {p:digest(ROOT/p) for p in source_paths}
    manifest['execution'] = 'Concatenated unchanged ResearchScene AST source and surface module with its project import removed, directly submitted to Blender MCP; no sandbox exec/eval/import bypass.'
    asset = Path('C:/Program Files/Blender Foundation/Blender 5.2/5.2/datafiles/assets/nodes/geometry_nodes_essentials.blend')
    manifest['official_asset_library'] = {'path':str(asset),'sha256':digest(asset),'groups_requested':['Curve to Tube']}
    for item in manifest['renders']:
        path = Path(item['image'])
        if not path.is_absolute():
            path = ROOT / path
        item['image'] = path.relative_to(ROOT).as_posix()
        item['sha256'] = digest(path)
    root = GENERATED/'experiments/surfaces_03'
    manifest['comparisons_reviewed'] = {p.name:digest(p) for p in root.glob('*comparison.png')}
    manifest['source_noise_contact_sheet'] = {'path':'runs/manual_5_2/experiments/surfaces_03/source_noise_bases.png','sha256':digest(root/'source_noise_bases.png'),'kind':'Third-party source-image inspection aid, not an original diagnostic render'}
    manifest['source_figures_reviewed'] = review_images
    manifest['geometry_limits'] = ['Viewport evaluated metrics; ordinary subdivision render levels match viewport.',
        'Open/nonmanifold signed volumes are not physical volume.',
        'Curve self instance records from inherited helper do not establish independent editable props.',
        'Presentation aligns each specimen minimum to ground; this does not preserve absolute height comparisons.']
    manifest['final_live_state'] = {'scene':'Scene','filepath':'','objects':3,'research_scenes':[],'research_datablocks':[],
        'observed_via':'Blender MCP after all probes/renders; objects/meshes/curves/textures/materials/node_groups/lights/cameras/worlds checked'}
    write(manifest_path,manifest)
    probe_path = RESEARCH / 'evidence/surface_probe_5_2_0.json'
    probe = read(probe_path)
    probe['source_sha256'] = manifest['source_sha256']
    probe['observed_on'] = '2026-12-05'
    write(probe_path,probe)
    inventory = {p['page']:p for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()]}
    priority = {page for page,data in inventory.items() if data.get('priority') is not None}
    full_priority = sum(p['page'] in priority and p.get('text_read')=='entire article' for p in ledger['pages'])
    complete_priority = sum(p['page'] in priority and p['status']=='documentation_reviewed' for p in ledger['pages'])
    cards = sorted((RESEARCH/'cards').glob('*.md'))
    counts = {}
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        data = read(p)
        counts[p.stem] = len(data.get('records',data.get('renders',[])))
    progress = {'date':'2026-12-05','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],
        'initial_priority_full_text_articles':full_priority,'initial_priority_text_and_figures_articles':complete_priority,
        'initial_priority_reading_percent':round(full_priority/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'cards':len(cards),
        'overall_completion_percent':None,
        'reason':'Page coverage is not weighted work completion; verification, remaining cards, synthesis, retrieval and the production knowledge system are unfinished.'}
    write(RESEARCH/'evidence/progress_2026_12_05.json',progress)
    assert len(cards)==12
    assert all(len(p.read_text(encoding='utf-8').splitlines())<=30 for p in cards)
    assert len(manifest['renders'])==13
    assert len(manifest['comparisons_reviewed'])==4
    print(json.dumps(progress,indent=2))


if __name__ == '__main__':
    main()
