"""Attach the matched visual result to the existing bevel card."""

from pathlib import Path

import cv2
import numpy as np

from checkpoint_feedback_20 import recipe
from checkpoint_materials import RESEARCH, ROOT, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_21'
EXPECTED = dict(narrow_clamped=0,narrow_smaller=3,wider_strip=28)


def evidence():
    data = read(OUTPUT/'observations.json')
    prior = read(RESEARCH/'evidence/feedback_20_geometry_5_2_0.json')
    geometry = ROOT/'runs/knowledge_pilot/feedback_20/panel_bevel_cases.blend'
    assert sha(geometry) == prior['blend_sha256']
    assert data['reopened'] and data['engine'] == 'CYCLES' and data['samples'] == 8
    measures = {}
    for row in data['records']:
        path = Path(row['image'])
        pixels = cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
        assert pixels.shape == (480,640,3)
        row.update(image=path.relative_to(ROOT).as_posix(),sha256=sha(path))
        profile = pixels[190:300,160:480].mean(axis=(1,2))
        dark_rows = np.flatnonzero(profile < 40) + 190
        name = row['case']
        assert len(dark_rows) == EXPECTED[name]
        measures[name] = dict(dark_rows=dark_rows.tolist(),dark_row_count=len(dark_rows),
                              min_row_rgb=float(profile.min()),max_row_rgb=float(profile.max()),
                              strip_area_m2=prior['cases'][name]['evaluated']['strip_area'])
    assert measures.keys() == EXPECTED.keys()
    return dict(data,dark_inlay_band=dict(region_xyxy=[160,190,480,300],threshold_rgb=40,cases=measures),
                blend_sha256=sha(OUTPUT/'panel_bevel_visual.blend'),inputs_sha256={
                    'runs/knowledge_pilot/feedback_20/panel_bevel_cases.blend':sha(geometry),
                    'src/vrecon/scene/manual_bevel_panel_lighting.py':sha(ROOT/'src/vrecon/scene/manual_bevel_panel_lighting.py'),
                })


if __name__ == '__main__':
    publish(21,evidence(),recipe(include_visual=True),reviewed_on='2026-12-07',expected_pages=7,expected_figures=1,
            registry_number=20,summary='Seven mesh and modifier pages, one figure and three matched visuals for the existing bevel card.')
