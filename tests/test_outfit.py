"""Clothes are objects of their own, outside the body they cover."""
import numpy as np
from vrecon.analysis import garment


def test_coat_tail_hangs_over_both_legs():
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    legs = [np.c_[x + 0.07 * np.cos(a), 0.07 * np.sin(a), np.full(24, z)] for x in (-0.12, 0.12) for z in np.arange(0.6, 1.4, 0.02)]
    V = np.concatenate(legs)
    K = np.zeros((70, 3))
    K[9], K[10], K[69] = (0.12, 0, 1), (-0.12, 0, 1), (0, 0, 1.5)
    T, F = garment.coat_tail(V[None], K[None], np.full(len(V), "hips", object))
    R = T[0].reshape(8, 40, 3)[-1]
    assert R[:, 0].max() > 0.19 and R[:, 1].max() > 0.07  # around both, also in the gap between them
    assert np.abs(R[np.abs(R[:, 0]) < 0.05][:, 1]).min() > 0.06
    assert F.max() == 8 * 40 - 1


def test_pinned_thing_is_closed_and_stands_off():
    V = np.random.default_rng(0).normal(size=(50, 3)) * [0.02, 0, 0.02]
    N, K = np.tile([0, -1.0, 0], (50, 1)), np.zeros((70, 3))
    K[69] = (0, 0, 0.5)
    for kind in ("disc", "square", "bow"):
        P, F, rgb, _ = garment.pinned([V], [N], np.linalg.norm(V, axis=1), K, K[None], {"kind": kind, "size": [0.01, 0.01], "rgb": [1, 0, 0], "off": 0.01})
        assert P[0][:, 1].max() < -0.009
        E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
        assert (np.unique(E, axis=0, return_counts=True)[1] == 2).all()
