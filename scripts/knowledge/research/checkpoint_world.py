"""Persist 05B World/sky/sampling evidence and a new JST-date checkpoint."""
from pathlib import Path
import ast
import json
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

DATE = '2026-12-06'
REVIEWS = {
    'render/lights/world.html':['Real environment fitting, world-volume behavior and viewport-only settings'],
    'render/shader_nodes/textures/environment.html':['Mirror-ball/OSL/filtering, real HDRI interpretation, cross-engine/config behavior'],
    'render/shader_nodes/output/world.html':['Volume/target combinations and EEVEE appearance'],
    'render/cycles/world_settings.html':['Other ray visibility, automatic/map-resolution sweeps, caustics/mist/volume/light groups, repeated-seed performance'],
    'render/shader_nodes/textures/sky.html':['Other models/parameters, physical sunlight/weather calibration, EEVEE'],
    'render/shader_nodes/shader/background.html':['Complex world graphs and cross-engine behavior beyond selected controls'],
    'render/shader_nodes/input/light_path.html':['All outputs except camera selection, EEVEE support/aliases, portal behavior'],
    'render/shader_nodes/color/light_falloff.html':['Actual falloff/Smooth renders and energy/quality tradeoffs; documentation/schema only here'],
    'render/cycles/render_settings/sampling.html':['Adaptive/Guiding/Light Tree/denoiser optimization, repeated seeds/error/timing/memory, temporal and sample-subset merging'],
    'render/eevee/world_settings.html':['Actual EEVEE light probes/sun extraction/shadows/mist; documentation review only'],
}


def main():
    path = RESEARCH/'reading_ledger.json'
    ledger = read(path)
    entries = {p['page']:p for p in ledger['pages']}
    figure_hashes = {}
    for page,pending in REVIEWS.items():
        extracted = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names = list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
        assert not any(n.endswith('.svg') for n in names)
        figure_hashes[page] = {n:sha(SOURCE/'_images'/n) for n in names}
        entries[page] = {'page':page,'sha256':extracted['source_sha256'],
            'status':'documentation_reviewed','text_read':'entire article','batch':'05B','reviewed_on':DATE,
            'figure_count':len(extracted['images']),'unique_figure_count':len(names),
            'figures_reviewed':names,'sections_read':[h['text'] for h in extracted['headings']],
            'notes':'WORLD_READING.md','documentation_scope':'Entire text and all supplied figures reviewed; linked external assets/papers not included.',
            'api_evidence':['evidence/world_rna_5_2_0.json','evidence/world_probe_5_2_0.json'],
            'render_evidence':'evidence/world_renders_5_2_0.json',
            'render_validation':'Selected Cycles synthetic-environment, sky, camera background, strength/shadows and fixed-sample MIS cases only. Other features remain pending.',
            'pending':pending}
    ledger['updated_on'] = DATE
    ledger['pages'] = sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages'] = sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews'] = sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['05B'] = 'complete bounded World/environment study: 10 whole-text/figure reviews, 9 fixed-sample renders, 3 cards; advanced sampling/engine/performance pending'
    ledger['next_action'] = '05C: true shader displacement and adaptive subdivision, distinct from adaptive ray sampling; retain broader engine/quality/performance/SVG cases pending.'
    write(path,ledger)
    manifest_path = RESEARCH/'evidence/world_renders_5_2_0.json'
    manifest = read(manifest_path)
    source_paths = ['src/vrecon/scene/manual_world.py','src/vrecon/scene/manual_construction.py',
        'src/vrecon/scene/manual_cloth.py','src/vrecon/scene/manual_materials.py']
    manifest['source_sha256'] = {p:sha(ROOT/p) for p in source_paths}
    manifest['execution'] = 'Unchanged ResearchScene/ImageScene/sphere/graph_record extracted by AST and concatenated with World module after removing project imports; code directly submitted to Blender MCP.'
    manifest['source_figures_reviewed'] = figure_hashes
    root = GENERATED/'experiments/world_05'
    manifest['comparisons_reviewed'] = {p.name:sha(p) for p in root.glob('*comparison.png')}
    fixture_path = RESEARCH/'evidence/world_fixture_5_2_0.json'
    fixture = read(fixture_path)
    fixture_image = root/'synthetic_environment.exr'
    fixture.update(path=fixture_image.relative_to(ROOT).as_posix(),sha256=sha(fixture_image),generator_source_sha256=manifest['source_sha256'][source_paths[0]])
    write(fixture_path,fixture)
    manifest['fixture'] = fixture
    manifest['limits'] = ['Nine actual Cycles CPU renders; 7 appearance cases at 64 samples/CPU OIDN, 2 raw MIS cases at 16/denoising off.',
        'Adaptive sampling explicitly off in all renders; assigned adaptive settings were not performance-validated.',
        'Single scene/seed synthetic map; no measured convergence, timing, memory or universal sampler ranking.',
        'Zero Light objects; generated environment or built-in procedural sky provides illumination.',
        'Camera-only background and disabled world shadows are deliberate art controls, not physical geometry changes.',
        'EEVEE, fog/mist/light groups/caustics and physical environment calibration remain pending.']
    for record in manifest['records']:
        p = Path(record['image'])
        if not p.is_absolute():
            p = ROOT/p
        record['image'],record['sha256'] = p.relative_to(ROOT).as_posix(),sha(p)
        if 'fixture' in record['parameters']:
            record['parameters']['fixture'] = fixture['path']
            record['parameters']['fixture_sha256'] = fixture['sha256']
    write(manifest_path,manifest)
    probe_path = RESEARCH/'evidence/world_probe_5_2_0.json'
    probe = read(probe_path)
    probe.update(observed_on=DATE,source_sha256=manifest['source_sha256'],fixture_sha256=fixture['sha256'])
    for key in ['env_base','env_rotated','camera_background']:
        probe[key]['fixture'] = fixture['path']
    write(probe_path,probe)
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
    progress = {'date':DATE,'last_batch':'05B','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],
        'initial_priority_full_text_articles':full,'initial_priority_text_and_figures_articles':figures,
        'initial_priority_reading_percent':round(full/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'actual_render_invocations':sum(counts.values()),
        'final_display_png_outputs':png_count,'cards':len(cards),'overall_completion_percent':None,
        'reason':'Page coverage is not weighted work completion; render and display-export counts differ; remaining verification, recipes, synthesis and production retrieval/MCP system unfinished.'}
    write(RESEARCH/f'evidence/progress_{DATE.replace("-","_")}.json',progress)
    assert len(cards)==29 and len(manifest['records'])==9
    assert len(manifest['comparisons_reviewed'])==4
    for p in cards:
        assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    for p in [ROOT/source_paths[0],Path(__file__),RESEARCH/'make_comparisons.py']:
        ast.parse(p.read_text(encoding='utf-8'))
    assert len(entries)==len(ledger['pages'])
    print(json.dumps(progress,indent=2))


if __name__ == '__main__':
    main()
