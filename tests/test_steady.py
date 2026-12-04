import numpy as np

from vrecon.analysis.steady import carry_on, steady

rng = np.random.default_rng(0)
BODY = rng.normal(0, 0.35, (70, 3)) * [0.5, 0.4, 1.3]
BODY -= (BODY[9] + BODY[10]) / 2


def walk(n=40):
    ts = np.arange(n) * 3
    root = np.stack([0.02 * ts, 9 - 0.03 * ts, np.ones(n)], 1)
    return ts, root, root[:, None] + BODY, np.tile([0.0, 0, 1.6], (n, 1))


def test_a_jump_in_depth_is_taken_out():
    ts, root, K, eye = walk()
    M = K.copy()
    for i, f in ((14, 0.85), (15, 0.6), (16, 0.6), (17, 0.9)):  # nearer, but the same in the picture and the same size
        M[i] += (f - 1) * (root[i] - eye[i])
    V, out, rep = steady(M.copy(), M, eye, ts)
    assert np.abs(out - K).max() < 0.2
    assert {45, 48} <= set(rep["jumps"])


def test_one_wrong_pose_is_rebuilt():
    ts, root, K, eye = walk()
    M = K.copy()
    M[20] = root[20] + BODY * [-1, -1, 1]
    _, out, rep = steady(M.copy(), M, eye, ts)
    assert rep["poses"] == [60] and np.abs(out[20] - K[20]).max() < 0.1


def test_fast_real_motion_stays():
    ts, root, K, eye = walk()
    root = root + np.stack([0 * ts, 0 * ts, 0.5 * np.maximum(0, 1 - ((ts - 60) / 9.0) ** 2)], 1)  # a jump, 0.75 s
    a = np.interp(ts, [50, 62], [0, 2.5])  # and a quick turn
    R = np.stack([np.stack([np.cos(a), -np.sin(a), 0 * a], 1), np.stack([np.sin(a), np.cos(a), 0 * a], 1),
                  np.stack([0 * a, 0 * a, 1 + 0 * a], 1)], 1)
    K = root[:, None] + np.einsum("nij,kj->nki", R, BODY)
    _, out, rep = steady(K.copy(), K, eye, ts)
    assert not rep["jumps"] and not rep["poses"]
    assert np.abs(out - K).max() < 0.12


def test_wrong_poses_at_the_start_are_replaced():
    ts, root, K, eye = walk()
    M = K.copy()
    M[:2] = root[:2, None] + BODY * [-1, -1, 1]
    _, out, rep = steady(M.copy(), M, eye, ts)
    assert rep["poses"] == [0, 3] and np.abs(out[:2] - K[:2]).max() < 0.1


def test_unmeasured_people_carry_on():
    ts, root, K, _ = walk()
    keep = (ts < 45) | (ts > 78)
    keep[-8:] = False  # ends at frame 93, the cut goes on
    V, out, t = carry_on(K[keep].copy(), K[keep], ts[keep], 118, lambda q, f: "out" if f > 108 else "edge", np.ones(keep.sum()))
    assert np.diff(t).max() == 3 and t[0] == 0 and 105 <= t[-1] <= 111
    want = np.stack([0.02 * t, 9 - 0.03 * t, np.ones(len(t))], 1)
    assert np.abs((out[:, 9] + out[:, 10]) / 2 - want).max() < 0.02
    _, _, t = carry_on(K[keep].copy(), K[keep], ts[keep], 118, lambda q, f: "in", np.ones(keep.sum()))
    assert t[-1] == 93  # in the middle of the picture nobody is moved without being seen
