"""Publish the Blender spherical-angle fixture and reviewed mesh articles."""

import math
import struct

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_47'
REPORT = 'FEEDBACK_47_READING.md'
CARD = 'cards/spherical_elevation_band.md'
MANIFEST = 'evidence/feedback_47_renders_5_2_0.json'
SOURCES = [f'render/shader_nodes/utilities/vector/{kind}_spherical.html'
           for kind in ('combine', 'separate')]


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert (data['version'], data['engine']) == ('5.2.0 LTS', 'CYCLES')
    probes = data['probes']
    assert len(probes) == 7
    expected_angles = dict(equator_x=0, equator_y=0, upper=45, lower=-45, pole_top=90, pole_bottom=-90)
    for label, probe in probes.items():
        vector = probe['vector']
        expected = expected_angles[label] if label in expected_angles else math.degrees(
            math.atan2(vector[2], math.hypot(*vector[:2])))
        assert abs(probe['theta_deg'] - expected) < 0.001
        assert abs(probe['radius'] - math.hypot(*vector)) < 1e-6
    error = max(probe['error'] for probe in probes.values())
    assert error < 2e-6
    assert data['shader_target_deg'] == {'colatitude_sent_as_elevation': 70, 'converted_to_elevation': 20}
    records = []
    for case in data['shader_target_deg']:
        image = OUTPUT / f'{case}.png'
        with image.open('rb') as png:
            assert struct.unpack('>II', png.read(24)[16:24]) == (640, 480)
        records.append(dict(case=case, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, max_round_trip_error=error,
                blend_sha256=sha(OUTPUT / 'spherical_finial.blend'),
                script_sha256=sha(ROOT / 'src/vrecon/scene/manual_spherical_elevation.py'),
                visual_reading='The converted shader target places the stripe near the equator. The unconverted colatitude puts it near the top pole.')
    conditions = [
        'Use the bundled Essentials node groups in Blender 5.2 and a vector centered on the sphere with local +Z up.',
        'Interpret Theta as signed elevation; convert any angle specified downward from +Z and use radians in Python.',
        'Check the equator and pole directions and inspect the band at the shot camera.',
    ]
    recipe = dict(id='spherical_elevation_band', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['spherical coordinates', 'latitude stripe', 'colatitude', 'theta', 'finial inlay'],
        search_phrases=['spherical band climbs toward the pole', 'latitude stripe is too high', 'spherical angle is off by 90 degrees'],
        japanese_aliases=[], symptoms=['Spherical band climbs toward the pole', 'Latitude stripe is too high'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Runtime geometry evaluation of bundled Essentials plus two Cycles CPU shader controls.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={key: sha(SOURCE / key) for key in SOURCES}, claims=[
            dict(id='signed-elevation-from-local-xy',
                statement='Bundled spherical assets use signed elevation from local XY. Converting 70 degrees from +Z to 20 degrees elevation put the stripe in the intended position.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/probes',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/shader_target_deg'])])
    publish(47, data, recipe, reviewed_on='2026-12-08', expected_pages=25, expected_figures=39,
            summary='Twenty-five priority mesh and curve articles, 39 figures and a runtime-verified spherical elevation technique.')


if __name__ == '__main__':
    main()
