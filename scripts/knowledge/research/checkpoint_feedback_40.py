"""Publish the loaded-cushion comparison and reading notes."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_40'
REPORT = 'FEEDBACK_40_READING.md'
CARD = 'cards/cushion_compression_under_load.md'
MANIFEST = 'evidence/feedback_40_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    controls = data['cases']
    rest, no_contact, pressed = (controls[name] for name in ('rest', 'no_contact', 'compressed'))
    assert abs(no_contact['central_max_z_m'] - rest['central_max_z_m']) < 1e-6
    assert pressed['sampled_proxy_intrusions'] == 0 < no_contact['sampled_proxy_intrusions']
    compression = rest['central_max_z_m'] - pressed['central_max_z_m']
    margin = pressed['proxy_bottom_m'] - pressed['central_max_z_m']
    assert 0.055 < compression < 0.060 and 0.009 < margin < 0.012
    assert all(c['geometry']['pin_max_error'] < 1e-6 and c['frozen_error_m'] < 1e-6 for c in controls.values())
    records = []
    for mode in controls:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'cushion_load.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_cushion_load.py'),
        comparison=dict(central_compression_m=compression, residual_collider_clearance_m=margin,
                        disabled_proxy_intrusions=no_contact['sampled_proxy_intrusions'],
                        enabled_proxy_intrusions=pressed['sampled_proxy_intrusions']),
        visual_reading='The noncolliding load appears sunk through the top. With collision, the surface forms a depression around the load and the seams stay on the support.')
    conditions = [
        'Use a closed shell, stable seam pins, active Cloth Pressure and a separate rounded proxy above the shell at the start.',
        'Keep the base and proxy collision geometry explicit. Move the proxy gradually and evaluate sequentially from the cache start.',
        'Measure central compression, visible gaps and intrusions at the approved frame before freezing to an editable copy.',
    ]
    sources = ['physics/cloth/settings/physical_properties.html', 'physics/cloth/settings/collisions.html',
               'physics/cloth/settings/cache.html', 'modeling/modifiers/physics/soft_body.html']
    recipe = dict(id='cushion_compression_under_load', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['seat cushion', 'cloth pressure', 'load proxy', 'compression pose', 'collision margin'],
        search_phrases=['cushion stays flat under weight', 'seat cushion does not sink', 'prop clips through the cushion'],
        japanese_aliases=[], symptoms=['Cushion stays flat under weight', 'A prop clips through the cushion'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Static held poses of a pressure shell under an animated collider in Cycles CPU.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='animated-compression-pose',
                statement='The rounded active proxy reduced the measured central height and removed sampled intrusions while preserving fixed seam positions.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/comparison',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/cases'])])
    publish(40, data, recipe, reviewed_on='2026-12-08', expected_pages=11, expected_figures=15,
            summary='Seven priority modifiers, four supplementary physics or sculpt pages, and one cushion compression technique.')


if __name__ == '__main__':
    main()
