"""Publish the circular rail trim study and its manual readings."""

import struct

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_49'
REPORT = 'FEEDBACK_49_READING.md'
CARD = 'cards/circular_trim_end_clearance.md'
MANIFEST = 'evidence/feedback_49_renders_5_2_0.json'
SOURCES = ['modeling/geometry_nodes/mesh/primitives/mesh_line.html',
           'modeling/geometry_nodes/curve/operations/resample_curve.html']


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert (data['version'], data['engine']) == ('5.2.0 LTS', 'CYCLES')
    cases = data['cases']
    assert cases['crowded']['negative_neighbor_gaps'] == 23
    anchored, fitted = cases['one_end_anchored'], cases['fitted']
    assert anchored['negative_neighbor_gaps'] == fitted['negative_neighbor_gaps'] == 0
    assert abs(anchored['end_center_margins_m'][0]) < 1e-6
    assert anchored['end_center_margins_m'][1] > 0.04
    assert fitted['count'] == 15 and fitted['minimum_head_gap_m'] >= data['design_min_gap_m']
    assert all(abs(m - data['design_center_end_margin_m']) < 1e-6
               for m in fitted['end_center_margins_m'])
    records = []
    for mode in cases:
        image = OUTPUT / f'{mode}.png'
        with image.open('rb') as png:
            assert struct.unpack('>II', png.read(24)[16:24]) == (640, 480)
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'arc_trim_clearance.blend'),
                script_sha256=sha(ROOT / 'src/vrecon/scene/manual_arc_trim_clearance.py'),
                visual_reading='Fitting the count to the physical clearance and reserving both end margins keeps the heads clear of each other and the cut ends.')
    conditions = [
        'Use the circular centerline radius and the footprint diameter for equal round heads.',
        'Reserve center margins at both cut ends and convert the required straight chord to an arc interval.',
        'Measure the gap from placed head centers and verify both ends at the shot camera.',
    ]
    recipe = dict(id='circular_trim_end_clearance', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['curved trim', 'brass nailhead spacing', 'open circular arc', 'end margin', 'chord distance'],
        search_phrases=['brass nailheads overlap on a curved rail', 'one end of the nailhead row has an odd gap',
                        'fit trim with matching margins on a circular arc'],
        japanese_aliases=[], symptoms=['Brass nailheads overlap on a curved rail',
                                       'One end of the nailhead row has an odd gap'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Measured equal round heads on one open circular arc in Blender, with three Cycles CPU renders.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={key: sha(SOURCE / key) for key in SOURCES}, claims=[
            dict(id='chord-and-end-clearance',
                statement='The fitted 15-head row exceeded the minimum neighbor clearance and retained equal 40 mm center margins at both ends.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/cases',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/minimum_arc_step_m'])])
    publish(49, data, recipe, reviewed_on='2026-12-09', expected_pages=37, expected_figures=49,
            summary='Thirty-seven priority construction and selection pages, 49 source figures and a circular trim placement technique.')


if __name__ == '__main__':
    main()
