import numpy as np

from vrecon.analysis import contact


def test_bend_keeps_bone_lengths():
    S, E, W = np.zeros(3), np.array([0.0, 0.0, -0.3]), np.array([0.0, 0.05, -0.55])
    e, w = contact.bend(S, E, W, np.array([0.1, 0.0, -0.28]), np.array([0.1, 0.3, -0.4]))
    assert np.isclose(np.linalg.norm(e - S), np.linalg.norm(E - S))
    assert np.isclose(np.linalg.norm(w - e), np.linalg.norm(W - E))


def test_depth_says_inside_and_the_way_out():
    u = np.random.default_rng(0).normal(size=(4000, 3))
    N = u / np.linalg.norm(u, axis=1, keepdims=True)
    d, way = contact.depth(np.array([[0.15, 0, 0], [0.3, 0, 0]]), 0.2 * N, N, np.zeros(len(N)))
    assert 0.03 < d[0] < 0.07 and d[1] < -0.08
    assert way[0, 0] > 0.9


def test_around_leaves_out_the_odd_sample():
    o = np.tile([0.1, 0.0, 0.0], (7, 1))
    o[3] = [-0.3, 0, 0]
    assert np.allclose(contact.around(o), [0.1, 0, 0])


def skirt(rows=12, n=48):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    h = np.linspace(0, 0.7, rows)
    r = 0.15 + 0.3 * h
    return np.stack([r[:, None] * np.cos(a), r[:, None] * np.sin(a), np.repeat(-h[:, None], n, 1)], 2)


def test_cloth_gives_way_to_a_hand_but_not_elsewhere():
    R = skirt()
    hand = np.array([[0.2, 0.0, -0.32]])
    P = contact.press(R, np.full(R.shape[:2], 0.1), hand)
    k = int(np.argmin(np.abs(R[:, 0, 2] + 0.32)))
    assert np.linalg.norm(P[k, 0, :2]) < 0.2 < np.linalg.norm(R[k, 0, :2])
    assert np.allclose(P[:, 24], R[:, 24])


def test_hem_rises_over_a_raised_foot():
    R = skirt()
    L = contact.lift(R, np.array([[0.6, 0.0, -0.45]]))
    assert L[-1, 0, 2] > -0.46 and np.allclose(L[-1, 24], R[-1, 24]) and np.allclose(L[0], R[0])
