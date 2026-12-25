"""Compare lowering the Cycles sample cap with lowering diffuse bounces."""

import json
import sys
import time
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT/'runs/knowledge_pilot/feedback_11/reading_room_light_balance.blend'


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    cycles = scene.cycles
    assert scene.render.engine == 'CYCLES' and cycles.samples == 32 and cycles.diffuse_bounces > 1
    baseline = dict(samples=cycles.samples,diffuse_bounces=cycles.diffuse_bounces,
                    max_bounces=cycles.max_bounces,adaptive_sampling=cycles.use_adaptive_sampling,
                    adaptive_threshold=cycles.adaptive_threshold,adaptive_min_samples=cycles.adaptive_min_samples,
                    denoising=cycles.use_denoising,seed=cycles.seed)
    cases = [('baseline',32,cycles.diffuse_bounces), ('fewer_samples',8,cycles.diffuse_bounces),
             ('one_diffuse_bounce',8,1), ('zero_diffuse_bounces',8,0)]
    records = []
    for name,samples,bounces in cases:
        cycles.samples = samples
        cycles.diffuse_bounces = bounces
        scene.render.filepath = str(output/f'{name}.png')
        start = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        records.append(dict(case=name,image=scene.render.filepath,samples=cycles.samples,
                            diffuse_bounces=cycles.diffuse_bounces,seconds=time.perf_counter()-start,render_invocations=1))
    data = dict(baseline=baseline,records=records,version=bpy.app.version_string,engine=scene.render.engine,
                device=cycles.device,view_transform=scene.view_settings.view_transform,exposure=scene.view_settings.exposure)
    (output/'observations.json').write_text(json.dumps(data,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
