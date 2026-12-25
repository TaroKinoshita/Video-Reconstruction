"""Reconcile the remaining priority figures against the offline manual."""

import json

from checkpoint_materials import GENERATED, RESEARCH, ROOT, SOURCE, read, sha, write


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_58'
REPORT = 'FEEDBACK_58_READING.md'
ANIMATION = 'modeling_meshes_tools_extrude-manifold_example.gif'
REUSED_PAGE = 'render/shader_nodes/textures/gabor.html'
REUSED_EVIDENCE = 'evidence/feedback_46_renders_5_2_0.json'
NOTES = {
    'modeling/meshes/tools/extrude_manifold.html':
        'Frames 0–216 reviewed in order. The upper face rises, successive operations cross existing faces, and the final close angle shows the resulting side cut.',
    'modeling/modifiers/deform/laplacian_smooth.html':
        'Repeat count, axis restriction, interior and border factors, volume preservation, normalized mode and vertex masks have separate visual examples.',
    'modeling/modifiers/deform/simple_deform.html':
        'Mode comparisons show twist, bend, taper and stretch on text. The plane comparisons show how axis choice changes the bend.',
    'modeling/modifiers/generate/remesh.html':
        'The cone controls distinguish blocks, smooth and sharp and multiple depths. The lettering shows topology before and after the remesh.',
    'modeling/modifiers/modify/weight_edit.html':
        'The terrain controls compare concave and convex mappings and changes to the vertex group at extreme weights.',
    'modeling/modifiers/modify/weight_mix.html':
        'The terrain figures isolate red, intensity and saturation controls and the effect of applying a custom remapping curve.',
    'render/cycles/object_settings/object_data.html':
        'Examples distinguish shadow catcher behavior, shadow-terminator offset and the two caustic outcomes.',
    'render/shader_nodes/shader/glossy.html':
        'Sharp reflection has a single outgoing ray and the rough example spreads it into a fan. Separate images compare anisotropic rotation and highlight spread.',
    REUSED_PAGE: 'All 13 images match the F46 Geometry Nodes Gabor examples by SHA-256.',
    'render/shader_nodes/utilities/vector/radial_tiling.html':
        'The pavement and channel maps isolate Normalize and Roundness. The heart examples demonstrate fractional counts and use Segment Width and Segment Rotation for adaptive fitting.',
}


def main():
    ledger_path = RESEARCH / 'reading_ledger.json'
    ledger = read(ledger_path)
    entries = {row['page']: row for row in ledger['pages']}
    inventory = map(json.loads, (GENERATED / 'inventory.jsonl').read_text(encoding='utf-8').splitlines())
    priority = {row['page'] for row in inventory if row['priority'] is not None}
    old_hashes = read(RESEARCH / REUSED_EVIDENCE)['manual_figure_sha256']
    sheets = {path.name: sha(path) for path in sorted(OUTPUT.glob('manual_*.png'))}
    assert len(sheets) == 17 and sum(name.startswith('manual_animation_') for name in sheets) == 7
    records = {}
    for page, finding in NOTES.items():
        entry = entries[page]
        assert page in priority and entry['text_read'] == 'entire article'
        earlier = entry.get('figure_review', {})
        names = earlier['figures'] if earlier.get('batch') == 'F58' else entry['figures_pending']
        assert names
        assets = {}
        for name in names:
            digest = sha(SOURCE / '_images' / name)
            asset = {'sha256': digest}
            if page == REUSED_PAGE:
                assert old_hashes[name] == digest
                asset['reused_figure_evidence'] = REUSED_EVIDENCE
            if name == ANIMATION:
                asset['sequential_frames_reviewed'] = list(range(217))
            assets[name] = asset
        entry['figures_reviewed'] = sorted(set(entry['figures_reviewed']) | set(names))
        assert len(entry['figures_reviewed']) == entry['unique_figure_count']
        entry.update(status='documentation_reviewed', figures_pending=[],
                     documentation_scope='Entire text and supplied figures reviewed. Prior runtime and external resource scopes remain as recorded.',
                     figure_review=dict(batch='F58', notes=REPORT, figures=names))
        if ANIMATION in assets:
            entry.get('figures_partially_reviewed', {}).pop(ANIMATION, None)
        records[page] = dict(finding=finding, assets=assets)
    assert len(priority) == 987
    assert all(entries[page]['text_read'] == 'entire article' and
               entries[page]['status'] == 'documentation_reviewed' and
               not entries[page].get('figures_pending') for page in priority)
    ledger['completed_close_reviews'] = sum(row['status'] == 'documentation_reviewed' for row in entries.values())
    ledger['batches']['F58'] = 'Completed pending figures for ten priority articles.'
    progress_path = RESEARCH / 'evidence/progress_2026_12_09.json'
    progress = read(progress_path)
    progress.update(last_batch='F58', text_and_figures_articles=ledger['completed_close_reviews'],
                    initial_priority_text_and_figures_articles=len(priority),
                    initial_priority_text_and_figures_percent=100.0)
    write(RESEARCH / 'evidence/feedback_58_figures_5_2_0.json', dict(pages=records, contact_sheets=sheets))
    write(ledger_path, ledger)
    write(progress_path, progress)
    print(json.dumps(dict(priority=len(priority), overall_reviews=ledger['completed_close_reviews'],
                          figures=sum(len(row['assets']) for row in records.values()))))


if __name__ == '__main__':
    main()
