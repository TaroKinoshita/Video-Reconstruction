"""Record the matched pane and curtain comparisons."""

from pathlib import Path

import cv2
import numpy as np

from checkpoint_materials import RESEARCH, ROOT, SOURCE, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_16'
MANIFEST = 'evidence/feedback_16_renders_5_2_0.json'
REPORT = 'FEEDBACK_16_READING.md'
REGIONS = dict(aperture=[212,166,273,194],floor_patch=[275,358,302,369],
               near_curtain=[292,156,303,186],lamp_wall=[558,253,583,285])


def evidence():
    data = read(OUTPUT/'observations.json')
    assert data['samples'] == 8 and data['diffuse_bounces'] == 4
    assert len(set(data['reopened']['panes'])) == 4 and data['reopened']['visible_shadow']
    cases = {}
    for row in data['records']:
        path = Path(row['image'])
        pixels = cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
        assert pixels.shape == (480,640,3)
        row.update(image=path.relative_to(ROOT).as_posix(),sha256=sha(path))
        cases[row['case']] = {k:float(pixels[y0:y1,x0:x1].mean()) for k,(x0,y0,x1,y1) in REGIONS.items()}
    open_aperture, clear, override, drawn = (cases[k] for k in ('open_unglazed','open_clear','open_override','drawn_override'))
    assert open_aperture['floor_patch'] - clear['floor_patch'] > 30
    assert override['floor_patch'] - open_aperture['floor_patch'] > 15
    assert override['floor_patch'] - drawn['floor_patch'] > 60
    assert max(r['lamp_wall'] for r in cases.values()) - min(r['lamp_wall'] for r in cases.values()) < 1
    return dict(data,display_rgb_samples=dict(regions_xyxy=REGIONS,cases=cases),
                blend_sha256=sha(OUTPUT/'reading_room_glazing.blend'),inputs_sha256={p:sha(ROOT/p) for p in (
                    'src/vrecon/scene/manual_reading_room_glazing.py','src/vrecon/scene/manual_reading_room_curtains.py',
                    'src/vrecon/scene/manual_feedback_01.py','runs/knowledge_pilot/feedback_10/reading_room_curtains.blend')})


def recipe():
    card = 'cards/curtains_and_glazing_daylight.md'
    checks = [
        'Start with unglazed and open curtains and keep the camera, Sun controls and exposure fixed.',
        'Compare clear panes with standard shadows and check the visible facade and floor patch separately.',
        'Hold the pane setting fixed while checking curtain coverage and record any deliberate shadow override.',
    ]
    return dict(id='curtains_and_glazing_daylight',card=card,card_sha256=sha(RESEARCH/card),
        tags=['curtains and glazing daylight','window glass and curtain coverage','combined curtain and pane shadows'],
        search_phrases=['window glass and curtain coverage','pane shadow override with drawn curtains'],
        japanese_aliases=[],symptoms=['Closing curtains blocks a floor patch despite the pane shadow override',
                                   'Glass reflection obscures the view through open curtains'],
        target_manual_version='5.2',tested_runtime='5.2.0 LTS',tested_engine='CYCLES',tested_device='CPU',
        mechanism_probe_engine_scope='Fixed room at 8 denoised samples, static single-surface curtains and closed clear panes.',
        mandatory_conditions=checks,application_checks=checks,detail_notes=REPORT,pitfalls_and_checks=REPORT,
        source_sha256={p:sha(SOURCE/p) for p in ('render/shader_nodes/shader/glass.html','render/shader_nodes/shader/translucent.html',
                                                 'render/cycles/object_settings/object_data.html')},
        claims=[dict(id='pane-shadows-and-curtain-coverage',statement='The pane shadow override restored broad floor light with open curtains, and drawing the curtains reduced that patch with the same pane setting.',
            documented=False,api_checked=True,numerically_checked=True,visually_checked=True,evidence_ref=MANIFEST+'#/display_rgb_samples',
            supporting_evidence_refs=[MANIFEST+f'#/records/{i}' for i in range(4)]+[MANIFEST+'#/reopened'])])


if __name__ == '__main__':
    publish(16,evidence(),recipe(),reviewed_on='2026-12-07',expected_pages=7,expected_figures=13,
            summary='Seven face-editing pages, thirteen figures, one combined glazing and curtain card and four matched renders.')
