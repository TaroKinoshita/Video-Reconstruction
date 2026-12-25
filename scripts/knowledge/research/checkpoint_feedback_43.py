"""Publish the inspected upholstery piping comparisons."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_43'
REPORT = 'FEEDBACK_43_READING.md'
CARD = 'cards/armrest_piping_surface_seam.md'
MANIFEST = 'evidence/feedback_43_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    controls = data['cases']
    ring, floating, fitted = (controls[name] for name in ('cap_ring', 'floating_seam', 'fitted_seam'))
    assert ring['cyclic'] and ring['y_travel_m'] < 0.001
    assert floating['control_points'] == fitted['control_points'] == 157
    assert floating['centerline_signed_range_m'][0] > floating['cord_radius_m']
    assert all(-0.002 < offset < -0.001 for offset in fitted['segment_midpoint_signed_range_m'])
    assert fitted['y_travel_m'] > 0.98 and not fitted['cyclic']
    records = []
    for mode in controls:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'armrest_piping.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_armrest_piping.py'),
        visual_reading='The cap ring stops at the nose, the raised U-shaped cord casts an obvious gap shadow, and the inset piping reads as a continuous seam along the arm.')
    conditions = [
        'Use the actual upholstered surface and an intended seam route. Verify which side each sample hits.',
        'Use bounded shallow embedding with a larger round cord radius and verify intermediate path samples.',
        'Check the target frame and retain an editable curve. Refit after editing the upholstered surface.',
    ]
    sources = ['modeling/curves/properties/geometry.html', 'modeling/geometry_nodes/curve/sample/sample_curve.html',
               'modeling/geometry_nodes/mesh/sample/sample_nearest_surface.html']
    recipe = dict(id='armrest_piping_surface_seam', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['upholstery piping', 'armrest seam', 'rounded nose', 'embedded cord', 'editable curve'],
        search_phrases=['arm piping looks like a ring', 'piping floats off the upholstery', 'fit armrest piping'],
        japanese_aliases=[], symptoms=['Arm piping looks like a ring stuck on the end', 'Piping floats off the upholstery'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Fixed Cycles CPU comparison on one static upholstery arm at 640 by 480.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='piping-route-and-contact',
                statement='The inset sampled route keeps the visible cord fitted to the arm and preserves its full editable curve. The end-cap ring and floating route show distinct failures.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/cases',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/visual_reading'])])
    publish(43, data, recipe, reviewed_on='2026-12-08', expected_pages=14, expected_figures=11,
            summary='Fourteen priority curve topics, eleven figures and one editable armrest seam technique.')


if __name__ == '__main__':
    main()
