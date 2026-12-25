"""Pin measured screen-space widths for the four shutter comparisons."""

from pathlib import Path

import cv2
import numpy as np

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_25'
MANIFEST = 'evidence/feedback_25_renders_5_2_0.json'
REPORT = 'FEEDBACK_25_READING.md'
POSITION_MANIFEST = 'evidence/feedback_26_renders_5_2_0.json'
ROWS = dict(transform=[107,115],deformation=[285,293])


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['reopened'] and data['position'] == 'CENTER' and data['frame'] == 2
    cases = {}
    for row in data['records']:
        path = Path(row['image'])
        pixels = cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
        assert pixels.shape == (400,640,3)
        row.update(image=path.relative_to(ROOT).as_posix(),sha256=sha(path))
        measures = {}
        for channel,(start,end) in ROWS.items():
            columns = np.flatnonzero(pixels[start:end].mean(axis=(0,2)) > 20)
            assert columns[-1]-columns[0]+1 == len(columns)
            measures[channel] = dict(first_column=int(columns[0]),last_column=int(columns[-1]),width=len(columns))
        cases[row['case']] = measures
    sharp, quarter, long, no_deform = (cases[k] for k in (
        'shutter_off','shutter_quarter','shutter_three_quarters','deform_blur_off'))
    for channel in ROWS:
        assert sharp[channel]['width'] < quarter[channel]['width'] < long[channel]['width']
    assert all(row['deformation']['first_column'] == sharp['deformation']['first_column'] for row in cases.values())
    assert no_deform['deformation'] == sharp['deformation'] and no_deform['transform'] == long['transform']
    return dict(data,width_measurement=dict(rows_half_open=ROWS,display_rgb_threshold=20,cases=cases),
                blend_sha256=sha(OUTPUT/'motion_blur_channels.blend'),inputs_sha256={p:sha(ROOT/p) for p in (
                    'src/vrecon/scene/manual_motion_blur_channels.py','src/vrecon/scene/manual_feedback_01.py')})


def recipe(include_position=None):
    card = 'cards/motion_blur_transform_and_deformation.md'
    checks = [
        'Confirm a sharp reference pose, then hold frame, camera and shutter position constant.',
        'Check object motion and Deformation Motion flags separately for a moving silhouette.',
        'Compare the same edge with two shutter lengths and inspect a representative playback segment before delivery.',
    ]
    sources = ('render/cycles/render_settings/motion_blur.html','render/cycles/object_settings/object_data.html')
    entry = dict(id='motion_blur_transform_and_deformation',card=card,card_sha256=sha(RESEARCH/card),
        tags=['motion blur transform versus deformation','shape key motion blur','shutter length frames'],
        search_phrases=['motion blur transform versus deformation'],japanese_aliases=[],
        symptoms=['A shape-key edge has no motion blur while a moving object does','How to match shutter length in frame reconstruction'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
        mechanism_probe_engine_scope='Fixed orthographic view, one rendered frame, linear transforms and one shape key without topology change.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in sources},claims=[
            dict(id='per-object-deformation-motion',statement='Increasing centered shutter length extended both moving edges, while disabling deformation motion restored the shape-key edge alone.',
                documented=False,api_checked=True,numerically_checked=True,visually_checked=True,
                evidence_ref=MANIFEST+'#/width_measurement',supporting_evidence_refs=[MANIFEST+f'#/records/{i}' for i in range(4)])])
    if include_position is None:
        include_position = (RESEARCH/POSITION_MANIFEST).exists()
    if include_position:
        entry['search_phrases'].append('motion blur shutter position')
        entry['claims'].append(dict(id='centered-versus-offset-shutter',
            statement='At the same shutter length, shifting the exposure interval moved the constant-speed trail with little span change. A growing shape changed both position and span at its moving edge.',
            documented=False,api_checked=True,numerically_checked=True,visually_checked=True,
            evidence_ref=POSITION_MANIFEST+'#/span_measurement',
            supporting_evidence_refs=[POSITION_MANIFEST+'#/records/0',POSITION_MANIFEST+'#/records/1',
                                      POSITION_MANIFEST+'#/reused_center']))
    return entry


if __name__ == '__main__':
    publish(25,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=7,expected_figures=1,
            summary='Seven Cycles pages, one figure and one motion blur recipe with four matched frames.')
