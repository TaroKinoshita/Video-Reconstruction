"""Attach the matched shutter-position evidence to the motion-blur card."""

from pathlib import Path

import cv2
import numpy as np

from checkpoint_feedback_25 import ROWS, recipe
from checkpoint_materials import RESEARCH, ROOT, read, sha
from checkpoint_render_study import publish


OUTPUT = ROOT/'runs/knowledge_pilot/feedback_26'


def widths(path):
    pixels = cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
    assert pixels.shape == (400,640,3)
    measures = {}
    for channel,(start,end) in ROWS.items():
        columns = np.flatnonzero(pixels[start:end].mean(axis=(0,2)) > 20)
        first,last = int(columns[0]),int(columns[-1])
        measures[channel] = dict(first_column=first,last_column=last,span_px=last-first+1,midpoint_px=(first+last)/2)
    return measures


def evidence():
    data = read(OUTPUT/'observations.json')
    source = ROOT/'runs/knowledge_pilot/feedback_25/motion_blur_channels.blend'
    previous = read(RESEARCH/'evidence/feedback_25_renders_5_2_0.json')
    assert sha(source) == previous['blend_sha256']
    assert data['frame'] == previous['frame'] == 2 and data['samples'] == previous['samples'] == 32
    center = next(row for row in previous['records'] if row['case']=='shutter_three_quarters')
    center_image = ROOT/center['image']
    assert sha(center_image) == center['sha256']
    measures = dict(center=widths(center_image))
    for row in data['records']:
        path = Path(row['image'])
        assert row['shutter_frames'] == center['shutter_frames'] == .75
        row.update(image=path.relative_to(ROOT).as_posix(),sha256=sha(path))
        measures[row['case']] = widths(path)
    start, mid, end = (measures[name]['transform'] for name in ('start','center','end'))
    assert 85 < start['midpoint_px']-mid['midpoint_px'] < 91
    assert 85 < mid['midpoint_px']-end['midpoint_px'] < 91
    assert max(r['span_px'] for r in (start,mid,end))-min(r['span_px'] for r in (start,mid,end)) <= 2
    assert len({row['deformation']['first_column'] for row in measures.values()}) == 1
    assert measures['start']['deformation']['last_column'] > measures['center']['deformation']['last_column'] > measures['end']['deformation']['last_column']
    return dict(data,reused_center=center,span_measurement=dict(rows_half_open=ROWS,display_rgb_threshold=20,cases=measures),
                inputs_sha256={p:sha(ROOT/p) for p in ('src/vrecon/scene/manual_motion_blur_shutter_position.py',
                    'runs/knowledge_pilot/feedback_25/motion_blur_channels.blend')})


if __name__ == '__main__':
    publish(26,evidence(),recipe(include_position=True),reviewed_on='2026-12-07',expected_pages=13,expected_figures=12,
            registry_number=25,summary='Complete Matrix Utilities review with thirteen pages and twelve figures. Two new shutter-position renders in the existing motion blur card.')
