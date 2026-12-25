"""Persist explicit 04B reviews, pending SVGs and inspected render evidence."""
from pathlib import Path
import ast
import json
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

REVIEWS = {
    'render/shader_nodes/shader/glass.html':['Standalone Glass render/distributions, Thin Film, caustic/shadow optimization'],
    'render/shader_nodes/shader/transparent.html':['Film alpha/compositing, layered limits, engine differences'],
    'render/shader_nodes/shader/refraction.html':['Standalone Refraction and Fresnel-combined rendering'],
    'render/shader_nodes/shader/volume_absorption.html':['Measured transmittance/thickness/density, nested interiors, engine differences'],
    'render/materials/components/surface.html':['General BSDF combinations beyond selected comparisons'],
    'render/materials/components/volume.html':['Scattering/multiple scattering, smoke/fire, bounded fog, complex nested geometry'],
    'render/cycles/material_settings.html':['Emission sampling, bump correction, volume sampling performance; true/adaptive displacement later'],
    'render/eevee/material_settings.html':['All EEVEE rendered appearance/performance; assignment/schema only in this batch'],
    'render/cycles/render_settings/light_paths.html':['Convergence/path-budget optimization, alpha passes, caustics/filter/clamp/Fast GI comparisons'],
    'render/cycles/optimizations/reducing_noise.html':['Noise/performance benchmarks, portals, shadow-ray shader substitution, emission sampling and denoising comparisons'],
    'render/shader_nodes/output/material.html':['EEVEE explicit Thickness appearance, multiple engine targets and alpha passes'],
}


def main():
    path = RESEARCH/'reading_ledger.json'
    ledger = read(path)
    entries = {p['page']:p for p in ledger['pages']}
    figure_hashes, svg_pending = {},{}
    for page,pending in REVIEWS.items():
        extracted = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names = list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
        reviewed = [n for n in names if not n.endswith('.svg')]
        svg = [n for n in names if n.endswith('.svg')]
        figure_hashes[page] = {n:sha(SOURCE/'_images'/n) for n in reviewed}
        if svg:
            svg_pending[page] = {n:sha(SOURCE/'_images'/n) for n in svg}
        entries[page] = {'page':page,'sha256':extracted['source_sha256'],
            'status':'text_read_figure_review_incomplete' if svg else 'documentation_reviewed',
            'text_read':'entire article','batch':'04B',
            'figure_count':len(extracted['images']),'unique_figure_count':len(names),
            'figures_reviewed':reviewed,'figures_pending':svg,
            'sections_read':[h['text'] for h in extracted['headings']],
            'notes':'GLASS_READING.md',
            'documentation_scope':'Entire text and all raster figures read; listed SVGs remain visually unreviewed. External linked resources not included.',
            'api_evidence':['evidence/glass_rna_5_2_0.json','evidence/glass_probe_5_2_0.json'],
            'render_evidence':'evidence/glass_renders_5_2_0.json',
            'render_validation':'Selected Cycles Principled/Transparent/Absorption cases only. EEVEE and standalone Glass/Refraction node appearance not rendered.',
            'pending':(['Visual review of supplied SVG diagrams; viewer unsupported and Node/browser tool kernel initialization failed'] if svg else [])+pending}
    ledger['pages'] = sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages'] = sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews'] = sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['04B'] = 'complete bounded glass/transparency batch: 11 new whole-text articles, all raster figures, 10 Cycles comparisons, 4 cards; 4 articles retain SVGs pending'
    ledger['next_action'] = '04C: fabric/sheen/translucency and normal-map material prerequisites; retain SVG, EEVEE appearance, caustic and true/adaptive displacement checks pending.'
    write(path,ledger)
    manifest_path = RESEARCH/'evidence/glass_renders_5_2_0.json'
    manifest = read(manifest_path)
    source_paths = ['src/vrecon/scene/manual_glass.py','src/vrecon/scene/manual_construction.py','src/vrecon/scene/manual_materials.py']
    manifest['source_sha256'] = {p:sha(ROOT/p) for p in source_paths}
    manifest['execution'] = 'Unchanged ResearchScene class, sphere and graph_record functions extracted by AST and concatenated with glass module after removing project imports; code directly submitted to Blender MCP.'
    manifest['source_figures_reviewed'] = figure_hashes
    manifest['source_figures_pending'] = svg_pending
    root = GENERATED/'experiments/glass_04'
    manifest['comparisons_reviewed'] = {p.name:sha(p) for p in root.glob('*comparison.png')}
    manifest['source_inspection_sheets'] = {p.name:sha(p) for p in root.glob('source_*.png')}
    manifest['limits'] = ['Cycles CPU diagnostic renders only; no film benchmark or production presets.',
        'Caustics both off; transmitted shadows/illumination are not physically certified.',
        'All samples 48 with denoising; no convergence/performance study.',
        'Explicit EEVEE Thickness connection checked as API state, not EEVEE rendered behavior.',
        'Open plane has an unpaired interface; Thin Wall sphere intentionally changes the optical model.',
        'Open-mesh signed-volume fields are not physical volume.']
    for record in manifest['records']:
        image_path = Path(record['image'])
        if not image_path.is_absolute():
            image_path = ROOT/image_path
        record['image'],record['sha256'] = image_path.relative_to(ROOT).as_posix(),sha(image_path)
    write(manifest_path,manifest)
    probe_path = RESEARCH/'evidence/glass_probe_5_2_0.json'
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
    progress = {'date':'2026-12-05','last_batch':'04B','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],
        'initial_priority_full_text_articles':full,'initial_priority_text_and_figures_articles':figures,
        'initial_priority_reading_percent':round(full/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'cards':len(cards),'overall_completion_percent':None,
        'reason':'Page coverage is not weighted work completion; verification, remaining recipes, synthesis and a production retrieval/MCP system remain unfinished.'}
    write(RESEARCH/'evidence/progress_2026_12_05.json',progress)
    assert len(cards)==20 and len(manifest['records'])==10
    assert len(manifest['comparisons_reviewed'])==3 and len(svg_pending)==4
    for p in cards:
        assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    for p in [ROOT/source_paths[0],Path(__file__),RESEARCH/'make_comparisons.py']:
        ast.parse(p.read_text(encoding='utf-8'))
    assert len(entries)==len(ledger['pages'])
    print(json.dumps(progress,indent=2))


if __name__ == '__main__':
    main()
