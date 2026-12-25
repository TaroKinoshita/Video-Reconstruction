"""Publish the inspected velvet comparisons and source review."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_36'
REPORT = 'FEEDBACK_36_READING.md'
CARD = 'cards/velvet_local_nap_wear.md'
MANIFEST = 'evidence/feedback_36_renders_5_2_0.json'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert data['version'] == '5.2.0 LTS' and data['engine'] == 'CYCLES'
    controls = data['cases']
    intact, worn = controls['intact_green'], controls['rubbed_green']
    assert all(intact[k] == worn[k] for k in ('base_rgba', 'sheen_tint'))
    assert max(abs(a-b) for a,b in zip(intact['patches']['untouched_top'], worn['patches']['untouched_top'])) < 0.001
    assert intact['patches']['rubbed_lip'][1] - worn['patches']['rubbed_lip'][1] > 0.015
    assert max(data['emissive_mask_patches']['untouched_top']) < 0.002
    assert min(data['emissive_mask_patches']['rubbed_lip']) > 0.5
    records = []
    for mode in [*controls, 'mask_diagnostic']:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, blend_sha256=sha(OUTPUT / 'velvet_wear.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_velvet_wear.py'),
        visual_reading='The pale control looks mint. The two green controls preserve the dominant color, with a subtle darker front-lip appearance where the mask is active.')
    conditions = [
        'Validate the intended Base Color and Sheen Tint on intact material in the same camera and light.',
        'Use a named point-domain Float mask feeding only bounded Sheen Weight. Verify the authored region with a diagnostic.',
        'Compare intact and worn target pixels while keeping color, lighting and geometry fixed.',
    ]
    sources = ['render/shader_nodes/shader/principled.html', 'render/shader_nodes/shader/sheen.html',
               'render/shader_nodes/input/attribute.html', 'render/shader_nodes/output/aov.html']
    recipe = dict(id='velvet_local_nap_wear', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['velvet seat', 'upholstery sheen', 'rubbed nap', 'preserve base color', 'wear mask'],
        search_phrases=['velvet looks pale mint', 'green velvet looks pale', 'rubbed velvet loses its sheen'],
        japanese_aliases=[], symptoms=['Velvet looks pale mint', 'No variation on the rubbed upholstery'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Fixed Cycles CPU beauty renders and mask diagnostic on one cushion at 640 by 480.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='local-sheen-attenuation', statement='The named mask reduced front-lip brightness while keeping the same Base Color and preserving the untouched top patch.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/cases',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/emissive_mask_patches'])])
    publish(36, data, recipe, reviewed_on='2026-12-08', expected_pages=13, expected_figures=8,
            summary='Thirteen shader entries and eight figures, plus one base-color-preserving velvet wear technique.')


if __name__ == '__main__':
    main()
