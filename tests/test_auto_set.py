"""A set made from measured depth: a wall, a box in front of it, one person, some sky."""
import numpy as np
from vrecon.analysis import auto_set


def scene(x=0.0):
    """Depth of a wall 10 m away and a box 4 m away, for a camera moved x metres to the right; film 640x360, f 500."""
    h, w, f = 90, 160, 500.0
    u, v = np.meshgrid((np.arange(w) + 0.5) * 4, (np.arange(h) + 0.5) * 4)
    X = (u - 320) / f * 4 + x
    box = (np.abs(X) < 0.6) & (np.abs(v - 180) / f * 4 < 0.5)
    cam = np.eye(4)
    cam[0, 3] = x
    return np.where(box, 4.0, 10.0), np.stack([u, v], -1), cam, f


def test_surfaces_lie_on_what_was_measured():
    z, uv, cam, f = scene()
    no = np.zeros((1, *z.shape), bool)
    parts, used = auto_set.build(z[None], uv, no, no, cam[None], f, (640, 360))
    assert used == [0, 0] and len(parts) == 2  # the surface, and the background behind it
    V, Q, M = parts[0]
    assert Q.max() < len(V) == len(M) and M.min() >= 0 and M.max() <= 1
    d = -V[:, 2]
    assert np.mean(np.minimum(abs(d - 10), abs(d - 4)) < 0.3) > 0.97
    span = np.ptp(d[Q], axis=1)
    assert np.mean(span > 3) < 0.005  # torn at the jump, no sheets from box to wall


def test_people_are_taken_out_and_sky_left_out():
    z, uv, cam, f = scene()
    z = np.full_like(z, 10.0)
    man, sky = np.zeros((2, 1, *z.shape), bool)
    man[0, 30:70, 60:80], sky[0, :15] = True, True
    z[man[0]] = 3.0
    parts, _ = auto_set.build(z[None], uv, man, sky, cam[None], f, (640, 360))
    V = parts[0][0]
    assert (-V[:, 2]).min() > 9
    assert V[:, 1].max() < (180 - 12 * 4) / f * 10 + 0.5


def test_a_second_frame_adds_only_what_is_new():
    a, b = scene(), scene(0.05)
    no = np.zeros((2, *a[0].shape), bool)
    _, used = auto_set.build(np.stack([a[0], b[0]]), a[1], no, no, np.stack([a[2], b[2]]), a[3], (640, 360))
    assert len(set(used)) == 1


def test_what_the_film_looks_through_is_removed():
    no = np.zeros((4, 90, 160), bool)
    S = [scene(x) for x in (0.0, 0.4, 0.8, 1.2)]
    z = np.stack([s[0] for s in S])
    z[2, 10:30, 10:150] = 2.0  # one frame's depth is wrong there
    parts, _ = auto_set.build(z, S[0][1], no, no, np.stack([s[2] for s in S]), S[0][3], (640, 360))
    d = np.concatenate([-V[:, 2] for V, _, _ in parts])
    assert (d < 3).mean() < 0.01
