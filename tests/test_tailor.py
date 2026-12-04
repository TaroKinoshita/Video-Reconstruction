"""Clothes are surfaces around the body; lamps and colours follow from the film."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from stage_tone import solve  # noqa: E402
from vrecon.analysis.tailor import net, solid  # noqa: E402


def closed(F):
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    return (np.unique(E, axis=0, return_counts=True)[1] == 2).all()


def test_net_is_a_closed_surface_on_the_zero_level():
    g = np.linalg.norm(np.stack(np.meshgrid(*[np.arange(20.0)] * 3, indexing="ij")) - 9.6, axis=0) - 6
    P, Q = net(g)
    assert np.abs(np.linalg.norm(P - 9.6, axis=1) - 6).max() < 0.3
    assert closed(np.concatenate([Q[:, :3], Q[:, [0, 2, 3]]]))


def test_solid_has_no_open_edge():
    x, y = np.meshgrid(np.arange(5.0), np.arange(4.0))
    P = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
    assert closed(solid(P, P + [0, 0, 0.1], 4, 5)[1])


def test_lamps_come_back_from_the_film():
    r = np.random.default_rng(1)
    h, w = 50, 70
    ids = np.zeros((2, h, w), int)
    ids[:, :, 35:] = 1
    gx = np.linspace(0.1, 1, w)[None, None, :, None]
    P = np.stack([np.broadcast_to(gx, (2, h, w, 3)), np.broadcast_to(gx[:, :, ::-1], (2, h, w, 3))], 1) * 0.2
    F = 2.0 * P[:, 0] + 0.5 * P[:, 1] + r.normal(0, 0.002, (2, h, w, 3))
    L, A, _, err, _ = solve(P, F, np.ones(ids.shape), ids, [], ["a", "world"], 2, [False, False])
    assert L[0].mean() > 1.3 * L[1].mean() and err < 0.15  # held near one common strength on purpose
