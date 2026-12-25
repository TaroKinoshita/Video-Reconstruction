"""Persist the explicit 04A reading/inspection checkpoint, not inferred coverage."""
from pathlib import Path
import ast
import hashlib
import json
import os
from tempfile import NamedTemporaryFile

RESEARCH = Path(__file__).resolve().parent
ROOT = RESEARCH.parents[2]
GENERATED = ROOT/'runs/manual_5_2'
SOURCE = Path('C:/Users/kinos/Downloads/blender_manual_v520_en.html')
REVIEWS = {
    'render/shader_nodes/textures/voronoi.html':['Numeric feature/metric/normalize evaluation; rare F2 range; precision cases; fractal modes; transform/UV/engine cases'],
    'render/shader_nodes/textures/white_noise.html':['Shader numeric distribution, signed-zero/precision reproduction, temporal/engine behavior'],
    'render/shader_nodes/input/object_info.html':['Random persistence across rebuilds/renames; arbitrary instancing methods; pass indices and Alpha output'],
    'render/shader_nodes/input/uv_map.html':['Actual rendered map selection, missing-name fallback, instancer behavior, seams'],
    'render/shader_nodes/utilities/vector/vector_math.html':['Numeric shader validation of operations and CPU/GPU precision; unsupported combinations'],
    'render/shader_nodes/utilities/vector/separate_xyz.html':['Rendered coordinate-axis isolation; schema only in this batch'],
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    with NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                            dir=path.parent, prefix=f'.{path.name}.', suffix='.tmp', delete=False) as staged:
        temporary = Path(staged.name)
        try:
            json.dump(data, staged, indent=2, ensure_ascii=False)
            staged.write('\n')
            staged.close()
            os.replace(temporary, path)
        finally:
            staged.close()
            temporary.unlink(missing_ok=True)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ledger_path = RESEARCH/'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {p['page']:p for p in ledger['pages']}
    figure_hashes = {}
    for page,pending in REVIEWS.items():
        extracted = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names = list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
        entries[page] = {'page':page,'sha256':extracted['source_sha256'],
            'status':'documentation_reviewed','text_read':'entire article','batch':'04A',
            'figure_count':len(extracted['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'sections_read':[h['text'] for h in extracted['headings']],
            'notes':'MATERIAL_READING.md',
            'documentation_scope':'Entire article and all supplied figures read; linked external pages/models not included.',
            'api_evidence':['evidence/material_rna_5_2_0.json','evidence/material_probe_5_2_0.json'],
            'render_evidence':'evidence/material_renders_5_2_0.json',
            'render_validation':'Selected coordinate/cell-border/shared-material comparisons only. White Noise, UV Map and Separate XYZ have no new renderer-output validation.',
            'pending':pending}
        figure_hashes[page] = {n:sha(SOURCE/'_images'/n) for n in names}
    page = 'render/shader_nodes/shader/principled.html'
    extracted = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
    names = list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
    rasters = [n for n in names if not n.endswith('.svg')]
    entry = entries[page]
    entry['status'] = 'text_read_figure_review_incomplete'
    entry['figures_reviewed'] = rasters
    entry['pending'] = ['Visual review of the two supplied SVG layer diagrams (current image viewer unsupported; not counted complete)',
        'Transparent/thin-wall, SSS, anisotropy, sheen, emission, thin-film, alternate-engine and production validation']
    entry['additional_evidence'] = {'04A':{'reading':'Entire text reread; all 30 raster figures reviewed, 2 SVGs pending',
        'notes':'MATERIAL_READING.md','rna':'evidence/material_rna_5_2_0.json',
        'renders':'evidence/material_renders_5_2_0.json',
        'scope':'Matched metallic/roughness/dielectric/coat comparisons only'}}
    figure_hashes[page] = {n:sha(SOURCE/'_images'/n) for n in rasters}
    ledger['pages'] = sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages'] = sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews'] = sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['04A'] = 'complete bounded material-fundamentals batch: 6 new article/figure reviews, 23 additional Principled raster figures, 10 renders and 4 cards; 2 Principled SVGs and advanced modes pending'
    ledger['next_action'] = '04B: glass/transmission/thin-wall, material surface settings and appropriate geometry; retain SVG layer diagrams and advanced layer/engine tests explicitly pending.'
    write(ledger_path,ledger)
    manifest_path = RESEARCH/'evidence/material_renders_5_2_0.json'
    manifest = read(manifest_path)
    sources = ['src/vrecon/scene/manual_materials.py','src/vrecon/scene/manual_construction.py']
    manifest['source_sha256'] = {p:sha(ROOT/p) for p in sources}
    manifest['execution'] = 'Unchanged ResearchScene class extracted with AST and concatenated with material module after removing its project import; directly submitted to Blender MCP.'
    manifest['source_figures_reviewed'] = figure_hashes
    manifest['source_figures_pending'] = [n for n in names if n.endswith('.svg')]
    root = GENERATED/'experiments/materials_04'
    manifest['comparisons_reviewed'] = {p.name:sha(p) for p in root.glob('*comparison.png')}
    manifest['source_inspection_sheets'] = {p.name:sha(p) for p in root.glob('source_*.png')}
    manifest['limits'] = ['Small CPU/Cycles comparisons, not production presets or film-quality evidence.',
        'Cell material is color/Bump on one slab; it creates no separate tiles or geometric grout.',
        'Object coordinate scaling evidence assumes owner scale 1 with dimensions in the mesh.',
        'UV Map, White Noise and Separate XYZ did not receive new shader-output rendering.',
        'Object Info Random persistence under rebuilds was not tested.']
    for record in manifest['records']:
        path = Path(record['image'])
        if not path.is_absolute():
            path = ROOT/path
        record['image'],record['sha256'] = path.relative_to(ROOT).as_posix(),sha(path)
    write(manifest_path,manifest)
    probe_path = RESEARCH/'evidence/material_probe_5_2_0.json'
    probe = read(probe_path)
    probe.update(observed_on='2026-12-05',source_sha256=manifest['source_sha256'])
    write(probe_path,probe)
    inventory = {p['page']:p for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()]}
    priority = {page for page,data in inventory.items() if data.get('priority') is not None}
    full = sum(p['page'] in priority and p.get('text_read')=='entire article' for p in ledger['pages'])
    figures = sum(p['page'] in priority and p['status']=='documentation_reviewed' for p in ledger['pages'])
    counts = {}
    for path in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        data = read(path)
        counts[path.stem] = len(data.get('records',data.get('renders',[])))
    cards = list((RESEARCH/'cards').glob('*.md'))
    progress = {'date':'2026-12-05','last_batch':'04A','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],
        'initial_priority_full_text_articles':full,'initial_priority_text_and_figures_articles':figures,
        'initial_priority_reading_percent':round(full/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'cards':len(cards),'overall_completion_percent':None,
        'reason':'Page coverage is not weighted work completion; remaining verification, recipes, synthesis and a production retrieval/MCP system remain unfinished.'}
    write(RESEARCH/'evidence/progress_2026_12_05.json',progress)
    assert len(cards)==16 and len(manifest['records'])==10
    assert len(manifest['comparisons_reviewed'])==4 and len(rasters)==30
    for path in cards:
        assert len(path.read_text(encoding='utf-8').splitlines())<=30,path
    for path in [ROOT/sources[0],Path(__file__),RESEARCH/'make_comparisons.py']:
        ast.parse(path.read_text(encoding='utf-8'))
    assert len(entries)==len(ledger['pages'])
    print(json.dumps(progress,indent=2))


if __name__ == '__main__':
    main()
