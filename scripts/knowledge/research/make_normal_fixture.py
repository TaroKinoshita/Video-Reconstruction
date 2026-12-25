"""Create an original analytic normal-data PNG; no external image input."""
from pathlib import Path
import hashlib
import json
import cv2
import numpy as np


def make():
    root = Path(__file__).resolve().parents[3]/'runs/manual_5_2/experiments/cloth_04'
    root.mkdir(parents=True,exist_ok=True)
    u,v = np.meshgrid(np.linspace(0,1,256),np.linspace(1,0,256))
    directions = np.stack([-.65*np.cos(8*np.pi*u),-.35*np.cos(6*np.pi*v),np.ones_like(u)],axis=-1)
    directions /= np.linalg.norm(directions,axis=-1,keepdims=True)
    rgb = np.rint((directions*.5+.5)*255).astype(np.uint8)
    ok,png = cv2.imencode('.png',rgb[:,:,::-1])
    if not ok:
        raise RuntimeError('Normal fixture encoding failed')
    path = root/'analytic_normal_opengl.png'
    path.write_bytes(png.tobytes())
    data = {'file':path.name,'size':[256,256],'channels':'RGB, 8-bit PNG, opaque',
        'meaning':'Normalized analytic direction field; no photograph, bake, imported material or calibrated physical relief.',
        'formula':'normalize((-0.65*cos(8*pi*u), -0.35*cos(6*pi*v), 1)); RGB=(normal+1)/2',
        'row_order':'Top row v=1; u increases left to right. OpenGL positive-Y encoding.',
        'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (root/'normal_fixture.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(data,indent=2))
    # A biased Y component makes the convention comparison less ambiguous than
    # a symmetric periodic pattern, whose inverted features mainly change phase.
    biased = np.stack([-.65*np.cos(8*np.pi*u),.3-.35*np.cos(6*np.pi*v),np.ones_like(u)],axis=-1)
    biased /= np.linalg.norm(biased,axis=-1,keepdims=True)
    rgb = np.rint((biased*.5+.5)*255).astype(np.uint8)
    ok,png = cv2.imencode('.png',rgb[:,:,::-1])
    if not ok:
        raise RuntimeError('Biased normal fixture encoding failed')
    path = root/'analytic_normal_asymmetric_opengl.png'
    path.write_bytes(png.tobytes())
    data = {**data,'file':path.name,'formula':'normalize((-0.65*cos(8*pi*u), 0.3-0.35*cos(6*pi*v), 1)); RGB=(normal+1)/2',
        'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'purpose':'Additional two-render convention diagnostic; not a natural material or measured normal bake.'}
    (root/'normal_fixture_asymmetric.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(data,indent=2))


if __name__ == '__main__':
    make()
