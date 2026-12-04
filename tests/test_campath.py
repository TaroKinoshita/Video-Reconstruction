import numpy as np

from vrecon.analysis.campath import quats, rots, smooth


def pan(n=120, speed=1.5):
    a = np.radians(speed) * np.arange(n) + 0.1 * np.sin(np.arange(n) / 20)
    M = np.tile(np.eye(4), (n, 1, 1))
    M[:, 0, 0] = M[:, 1, 1] = np.cos(a)
    M[:, 0, 1], M[:, 1, 0] = -np.sin(a), np.sin(a)
    M[:, 0, 3] = np.arange(n) * 0.02
    return M


def test_stairs_in_speed_go_and_the_path_stays():
    true, rng = pan(), np.random.default_rng(0)
    k = np.unique(np.linspace(0, 119, 30, dtype=int))
    q = quats(true[:, :3, :3])
    noisy = q[k] + rng.normal(0, 0.002, (len(k), 4))
    M = true.copy()
    M[:, :3, :3] = rots(np.stack([np.interp(np.arange(120), k, y) for y in noisy.T], 1))  # straight lines between samples
    out = smooth(M)

    def jolt(X):
        return np.linalg.norm(np.diff(X[:, :3, :3], 2, axis=0), axis=(1, 2)).max()

    assert jolt(out) < 0.35 * jolt(M)
    assert np.abs(out - true).max() < 0.012


def test_quaternions_round_trip():
    R = pan(200, 4)[:, :3, :3]
    assert np.abs(rots(quats(R)) - R).max() < 1e-9
