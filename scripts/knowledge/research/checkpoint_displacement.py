"""Persist bounded 05C evidence, reading status and cumulative counts."""
import ast
import json
from pathlib import Path
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE = '2026-12-06'
REVIEWS = {
    'render/cycles/render_settings/subdivision.html':['Animation/dicing camera, offscreen rate, caps/target sweeps, memory/time and instancing'],
    'render/shader_nodes/displacement/vector_displacement.html':['Actual vector-map/deformation/space and image precision renders'],
    'render/shader_nodes/input/geometry.html':['Other Geometry outputs, volumes, Pointiness and Random per Island'],
    'render/layers/passes.html':['Two combining SVGs, all actual pass-output/compositor/EEVEE/Cryptomatte/AOV workflows'],
}


def main():
    path = RESEARCH/'reading_ledger.json'
    ledger = read(path)
    entries = {p['page']:p for p in ledger['pages']}
    figure_hashes = {}
    for page,pending in REVIEWS.items():
        extracted = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names = list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
        reviewed = [n for n in names if not n.endswith('.svg')]
        omitted = [n for n in names if n.endswith('.svg')]
        figure_hashes[page] = {n:sha(SOURCE/'_images'/n) for n in reviewed}
        entries[page] = {'page':page,'sha256':extracted['source_sha256'],
            'status':'text_reviewed_figures_pending' if omitted else 'documentation_reviewed',
            'text_read':'entire article','batch':'05C','reviewed_on':DATE,
            'figure_count':len(extracted['images']),'unique_figure_count':len(names),
            'figures_reviewed':reviewed,'figures_pending':omitted,
            'sections_read':[h['text'] for h in extracted['headings']],
            'notes':'DISPLACEMENT_READING.md',
            'documentation_scope':'Entire text and supplied raster figures reviewed; listed SVG diagrams visually pending.',
            'api_evidence':['evidence/displacement_rna_5_2_0.json'],
            'render_evidence':'evidence/displacement_renders_5_2_0.json',
            'render_validation':'Selected scalar plane displacement, Geometry Position Z and ordinary/adaptive sphere cases only. No actual vector displacement or render-pass pipeline.',
            'pending':pending}
    for page in ['modeling/modifiers/generate/subdivision_surface.html',
                 'render/materials/components/displacement.html',
                 'render/shader_nodes/displacement/displacement.html']:
        entry = entries[page]
        entry.setdefault('followup_reviews',{})['05C'] = {
            'reviewed_on':DATE,'notes':'DISPLACEMENT_READING.md',
            'evidence':['evidence/displacement_rna_5_2_0.json','evidence/displacement_renders_5_2_0.json'],
            'scope':'Reread and selected scalar/geometry renders; no extra article count or exhaustive certification.'}
    ledger['updated_on'] = DATE
    ledger['pages'] = sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages'] = sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews'] = sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['05C'] = 'complete bounded scalar/adaptive geometry study: 4 new text articles, 3 complete figure reviews, 9 renders, 2 cards; vector maps/pass output/advanced performance pending'
    ledger['next_action'] = '06A: scene organization prerequisites: origins/transforms, parenting, collections and linked duplicates; continue MCP-ready metadata alongside reading, retaining advanced Cycles/SVG cases pending.'
    write(path,ledger)
    manifest_path = RESEARCH/'evidence/displacement_renders_5_2_0.json'
    manifest = read(manifest_path)
    sources = ['src/vrecon/scene/manual_displacement.py','src/vrecon/scene/manual_construction.py',
               'src/vrecon/scene/manual_cloth.py','src/vrecon/scene/manual_materials.py']
    manifest['source_sha256'] = {p:sha(ROOT/p) for p in sources}
    manifest['execution'] = 'Unchanged ownership/sphere/graph helpers extracted by AST; project imports removed from new module; concatenated source directly submitted to Blender MCP.'
    manifest['source_figures_reviewed'] = figure_hashes
    root = GENERATED/'experiments/displacement_05'
    manifest['comparisons_reviewed'] = {p.name:sha(p) for p in root.glob('*comparison.png')}
    manifest['final_state'] = read(RESEARCH/'evidence/displacement_final_state_5_2_0.json')
    for record in manifest['records']:
        for item in [record]+record.get('display_exports',[]):
            p = Path(item['image'])
            if not p.is_absolute():
                p = ROOT/p
            item['image'],item['sha256'] = p.relative_to(ROOT).as_posix(),sha(p)
    manifest['limits'] = ['Five linear position-Z emission numeric renders plus four sphere renders, not a Position-pass implementation.',
        'Numeric: 1 sample/denoising off; appearance: 32 samples/CPU OIDN/AgX; all 480x400, CPU 4 threads, seed 0, adaptive ray sampling off.',
        'Sphere fixture is deliberately raised; not a contact/grounding comparison. Adaptive and fixed cases do not have matched internal tessellation density.',
        'Viewport snapshot is not render-time displacement topology; open plane signed-volume field is not physical volume.',
        'No vector map, image-map precision, instance/deformation/animation/multiview/offscreen behavior, internal triangle count, speed/memory or EEVEE certification.']
    write(manifest_path,manifest)
    inventory = {p['page']:p for p in [json.loads(s) for s in (GENERATED/'inventory.jsonl').read_text(encoding='utf-8').splitlines()]}
    priority = {page for page,data in inventory.items() if data.get('priority') is not None}
    full = sum(p['page'] in priority and p.get('text_read')=='entire article' for p in ledger['pages'])
    figures = sum(p['page'] in priority and p['status']=='documentation_reviewed' for p in ledger['pages'])
    counts,png_count = {},0
    for p in (RESEARCH/'evidence').glob('*renders_5_2_0.json'):
        data = read(p)
        records = data.get('records',data.get('renders',[]))
        counts[p.stem] = sum(record.get('render_invocations',1) for record in records)
        png_count += sum(len(record.get('display_exports',[])) if 'display_exports' in record else int(record['image'].endswith('.png')) for record in records)
    cards = list((RESEARCH/'cards').glob('*.md'))
    progress = {'date':DATE,'last_batch':'05C','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],
        'initial_priority_full_text_articles':full,'initial_priority_text_and_figures_articles':figures,
        'initial_priority_reading_percent':round(full/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'actual_render_invocations':sum(counts.values()),
        'final_display_png_outputs':png_count,'cards':len(cards),'overall_completion_percent':None,
        'mcp_delivery':'Official-source design + static schemas/example checked; no knowledge MCP server or model integration.',
        'reason':'Page coverage is not weighted work completion. Verification, recipe coverage, synthesis and production retrieval/MCP remain unfinished.'}
    write(RESEARCH/f'evidence/progress_{DATE.replace("-","_")}.json',progress)
    assert len(cards)==31 and len(manifest['records'])==9
    assert len(manifest['comparisons_reviewed'])==2
    assert ledger['text_read_pages']==98 and ledger['completed_close_reviews']==85
    assert sum(counts.values())==105 and png_count==111
    for p in cards:
        assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    for p in [ROOT/sources[0],Path(__file__),RESEARCH/'build_mcp_contract.py']:
        ast.parse(p.read_text(encoding='utf-8'))
    state = manifest['final_state']
    assert state['scene']=='Scene' and state['filepath']=='' and state['object_count']==3
    assert state['working_space']=='Linear Rec.709' and not any(state['owned_research_blocks'].values())
    print(json.dumps(progress,indent=2))


if __name__ == '__main__':
    main()
