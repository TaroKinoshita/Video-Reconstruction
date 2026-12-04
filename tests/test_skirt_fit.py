"""A skirt is made where the film shows one, and only there."""
import numpy as np
from vrecon.analysis import skirt_fit


def person(skirt):
    """Someone standing 4 m in front of the camera (looking along +y, 1.1 m high), and the outline the film would show."""
    H, W, f, T = 360, 480, 400.0, 6
    cam = np.eye(4)
    cam[:3, :3] = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
    cam[:3, 3] = 0, -4, 1.1
    K = np.zeros((70, 3))
    K[[9, 11, 13], 0], K[[10, 12, 14], 0] = 0.1, -0.1
    K[[9, 10], 2], K[[11, 12], 2], K[[13, 14], 2], K[69, 2] = 0.9, 0.5, 0.08, 1.45
    u, v = np.meshgrid(np.arange(W), np.arange(H))
    x, z = (u - W / 2) / f * 4, 1.1 - (v - H / 2) / f * 4
    legs = (abs(abs(x) - 0.1) < 0.08) & (z > 0) & (z < 0.95)
    m = legs | (abs(x) < 0.16) & (z >= 0.9) & (z < 1.7)
    if skirt:
        m |= (z > 0.4) & (z < 1.1) & (abs(x) < 0.16 + 0.45 * (1.1 - z))
    return np.repeat(K[None], T, 0), np.repeat(cam[None], T, 0), np.repeat(m[None], T, 0), f


def test_trousers_get_no_skirt():
    K, C, m, f = person(False)
    assert skirt_fit.fit(K, C, m, np.zeros_like(m), f) is None


def test_a_skirt_is_as_wide_as_the_film_shows_and_faces_outwards():
    K, C, m, f = person(True)
    V, F = skirt_fit.fit(K, C, m, np.zeros_like(m), f)
    v = V[3]
    assert abs(v[:, 2].min() - 0.4) < 0.1
    assert abs(np.ptp(v[:, 0]) - 2 * (0.16 + 0.45 * 0.7)) < 0.15
    n = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]])
    assert ((n * (v[F].mean(1) - v.mean(0)))[:, :2].sum(1) > 0).all()
