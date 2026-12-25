"""Record matched preview settings and their measured room images."""

from pathlib import Path

import cv2
import numpy as np

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_15'
MANIFEST = 'evidence/feedback_15_renders_5_2_0.json'
REPORT = 'FEEDBACK_15_READING.md'


def evidence():
    data = read(OUTPUT/'observations.json')
    prior = read(RESEARCH/'evidence/feedback_13_renders_5_2_0.json')
    regions = prior['display_rgb_samples']['regions_xyxy']
    assert data['baseline']['max_bounces'] == 12 and data['baseline']['denoising']
    images = {}
    for row in data['records']:
        path = Path(row['image'])
        pixels = cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
        assert pixels.shape == (480,640,3)
        row.update(image=path.relative_to(ROOT).as_posix(),sha256=sha(path))
        images[row['case']] = pixels.astype(np.int16)
    baseline = images['baseline']
    cases = {case:dict(samples={k:float(pixels[y0:y1,x0:x1].mean()) for k,(x0,y0,x1,y1) in regions.items()},
                       mean_absolute_difference=float(np.abs(pixels-baseline).mean())) for case,pixels in images.items()}
    assert cases['fewer_samples']['mean_absolute_difference'] < 1
    assert cases['one_diffuse_bounce']['mean_absolute_difference'] > 2.5
    assert cases['zero_diffuse_bounces']['mean_absolute_difference'] > 9
    return dict(data,display_rgb_samples=dict(regions_xyxy=regions,cases=cases),
                inputs_sha256={p:sha(ROOT/p) for p in ('src/vrecon/scene/manual_reading_room_preview.py',
                    'runs/knowledge_pilot/feedback_11/reading_room_light_balance.blend')})


def recipe():
    card = 'cards/room_preview_bounce_budget.md'
    checks = [
        'Keep the camera, render resolution, view transform, lighting, seed and denoising fixed.',
        'Compare sample caps at the same light-path limits, then compare diffuse depth at the same sample cap.',
        'Inspect shadowed surfaces and the practical lamp against a higher-quality reference before choosing preview settings.',
    ]
    return dict(id='room_preview_bounce_budget',card=card,card_sha256=sha(RESEARCH/card),
        tags=['lower preview samples keep diffuse bounces','room lighting preview','diffuse bounce depth','Cycles sample cap'],
        japanese_aliases=[],symptoms=['Preview has darker walls than the reference render','Room lighting preview is slow'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
        mechanism_probe_engine_scope='One static denoised AgX room at 640 by 480 with fixed seed and 12 total bounces.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in ('render/cycles/render_settings/light_paths.html','render/cycles/render_settings/sampling.html')},
        claims=[dict(id='samples-preserve-tested-light-better',statement='In this room, lowering the sample cap preserved appearance more closely than reducing the diffuse bounce cap at low samples.',
            documented=False,api_checked=True,numerically_checked=True,visually_checked=True,evidence_ref=MANIFEST+'#/display_rgb_samples',
            supporting_evidence_refs=[MANIFEST+f'#/records/{i}' for i in range(4)])])


if __name__ == '__main__':
    publish(15,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=7,expected_figures=30,
            summary='Seven mesh editing pages and 30 figures. One lighting preview card and four matched renders.')
