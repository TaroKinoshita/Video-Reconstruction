"""Publish the visually reviewed armrest comparison and reading notes."""

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_33'
REPORT = 'FEEDBACK_33_READING.md'
CARD = 'cards/armrest_throw_collision.md'
MANIFEST = 'evidence/feedback_33_renders_5_2_0.json'
POSTCHECK = 'evidence/armrest_throw_postcheck.json'


def update_application(recipe):
    """Keep the live card aligned with the application checks added after F50."""
    recipe['card_sha256'] = sha(RESEARCH / CARD)
    if 'cloth slides off and hangs on one side only' not in recipe['search_phrases']:
        recipe['search_phrases'].append('cloth slides off and hangs on one side only')
    recipe['mandatory_conditions'] = [
        'Start with evenly spaced cloth quads clear of all nearby furniture. Pin the inboard edge at its intended position to prevent sliding across the crest; keep the opposite side free.',
        'Put Collision after rounding modifiers on nearby furniture. Reset the cache after changing any collider or pin, then evaluate sequentially.',
        'Before freezing and after reopening, run the throw postcheck and inspect an alternate angle. Repair listed penetrations, verify unresolved colliders and inspect each side visually.',
    ]
    recipe['application_checks'] = recipe['mandatory_conditions']
    recipe['postcheck'] = dict(script='src/vrecon/scene/check_armrest_throw.py',
                               instructions='docs/F50_THROW_APPLICATION_CHECK.md',
                               arguments='--throw NAME --arm NAME --cross-angle DEGREES [--collider NAME]',
                               evidence_ref=POSTCHECK + '#/archived')
    refs = recipe['claims'][0]['supporting_evidence_refs']
    if recipe['postcheck']['evidence_ref'] not in refs:
        refs.append(recipe['postcheck']['evidence_ref'])


def main():
    observations = read(OUTPUT / 'observations.json')
    assert observations['reopened'] and observations['resolution'] == [640, 480]
    assert observations['version'] == '5.2.0 LTS'
    cases = observations['cases']
    assert cases['no_collision']['arm_core_vertices'] > 0 and cases['contact']['arm_core_vertices'] == 0
    assert all(c['pin_drift_m'] < 1e-4 and c['frozen_max_error_m'] < 1e-6 for c in cases.values())
    records = []
    for mode in cases:
        image = OUTPUT / f'{mode}.png'
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data = dict(observations, records=records, blend_sha256=sha(OUTPUT / 'armrest_throw.blend'),
        script_sha256=sha(ROOT / 'src/vrecon/scene/manual_armrest_throw.py'),
        measurement_scope='Sampled world-space vertices in the central arm region, not a surface intersection proof.',
        visual_reading='Flat control floats above the arm. With collision disabled, cloth emerges below the arm. With collision enabled, it drapes continuously over the outer radius.')
    conditions = [
        'Start with evenly spaced cloth quads clear of the evaluated collider. Keep a weighted pinned edge and leave a free side.',
        'Put Collision after the bevel that rounds the chair arm. Recalculate sequentially from the cache start after changes.',
        'Inspect pinned position, the contact region and visible folds. Freeze a separate editable mesh before adding display thickness.',
    ]
    sources = ['physics/cloth/examples.html', 'physics/cloth/settings/shape.html', 'physics/cloth/settings/collisions.html']
    recipe = dict(id='armrest_throw_collision', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['cloth simulation', 'chair arm', 'blanket drape', 'armchair throw', 'pin group', 'armrest'],
        search_phrases=['throw looks like a flat sheet', 'cloth clips through chair arm', 'drape over an armrest'],
        japanese_aliases=[], symptoms=['Throw looks like a flat sheet above a chair arm', 'Cloth clips through chair arm'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Static held frame and rounded arm, Cycles CPU at 640 by 480.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={page: sha(SOURCE / page) for page in sources}, claims=[
            dict(id='contact-and-freeze', statement='The weighted edge stayed fixed and the resolved pose reopened as editable mesh. Arm collision removed sampled intrusions and restored the top-to-side wrap in the fixed view.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/cases',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/visual_reading'])])
    update_application(recipe)
    publish(33, data, recipe, reviewed_on='2026-12-08', expected_pages=18, expected_figures=17,
            summary='Cloth and Soft Body reading with 17 supplied figures, Geometry Nodes Array, and one measured armrest throw technique.')


if __name__ == '__main__':
    main()
