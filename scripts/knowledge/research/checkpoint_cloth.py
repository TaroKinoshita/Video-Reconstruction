"""Persist explicit 04C reading, fixture and inspected-render evidence."""
from pathlib import Path
import ast
import json
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

REVIEWS = {
    'render/shader_nodes/shader/sheen.html':['Standalone Sheen distributions, actual fibers, EEVEE/production behavior'],
    'render/shader_nodes/shader/translucent.html':['Measured transmittance, layered sheets, thickness/engine behavior'],
    'render/shader_nodes/displacement/normal_map.html':['Transformed/deformed/mirrored UVs, object/world spaces, seams, true displacement Original/Displaced basis'],
    'render/shader_nodes/input/tangent.html':['Radial/UV anisotropy rendering; schema and source figure only here'],
    'render/shader_nodes/textures/image.html':['Other projections/extensions/filtering/alpha behavior, movies, cross-platform/OCIO sampling'],
    'editors/image/image_settings.html':['Alpha associations, precision/filtering, painting/seam margins, packing and movie behavior'],
    'render/shader_nodes/shader/mix.html':['General layered-energy behavior beyond the selected diffuse-transmission diagnostic'],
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
            'text_read':'entire article','batch':'04C',
            'figure_count':len(extracted['images']),'unique_figure_count':len(names),
            'figures_reviewed':reviewed,'figures_pending':svg,
            'sections_read':[h['text'] for h in extracted['headings']],
            'notes':'CLOTH_NORMAL_READING.md',
            'documentation_scope':'Entire text and all raster figures read; listed SVGs remain visually unreviewed. External linked material resources not downloaded.',
            'api_evidence':['evidence/cloth_rna_5_2_0.json','evidence/cloth_probe_5_2_0.json'],
            'render_evidence':'evidence/cloth_renders_5_2_0.json',
            'render_validation':'Selected Cycles Principled sheen, mixed Translucent and tangent normal-map cases only; no Cloth simulation or standalone Sheen/Tangent render.',
            'pending':(['Visual review of supplied SVG behavior diagram; existing viewer limitation retained'] if svg else [])+pending}
    ledger['pages'] = sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages'] = sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews'] = sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['04C'] = 'complete bounded surface-material batch: 7 whole-text articles/all raster figures, 13 comparisons including 2 asymmetric normal controls, 3 cards; 2 articles retain SVGs pending'
    ledger['next_action'] = '05A: camera and color-management fundamentals; retain advanced materials, SVGs, EEVEE, true/adaptive displacement and full Cloth simulation in pending scope.'
    write(path,ledger)
    manifest_path = RESEARCH/'evidence/cloth_renders_5_2_0.json'
    manifest = read(manifest_path)
    source_paths = ['src/vrecon/scene/manual_cloth.py','src/vrecon/scene/manual_construction.py',
        'src/vrecon/scene/manual_materials.py','src/vrecon/scene/manual_glass.py','scripts/knowledge/research/make_normal_fixture.py']
    manifest['source_sha256'] = {p:sha(ROOT/p) for p in source_paths}
    manifest['execution'] = 'Unchanged ResearchScene/sphere/graph_record/checker_backdrop extracted by AST and concatenated with cloth module after removing project imports; code directly submitted to Blender MCP.'
    manifest['source_figures_reviewed'],manifest['source_figures_pending'] = figure_hashes,svg_pending
    root = GENERATED/'experiments/cloth_04'
    manifest['comparisons_reviewed'] = {p.name:sha(p) for p in root.glob('*comparison.png')}
    manifest['fixtures'] = [read(root/'normal_fixture.json'),read(root/'normal_fixture_asymmetric.json')]
    manifest['limits'] = ['Small Cycles CPU diagnostic renders only; no fabric fit, simulation or film benchmark.',
        'Static analytic folded sheet has no Cloth physics, hem, weave, fiber or thickness construction.',
        'Normal maps affect shading only; open-quad signed-volume fields are not physical volume.',
        'Symmetric periodic fixture made convention differences less obvious; two additional biased controls were inspected.',
        'Eevee, displacement bases, deformation/mirrored UVs and cross-OCIO/platform behavior unvalidated.']
    for record in manifest['records']:
        image_path = Path(record['image'])
        if not image_path.is_absolute():
            image_path = ROOT/image_path
        record['image'],record['sha256'] = image_path.relative_to(ROOT).as_posix(),sha(image_path)
        if record['case'].startswith('normal'):
            record.setdefault('fixture','analytic_normal_opengl.png')
            record['fixture_sha256'] = sha(root/record['fixture'])
    write(manifest_path,manifest)
    probe_path = RESEARCH/'evidence/cloth_probe_5_2_0.json'
    probe = read(probe_path)
    probe.update(observed_on='2026-12-05',source_sha256=manifest['source_sha256'],fixture=manifest['fixtures'][0])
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
    progress = {'date':'2026-12-05','last_batch':'04C','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],
        'initial_priority_full_text_articles':full,'initial_priority_text_and_figures_articles':figures,
        'initial_priority_reading_percent':round(full/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'cards':len(cards),'overall_completion_percent':None,
        'reason':'Page coverage is not weighted work completion; verification, remaining recipes, synthesis and a production retrieval/MCP system remain unfinished.'}
    write(RESEARCH/'evidence/progress_2026_12_05.json',progress)
    assert len(cards)==23 and len(manifest['records'])==13
    assert len(manifest['comparisons_reviewed'])==4 and len(svg_pending)==2
    for fixture in manifest['fixtures']:
        assert sha(root/fixture['file'])==fixture['sha256']
    for p in cards:
        assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    for p in [ROOT/source_paths[0],ROOT/source_paths[-1],Path(__file__),RESEARCH/'make_comparisons.py']:
        ast.parse(p.read_text(encoding='utf-8'))
    assert len(entries)==len(ledger['pages'])
    print(json.dumps(progress,indent=2))


if __name__ == '__main__':
    main()
