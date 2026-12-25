"""Publish the bookbinding color and corner-scuff comparison."""

from itertools import combinations
from math import dist

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_37'
REPORT = 'FEEDBACK_37_READING.md'
CARD = 'cards/bookbinding_dye_corner_scuff.md'
MANIFEST = 'evidence/feedback_37_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    assert data['book_count'] == 6 and data['mesh_count'] == 3 and data['shared_cover_material']
    cases = data['cases']
    separations = {}
    for mode, case in cases.items():
        centers = [p['center'] for p in case['patches'].values()]
        separations[mode] = max(dist(a, b) for a, b in combinations(centers, 2))
    intact, worn = (cases[mode]['patches'] for mode in ('intact_dye', 'localized_scuff'))
    center_deltas = [dist(p['center'], worn[key]['center']) for key, p in intact.items()]
    corner_deltas = [dist(p['near_corner'], worn[key]['near_corner']) for key, p in intact.items()]
    assert separations['missing_dye_link'] < 0.08 and separations['intact_dye'] > 0.4
    assert max(center_deltas) < 0.001 and min(corner_deltas) > 0.004
    records = []
    for mode in cases:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'bookbinding_wear.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_bookbinding_wear.py'),
        comparison=dict(max_pairwise_center_rgb_distance=separations, wear_center_rgb_distances=center_deltas,
                        wear_near_corner_rgb_distances=corner_deltas,
                        sample_scope='Euclidean distances between 7x7 averaged loaded PNG RGB patches.',
                        visual='Distinct spine colors remain after adding pale scuffs near the corners.'))
    conditions = [
        'Use separate Objects with deliberately assigned Object Colors and distinct cover and paper slots.',
        'Verify the actual Object Info Color link through the mix to Principled Base Color on a no-wear control.',
        'Use rectangular local axes to bound edge wear. Check a corner and an intact center under the same shot lighting.',
    ]
    sources = ['render/shader_nodes/input/object_info.html', 'render/materials/assignment.html',
               'render/shader_nodes/utilities/math/map_range.html', 'scene_layout/object/properties/display.html']
    recipe = dict(id='bookbinding_dye_corner_scuff', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['book spine dye', 'shared cover material', 'per-object color', 'worn corners', 'bookbinding scuff'],
        search_phrases=['book covers came out white', 'book covers look off white', 'book spine corner wear'],
        japanese_aliases=[], symptoms=['Book covers came out white despite the intended palette', 'Book spine corners have no wear'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Fixed Cycles CPU render of six rectangular shelf bindings at 640 by 480.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='linked-dye-and-bounded-wear',
                statement='Explicit dye wiring restores distinct Object Colors and a corner mask limits measurable scuffs while preserving sampled spine centers.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/comparison',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/palette_rgb'])])
    publish(37, data, recipe, reviewed_on='2026-12-08', expected_pages=10, expected_figures=8,
            summary='Ten instancing and text entries and eight figures, plus one per-object bookbinding technique.')


if __name__ == '__main__':
    main()
