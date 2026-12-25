"""Persist 05A reviews; count actual renders separately from view exports."""
from pathlib import Path
import ast
import json
from checkpoint_materials import read, write, sha, ROOT, RESEARCH, GENERATED, SOURCE

REVIEWS = {
    'render/cameras.html':['Actual camera fitting/distortion/tracking; production DOF/bokeh; direct/indirect clipping; overlay/display-only settings'],
    'render/cycles/object_settings/cameras.html':['Panoramic/custom camera renders and fitting; schema/source only here'],
    'render/color_management/index.html':['Contents/index page only; linked article coverage recorded separately'],
    'render/color_management/color_spaces.html':['Working-space conversion, broader gamut/input camera decoding and cross-OCIO verification'],
    'render/color_management/displays_views.html':['White balance/look/curves sweeps; exact False Color raw thresholds; HDR/video delivery'],
    'render/color_management/opencolorio.html':['Custom/shared config compatibility and external ACES configs; no installation or configuration changes'],
    'render/color_management/system_configuration.html':['Hardware/OS display calibration, gamut/HDR/player compatibility; source read only'],
    'render/output/properties/format.html':['Crop/region, non-square-pixel rendering, animation FPS/output delivery; selected projection matrix check only'],
    'render/shader_nodes/shader/emission.html':['Physical radiometric calibration, material lighting effects and volume emission; isolated linear chart only'],
}


def main():
    path = RESEARCH/'reading_ledger.json'
    ledger = read(path)
    entries = {p['page']:p for p in ledger['pages']}
    reviewed_hashes,svg_pending = {},{}
    for page,pending in REVIEWS.items():
        extracted = read(GENERATED/'pages'/Path(page).with_suffix('.json'))
        names = list(dict.fromkeys(Path(im['src']).name for im in extracted['images']))
        reviewed = [n for n in names if not n.endswith('.svg')]
        svg = [n for n in names if n.endswith('.svg')]
        reviewed_hashes[page] = {n:sha(SOURCE/'_images'/n) for n in reviewed}
        if svg:
            svg_pending[page] = {n:sha(SOURCE/'_images'/n) for n in svg}
        entries[page] = {'page':page,'sha256':extracted['source_sha256'],
            'status':'text_read_figure_review_incomplete' if svg else 'documentation_reviewed',
            'text_read':'entire article','batch':'05A','figure_count':len(extracted['images']),
            'unique_figure_count':len(names),'figures_reviewed':reviewed,'figures_pending':svg,
            'sections_read':[h['text'] for h in extracted['headings']], 'notes':'CAMERA_COLOR_READING.md',
            'documentation_scope':'Entire text and all raster figures reviewed; listed SVGs remain pending. The index is a contents page; external videos/configs not opened.',
            'api_evidence':['evidence/camera_color_rna_5_2_0.json','evidence/camera_color_probe_5_2_0.json'],
            'render_evidence':'evidence/camera_color_renders_5_2_0.json',
            'render_validation':'Selected native projection/camera/DOF and linear EXR/display-view exports only; no OS/global color configuration changes.',
            'pending':(['Visual review of listed SVG diagrams; prior viewer limitation retained'] if svg else [])+pending}
    ledger['pages'] = sorted(entries.values(),key=lambda x:x['page'])
    ledger['text_read_pages'] = sum(p.get('text_read')=='entire article' for p in ledger['pages'])
    ledger['completed_close_reviews'] = sum(p['status']=='documentation_reviewed' for p in ledger['pages'])
    ledger['batches']['05A'] = 'complete bounded camera/color study: 9 new text pages (8 substantive + contents), all raster figures, 8 actual renders/14 PNG exports, 3 cards; 3 articles retain SVGs pending'
    ledger['next_action'] = '05B: world/environment and remaining light/sampling prerequisites; retain camera fitting, advanced color/HDR, material, SVG and Cloth cases pending.'
    write(path,ledger)
    manifest_path = RESEARCH/'evidence/camera_color_renders_5_2_0.json'
    manifest = read(manifest_path)
    source_paths = ['src/vrecon/scene/manual_camera_color.py','src/vrecon/scene/manual_construction.py','src/vrecon/scene/manual_cloth.py']
    manifest['source_sha256'] = {p:sha(ROOT/p) for p in source_paths}
    manifest['execution'] = 'Unchanged ResearchScene and ImageScene classes extracted by AST and concatenated with camera/color module after removing project imports; code directly submitted to Blender MCP.'
    manifest['source_figures_reviewed'],manifest['source_figures_pending'] = reviewed_hashes,svg_pending
    root = GENERATED/'experiments/camera_color_05'
    manifest['comparisons_reviewed'] = {p.name:sha(p) for p in root.glob('*comparison.png')}
    manifest['additional_visual_review'] = ['chart_falsecolor_front.png']
    manifest['limits'] = ['Controlled temporary camera/projection/color fixtures, not a reconstruction-quality benchmark.',
        'One chart render exported seven views; no independent render was performed for each display variant.',
        'Only SDR sRGB 8-bit PNG and linear 32-bit EXR tested; no hardware calibration/HDR/video compatibility.',
        'File-wide working space was read only and remained Linear Rec.709.',
        'Camera matrix projection points are analytical controls, not detected image correspondences or a fitted film camera.']
    for record in manifest['records']:
        p = Path(record['image'])
        if not p.is_absolute():
            p = ROOT/p
        record['image'],record['sha256'] = p.relative_to(ROOT).as_posix(),sha(p)
        for export in record.get('display_exports',[]):
            p = Path(export['image'])
            if not p.is_absolute():
                p = ROOT/p
            export['image'],export['sha256'] = p.relative_to(ROOT).as_posix(),sha(p)
    samples_path = RESEARCH/'evidence/camera_color_export_samples_5_2_0.json'
    manifest['display_sample_evidence'] = {'path':samples_path.relative_to(ROOT).as_posix(),'sha256':sha(samples_path),
        'interpretation':'Encoded PNG center bytes, not linear energy or physical monitor luminance'}
    manifest['render_invocations'] = sum(p.get('render_invocations',1) for p in manifest['records'])
    manifest['final_png_outputs'] = sum(len(p.get('display_exports',[])) if 'display_exports' in p else int(p['image'].endswith('.png')) for p in manifest['records'])
    write(manifest_path,manifest)
    probe_path = RESEARCH/'evidence/camera_color_probe_5_2_0.json'
    probe = read(probe_path)
    probe.update(observed_on='2026-12-05',source_sha256=manifest['source_sha256'])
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
    progress = {'date':'2026-12-05','last_batch':'05A','extraction_pages':2361,'extraction_percent':100,
        'initial_priority_pages':len(priority),'full_text_articles':ledger['text_read_pages'],
        'text_and_figures_articles':ledger['completed_close_reviews'],
        'initial_priority_full_text_articles':full,'initial_priority_text_and_figures_articles':figures,
        'initial_priority_reading_percent':round(full/len(priority)*100,2),
        'original_render_records_by_manifest':counts,'actual_render_invocations':sum(counts.values()),
        'final_display_png_outputs':png_count,'cards':len(cards),'overall_completion_percent':None,
        'reason':'Page coverage is not weighted work completion; render invocations and display exports differ; remaining verification, recipes, synthesis and production retrieval/MCP system unfinished.'}
    write(RESEARCH/'evidence/progress_2026_12_05.json',progress)
    assert len(cards)==26 and manifest['render_invocations']==8 and manifest['final_png_outputs']==14
    assert len(manifest['comparisons_reviewed'])==5 and len(svg_pending)==3
    for p in cards:
        assert len(p.read_text(encoding='utf-8').splitlines())<=30,p
    for p in [ROOT/source_paths[0],Path(__file__),RESEARCH/'make_comparisons.py']:
        ast.parse(p.read_text(encoding='utf-8'))
    assert len(entries)==len(ledger['pages'])
    print(json.dumps(progress,indent=2))


if __name__ == '__main__':
    main()
