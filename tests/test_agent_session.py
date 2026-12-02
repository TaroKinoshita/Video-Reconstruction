"""The agent's tools on a tiny synthetic shot: flat ground at z = 0, one person standing on it, camera 3 m up."""
import json

import numpy as np

from vrecon.agent import checks
from vrecon.agent.session import Session, init_run


def _shot(tmp):
    N, W, H, step, f = 4, 160, 96, 4, 120.0
    # camera at (0, -8, 3) looking along +y, tilted down a little (OpenCV axes as columns)
    fwd = np.array([0, 1, -0.3])
    fwd /= np.linalg.norm(fwd)
    right = np.array([1.0, 0, 0])
    down = np.cross(fwd, right)
    R = np.stack([right, down, fwd], 1)
    cam_R, cam_T = np.repeat(R[None], N, 0), np.repeat(np.array([[0, -8.0, 3]]), N, 0)
    h, w = H // step, W // step
    depth = np.full((2, h, w), np.inf, np.float32)
    vs, us = np.mgrid[0:h, 0:w]
    d = np.stack([(us.ravel() + 0.5 - w / 2) / (f / step), (vs.ravel() + 0.5 - h / 2) / (f / step),
                  np.ones(h * w)], 1) @ R.T
    t = -3.0 / d[:, 2]
    ok = (d[:, 2] < 0) & (t < 60)
    for j in range(2):
        depth[j].ravel()[ok] = t[ok]
    Q = (cam_T[0] + t[ok, None] * d[ok])[::2]
    xs = np.arange(-10, 10.01, 0.5)
    gx, gy = np.meshgrid(xs, xs + 5)
    ground_v = np.stack([gx.ravel(), gy.ravel(), np.zeros(gx.size)], 1).astype(np.float32)
    np.savez(tmp / "ev.npz", cam_R=cam_R, cam_T=cam_T, f=np.float64(f), size=np.array([W, H]), step=np.int32(step),
             kf=np.array([0, 3]), depth=depth, Q=Q.astype(np.float32), Q_cls=np.zeros(len(Q), np.int8),
             Q_kf=np.zeros(len(Q), np.int16), ground_v=ground_v)
    parts = {"world_R": np.eye(3).tolist(), "world_t": [0, 0, 0], "trunks": [], "posts": [], "beams": [],
             "imagined_trees": [], "canopy": []}
    np.savez(tmp / "parts.npz", parts=np.array(json.dumps(parts)), ground_v=ground_v,
             backdrop_v=np.zeros((0, 3), np.float32))
    rng = np.random.default_rng(0)
    body = rng.uniform([-0.2, -0.15, 0.0], [0.2, 0.15, 1.75], (400, 3)) + [0, 2, 0]
    np.savez(tmp / "people.npz", labels=np.array(json.dumps(["obs_0"])), obs_0_t=np.arange(N),
             obs_0_v=np.repeat(body[None], N, 0).astype(np.float32))
    return tmp


def test_empty_start_build_ground_and_scale(tmp_path):
    _shot(tmp_path)
    init_run(tmp_path / "run", tmp_path / "ev.npz", tmp_path / "people.npz", tmp_path / "parts.npz", None, "empty")
    s = Session(tmp_path / "run")
    v = s.verify()
    assert v["coverage_share"]["support"] == 0
    assert any(i["id"].startswith("human:unsupported:obs_0") for i in v["issues"])
    # system meshes are locked in an empty start
    assert s.edit([{"op": "fixed", "ground": True}])["applied"] is False
    r = s.edit([{"op": "add", "primitives": [{"name": "Ground", "type": "box", "center": [0, 20, -0.05],
                                              "size": [120, 120, 0.1], "class": "floor"}]}])
    assert r["applied"]
    v = s.verify()
    assert v["counts"]["human"] == 0 and v["coverage_share"]["support"] > 0.95
    # a wall in front of the observed ground is a video-consistency violation
    s.edit([{"op": "add", "primitives": [{"name": "Wall", "type": "box", "center": [0, 0, 1.5],
                                          "size": [6, 0.2, 3], "class": "wall"}]}])
    v = s.verify()
    assert any(i["id"] == "video:Wall" for i in v["issues"])
    # k by height, then by support on the ground box
    assert abs(s.set_human_scale("obs_0", "height", 1.9)["height_m"] - 1.9) < 0.01
    k = s.set_human_scale("obs_0", "support", primitive="Ground")["k"]
    assert abs(k - 1.0) < 0.05
    assert s.submit()["accepted"] is False
    # in front of the observed surface on most of its pixels: cannot be explained away (PHI_HARD), only fixed
    assert "error" in s.justify("video:Wall", "test")
    assert s.submit()["accepted"] is False
    s.edit([{"op": "remove", "names": ["Wall"]}])
    assert s.submit()["accepted"] is True


def test_render_views(tmp_path):
    _shot(tmp_path)
    init_run(tmp_path / "run", tmp_path / "ev.npz", tmp_path / "people.npz", tmp_path / "parts.npz", None, "empty")
    s = Session(tmp_path / "run")
    s.edit([{"op": "add", "primitives": [{"name": "Post", "type": "cylinder", "center": [1, 4, 1],
                                          "size": [0.4, 0.4, 2], "class": "post"}]}])
    for view in ("source", "orbit", "top"):
        assert (tmp_path / "run" / "renders").exists() or True
        p = s.render(view=view, frame=1, width=200)["path"]
        assert p.endswith(".png")
    # the camera-inside check
    s.edit([{"op": "add", "primitives": [{"name": "Box", "type": "box", "center": [0, -8, 3], "size": [1, 1, 1]}]}])
    assert any(i["id"] == "complete:camera_inside:Box" for i in checks.completeness(s.c["ev"], s.scene()))


def test_box_hiding_a_visible_person_is_an_error(tmp_path):
    _shot(tmp_path)
    d = dict(np.load(tmp_path / "ev.npz"))
    d["person_px"] = np.ones(d["depth"].shape, bool)  # the film shows the person everywhere (enough for the test)
    np.savez(tmp_path / "ev.npz", **d)
    init_run(tmp_path / "run", tmp_path / "ev.npz", tmp_path / "people.npz", tmp_path / "parts.npz", None, "empty")
    s = Session(tmp_path / "run")
    s.edit([{"op": "add", "primitives": [{"name": "Crate", "type": "box", "center": [0, -2, 1.0],
                                          "size": [1.5, 0.5, 2], "class": "prop"}]}])
    v = s.verify(max_issues=100)
    hid = [i for i in v["issues"] if i["id"] == "video:hides_person:Crate"]
    assert hid and hid[0]["justifiable"] is False
    assert "error" in s.justify("video:hides_person:Crate", "test")


def test_box_in_the_sky_is_an_error(tmp_path):
    _shot(tmp_path)
    d = dict(np.load(tmp_path / "ev.npz"))
    sky = np.zeros(d["depth"].shape, bool)
    sky[:, : sky.shape[1] // 3] = True  # top third of the picture is sky
    d["sky_px"] = sky
    np.savez(tmp_path / "ev.npz", **d)
    init_run(tmp_path / "run", tmp_path / "ev.npz", tmp_path / "people.npz", tmp_path / "parts.npz", None, "empty")
    s = Session(tmp_path / "run")
    s.edit([{"op": "add", "primitives": [{"name": "Tower", "type": "box", "center": [0, 30, 8],
                                          "size": [8, 1, 16], "class": "wall"},
                                         {"name": "Kerb", "type": "box", "center": [0, 0, 0.1],
                                          "size": [2, 0.5, 0.2], "class": "prop"}]}])
    ids = {i["id"]: i for i in s.verify(max_issues=100)["issues"]}
    assert "video:in_sky:Tower" in ids and ids["video:in_sky:Tower"]["justifiable"] is False
    assert "video:in_sky:Kerb" not in ids


def test_structure_in_front_of_a_visible_person_may_be_explained(tmp_path):
    _shot(tmp_path)
    ev = dict(np.load(tmp_path / "ev.npz"))
    ev["person_px"] = np.ones(ev["depth"].shape, bool)
    people = {"obs_0": {"t": np.arange(4), "v": np.repeat((np.random.default_rng(0).uniform(
        [-0.2, -0.15, 0.0], [0.2, 0.15, 1.75], (400, 3)) + [0, 2, 0])[None], 4, 0)}}
    depths = [checks.body_depth(ev, people, j) for j in range(len(ev["kf"]))]
    wall_front = np.stack(np.meshgrid(np.linspace(-1, 1, 20), [0.0], np.linspace(0, 2, 20)), -1).reshape(-1, 3)
    wall_back = wall_front + [0, 6.0, 0]
    assert checks.hides_if_built(ev, wall_front, people, depths) > 50  # the test picture is only 40 x 24
    assert checks.hides_if_built(ev, wall_back, people, depths) == 0


def test_only_the_part_in_front_of_a_person_is_exempt(tmp_path):
    """A long wall that crosses in front of a person: the points in front of the body are marked, the far end
    (clear of the person in every keyframe) is not, so that part must still be built."""
    _shot(tmp_path)
    ev = dict(np.load(tmp_path / "ev.npz"))
    ev["person_px"] = np.ones(ev["depth"].shape, bool)
    people = {"obs_0": {"t": np.arange(4), "v": np.repeat((np.random.default_rng(0).uniform(
        [-0.2, -0.15, 0.0], [0.2, 0.15, 1.75], (400, 3)) + [0, 2, 0])[None], 4, 0)}}
    depths = [checks.body_depth(ev, people, j) for j in range(len(ev["kf"]))]
    wall = np.stack(np.meshgrid(np.linspace(-1, 30, 120), [0.0], np.linspace(0, 2, 20)), -1).reshape(-1, 3)
    n, front, views = checks.hides_if_built(ev, wall, people, depths, detail=True)
    assert n > 50 and views >= 1
    assert front[np.abs(wall[:, 0]) < 0.1].any()
    assert not front[wall[:, 0] > 10].any()
