"""Publish the crevice grime study and its source reviews."""

import struct

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT / 'runs/knowledge_pilot/feedback_46'
REPORT = 'FEEDBACK_46_READING.md'
CARD = 'cards/crevice_grime_local_ao.md'
MANIFEST = 'evidence/feedback_46_renders_5_2_0.json'
SOURCE_PAGE = 'render/shader_nodes/input/ao.html'


def main():
    data = read(OUTPUT / 'observations.json')
    assert data['reopened'] and data['resolution'] == [640, 480]
    assert (data['version'], data['engine'], data['device']) == ('5.2.0 LTS', 'CYCLES', 'CPU')
    controls = data['cases']
    patches = ('open_panel', 'recess_corner', 'under_pull')
    green = {case: {patch: data['rgb'][patch][1] for patch in patches}
             for case, data in controls.items()}
    clean, wide, local = (green[key] for key in ('clean', 'all_objects', 'object_local'))
    assert clean['recess_corner'] - local['recess_corner'] > 0.12
    assert abs(wide['recess_corner'] - local['recess_corner']) < 0.01
    assert local['under_pull'] - wide['under_pull'] > 0.02
    assert abs(clean['under_pull'] - local['under_pull']) < 0.01
    assert abs(clean['open_panel'] - local['open_panel']) < 0.01
    records = []
    for mode in controls:
        image = OUTPUT / f'{mode}.png'
        with image.open('rb') as png:
            assert struct.unpack('>II', png.read(24)[16:24]) == (640, 480)
        records.append(dict(case=mode, image=image.relative_to(ROOT).as_posix(), sha256=sha(image),
                            render_invocations=1))
    data.update(records=records, green_channel_patches=green,
                blend_sha256=sha(OUTPUT / 'drawer_crevice_grime.blend'),
                script_sha256=sha(ROOT / 'src/vrecon/scene/manual_crevice_grime.py'),
                visual_reading='The localized mask preserves the dark recess and reduces the broad halo below the pull.')
    conditions = [
        'Use Cycles and keep the panel and its bordering profile in one mesh object.',
        'Keep independent hardware separate. Enable Only Local and keep Inside off for a concave recess.',
        'Set Distance from the profile size and check clean, recessed and hardware-adjacent patches at the shot camera.',
    ]
    recipe = dict(id='crevice_grime_local_ao', card=CARD, card_sha256=sha(RESEARCH / CARD),
        tags=['crevice dirt', 'drawer grime', 'ambient occlusion', 'only local', 'painted furniture'],
        search_phrases=['drawer grooves look too clean', 'hardware leaves a dirt halo', 'grime in painted recesses'],
        japanese_aliases=[], symptoms=['Drawer grooves look too clean', 'Hardware leaves a dirt halo'],
        target_manual_version='5.2', tested_runtime='5.2.0 LTS', tested_engine='CYCLES', tested_device='CPU',
        mechanism_probe_engine_scope='Fixed Cycles CPU renders of a green drawer front with a separate brass pull.',
        mandatory_conditions=conditions, application_checks=conditions, detail_notes=REPORT, pitfalls_and_checks=REPORT,
        source_sha256={SOURCE_PAGE: sha(SOURCE / SOURCE_PAGE)}, claims=[
            dict(id='local-ao-keeps-color-in-recess',
                statement='Only Local preserved the recess darkening while reducing additional tint below separate hardware.',
                documented=False, api_checked=True, numerically_checked=True, visually_checked=True,
                evidence_ref=MANIFEST + '#/green_channel_patches',
                supporting_evidence_refs=[MANIFEST + '#/records', MANIFEST + '#/cases'])])
    publish(46, data, recipe, reviewed_on='2026-12-08', expected_pages=25, expected_figures=75,
            summary='Twenty-five priority texture and shader entries, 75 source figures and an object-local crevice grime technique.')


if __name__ == '__main__':
    main()
