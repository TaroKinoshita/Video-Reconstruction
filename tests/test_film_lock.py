import cv2
import numpy as np

from vrecon.analysis import film_lock


def test_hips_follow_the_film_not_the_noisy_estimates():
    rng = np.random.default_rng(0)
    tex = cv2.GaussianBlur(rng.integers(0, 255, (90, 60)).astype(np.uint8), (0, 0), 1.2)
    n = 40
    true = np.stack([100 + 2.0 * np.arange(n), 90 + 4 * np.sin(np.arange(n) / 2)], 1)  # walks and bobs
    grey = []
    for x, y in true:
        M = np.array([[1, 0, x - 30], [0, 1, y - 70]], np.float32)
        grey.append(cv2.warpAffine(tex, M, (320, 200), borderValue=0))
    ts = np.arange(0, n, 3)
    box = np.array([[-18, -50], [18, -50], [-14, 0], [14, 0]])
    est = true[ts][:, None] + box + rng.normal(0, 3, (len(ts), 1, 2))
    got = film_lock.follow(grey, lambda t: grey[t] > 0, ts, est)
    err = lambda a: np.abs(a - true[ts] - (a - true[ts]).mean(0)).mean()  # noqa: E731
    assert err(got) < 0.6 * err(est[:, 2:].mean(1))


def test_camera_shake_is_found():
    n, f, size = 25, 500.0, (640, 360)
    rng = np.random.default_rng(1)
    X = np.c_[rng.uniform(-4, 4, 200), rng.uniform(-2, 2, 200), rng.uniform(-14, -7, 200)]
    C = np.tile(np.eye(4), (n, 1, 1))
    C[:, 0, 3] = 0.05 * np.arange(n)
    shake = rng.normal(0, 0.006, (n, 2))
    T = []
    for t in range(n):
        R, _ = cv2.Rodrigues(np.r_[shake[t], 0])
        q = (X - C[t, :3, 3]) @ R
        T.append(np.c_[-q[:, 0] / q[:, 2] * f + 320, q[:, 1] / q[:, 2] * f + 180])
    _, a, b = film_lock.lock_camera(C, f, size, [(12, np.array(T))])
    assert b < 0.3 * a
