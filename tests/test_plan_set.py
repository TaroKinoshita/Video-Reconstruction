"""The plan: which things there are, what matters, and their low-poly shapes."""
import numpy as np
from vrecon.analysis import plan_set


def room():
    """A wall 6 m away, a chair 3 m away (big, a person beside it) and a small lamp far off; camera moves sideways."""
    h, w, f, n = 90, 160, 500.0, 4
    u, v = np.meshgrid((np.arange(w) + 0.5) * 4, (np.arange(h) + 0.5) * 4)
    uv = np.stack([u, v], -1)
    X, L, cams = [], [], []
    for x0 in np.linspace(0, 0.3, n):
        at = lambda z: ((u - 320) / f * z + x0, -(v - 180) / f * z)
        z, lab = np.full((h, w), 6.0), np.ones((h, w), int)
        x, y = at(5.8)
        lamp = (abs(x - 2.0) < 0.15) & (abs(y - 1) < 0.15)
        z[lamp], lab[lamp] = 5.8, 3
        x, y = at(3.0)
        chair = (abs(x) < 0.5) & (abs(y + 0.4) < 0.4)
        z[chair], lab[chair] = 3.0, 2
        C = np.eye(4)
        C[0, 3] = x0
        ray = np.stack([(u - 320) / f, -(v - 180) / f, -np.ones((h, w))], -1)
        X.append(ray * z[..., None] + C[:3, 3]), L.append(lab), cams.append(C)
    return np.stack(X), np.stack(L), np.stack(cams), uv, f


def test_one_chair_seen_four_times_is_one_important_thing():
    X, L, cams, uv, f = room()
    plan = plan_set.things(X, L, np.zeros(L.shape, bool), {1: "wall", 2: "chair", 3: "lamp"}, cams[:, :3, 3], np.array([[0.8, -0.4, -3.0]]))
    assert [p["id"] for p in plan] == ["chair_1", "lamp_1"]
    assert plan[0]["importance"] == 1 and len(plan[0]["frames"]) == 4
    assert plan[1]["importance"] > 1


def test_lowpoly_is_small_closed_and_faces_the_camera():
    X, L, cams, uv, f = room()
    V, F = plan_set.lowpoly(L[0] == 2, 1 / -X[0][..., 2], uv, cams[0], f, (640, 360), 1, 0.4)
    assert len(F) < 2500
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    _, k = np.unique(e, axis=0, return_counts=True)
    assert (k == 2).mean() > 0.97  # closed
    assert abs(V[V[:, 2] > -3.1, 0].min() + 0.5) < 0.06 and abs(V[:, 2].max() + 3.0) < 0.05 and V[:, 2].min() < -3.3
    vol = np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6
    assert vol > 0  # faces point outwards
    rough = plan_set.lowpoly(L[0] == 2, 1 / -X[0][..., 2], uv, cams[0], f, (640, 360), 2, 0.4)
    assert len(rough[1]) < 0.5 * len(F)
