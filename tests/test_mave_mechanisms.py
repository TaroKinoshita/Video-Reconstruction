"""Mechanisms taken from MAVE's code (docs/MAVE_CODE_READ.md section 4): wrong bodies, per-part smoothing, measured walls
with openings, vehicles."""
import numpy as np

from vrecon.analysis import body_check, steady, vehicles, walls


def test_stray_body_neck_outside_own_box():
    box = {t: np.array([100.0, 100, 200, 400]) for t in range(10)}
    necks = np.array([[150.0, 150]] * 10)
    necks[4] = [400, 150]  # fitted to someone standing to the right
    bad, rep = body_check.wrong_bodies(list(range(10)), necks, "a", {"a": box})
    assert bad.tolist() == [i == 4 for i in range(10)] and rep["stray"] == [4]


def test_mask_taken_over_by_another_person():
    own = {t: np.array([100.0, 100, 200, 400]) for t in range(60)}
    other = {t: np.array([300.0, 100, 400, 400]) for t in range(60)}
    for t in range(30, 36):  # the tracker grew this mask over the other person
        own[t] = np.array([100.0, 100, 400, 400])
    taken = body_check.taken_over(own, [other])
    assert set(range(30, 36)) <= taken and not taken & set(range(0, 28)) and not taken & set(range(38, 60))


def _body(n=40, seed=0):
    rng = np.random.default_rng(seed)
    K = np.zeros((n, 70, 3))
    base = rng.normal(0, 0.3, (70, 3))
    base[[9, 10]] = [[-0.1, 0, 1.0], [0.1, 0, 1.0]]
    base[69] = [0, 0, 1.5]
    base[[0, 1, 2, 3, 4]] = [[0, 0.1, 1.65], [-0.03, 0.1, 1.68], [0.03, 0.1, 1.68], [-0.07, 0.03, 1.66], [0.07, 0.03, 1.66]]
    base[[41, 62]] = [[0.5, 0, 1.0], [-0.5, 0, 1.0]]
    for i in range(n):
        a = 0.08 * rng.normal()  # torso shake about the vertical
        R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        root = (base[9] + base[10]) / 2
        K[i] = root + (base - root) @ R.T
    V = K[:, :, :].copy()
    return V, K


def test_smooth_parts_takes_out_torso_shake_and_keeps_shape():
    V, K = _body()
    ts = np.arange(0, 80, 2)
    V2, K2, rep = steady.smooth_parts(V, K, ts)
    turn = lambda K_: [np.arctan2(*(K_[i, 6] - K_[i, 5])[[1, 0]]) for i in range(len(K_))]  # noqa: E731
    assert np.std(np.diff(turn(K2))) < 0.5 * np.std(np.diff(turn(K)))
    # the body keeps its size: distances between joints unchanged
    assert np.allclose(np.linalg.norm(K2[:, 5] - K2[:, 9], axis=1), np.linalg.norm(K[:, 5] - K[:, 9], axis=1), atol=1e-6)
    assert rep["torso_turn_removed_deg"] > 0


def _room():
    """A wall along x at y = 4 from x = 0 to 6, 2.5 m tall, with a doorway x 2-3, z 0-2.1; a far wall at y = 8 behind it."""
    rng = np.random.default_rng(1)
    P = np.c_[rng.uniform(0, 6, 40000), 4 + rng.normal(0, 0.02, 40000), rng.uniform(0, 2.5, 40000)]
    door = (P[:, 0] > 2) & (P[:, 0] < 3) & (P[:, 2] < 2.1)
    return P[~door]


def test_measured_wall_and_its_doorway():
    P = _room()
    found = walls.measured(P)
    assert len(found) == 1 and found[0]["axis"] == "x" and abs(found[0]["at"] - 4) < 0.05
    w = found[0]
    eyes = np.array([[x, 0.5, 1.6] for x in np.linspace(1, 5, 8)])
    rng = np.random.default_rng(2)
    seen = []
    for e in eyes:  # what each camera sees: the wall, and through the doorway the far wall at y = 8
        far = np.c_[rng.uniform(0, 6, 6000), np.full(6000, 8.0), rng.uniform(0, 2.5, 6000)]
        s = (4 - e[1]) / (far[:, 1] - e[1])
        X = e + s[:, None] * (far - e)
        through = (X[:, 0] > 2) & (X[:, 0] < 3) & (X[:, 2] < 2.1)
        near = P[rng.choice(len(P), 3000, replace=False)]
        seen.append(np.concatenate([near, far[through]]))
    got = walls.openings(w, eyes, seen)
    assert len(got["holes"]) == 1
    a, b, lo, hi = got["holes"][0]
    start = w["from"]
    assert abs(start + a - 2) <= 0.3 and abs(start + b - 3) <= 0.3 and lo == 0 and abs(hi - 2.1) <= 0.3


def _car_points(cx, cy, heading, rng, n=300):
    a = np.array([np.cos(heading), np.sin(heading)])
    s = np.array([-a[1], a[0]])
    u, w, z = rng.uniform(-2.2, 2.2, n), rng.uniform(-0.9, 0.9, n), rng.uniform(0.2, 1.45, n)
    xy = np.array([cx, cy]) + u[:, None] * a + w[:, None] * s
    return np.c_[xy, z]


def test_vehicle_driving_and_parked():
    rng = np.random.default_rng(3)
    t = np.arange(0, 60, 2)
    eyes = np.tile([0.0, -10.0, 1.5], (len(t), 1))
    drive = [_car_points(-8 + 0.5 * i, 5, 0.0, rng) for i in range(len(t))]  # 15 m along +x over 2.5 s
    d = vehicles.describe(t, drive, eyes, 24.0)
    assert d["moving"], d["why"]
    assert all(abs(p[4]) < 0.2 for p in d["path"])  # heading along +x, never flipped
    assert 1.6 <= d["size"][0] <= 2.6 and 3.5 <= d["size"][1] <= 5.0
    parked = [_car_points(5, 5, 0.6, rng) for _ in t]
    p = vehicles.describe(t, parked, eyes, 24.0)
    assert not p["moving"] and abs(((p["path"][0][4] - 0.6 + np.pi / 2) % np.pi) - np.pi / 2) < 0.15
    jumpy = [_car_points(5 + (6 if i >= len(t) // 2 else 0), 5, 0.0, rng) for i in range(len(t))]  # one slip, not driving
    assert not vehicles.describe(t, jumpy, eyes, 24.0)["moving"]


def test_vehicle_track_split_where_the_mask_jumps():
    frames = list(range(10))
    cent = [(0.2, 0.5)] * 5 + [(0.7, 0.5)] * 5
    assert vehicles.split(frames, cent, [1000] * 10) == [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]]
    assert vehicles.split(frames, [(0.2, 0.5)] * 10, [1000] * 5 + [100] * 5) == [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]]


def test_gravity_robust_to_a_wrong_ground_and_uses_walls():
    from vrecon.analysis import gravity
    true = gravity._unit([0.05, 0.02, 1])
    tilt = gravity._unit(np.cross([1.0, 0, 0], true))
    wrong = gravity._unit(true * np.cos(np.radians(20)) + tilt * np.sin(np.radians(20)))
    walls_ = [gravity._unit(np.cross(true, [1, 0, 0])), gravity._unit(np.cross(true, [0, 1, 0]))]
    up, rep = gravity.solve([0, 0, 1], true, (wrong, 5.0), (None, 0.0), walls_)
    assert gravity._angle(up, true) < 1.5  # the ramp taken for ground barely pulls (Cauchy: 20 deg off moves it ~1 deg)
    rng = np.random.default_rng(0)
    floor = np.c_[rng.uniform(0, 6, 6000), rng.uniform(0, 6, 6000), np.zeros(6000)] @ np.eye(3)
    n, sigma = gravity.level_up(floor, [0.1, 0, 1])
    assert gravity._angle(n, [0, 0, 1]) < 0.5 and sigma == 5.0


def test_gravity_bodies_up_needs_six_and_drops_roll():
    from vrecon.analysis import gravity
    lean = gravity._unit([0.1, 0, 1])  # all lean sideways: roll, taken out
    assert gravity.bodies_up([lean] * 5, [0, 0, 1], [1, 0, 0]) is None
    assert gravity._angle(gravity.bodies_up([lean] * 6, [0, 0, 1], [1, 0, 0]), [0, 0, 1]) < 0.01


def test_gravity_standing_and_upright_planes():
    from vrecon.analysis import gravity
    K = np.zeros((70, 3))
    K[[5, 6]] = [[-0.2, 0, 1.45], [0.2, 0, 1.45]]
    K[[9, 10]] = [[-0.1, 0, 0.95], [0.1, 0, 0.95]]
    K[[11, 12]] = [[-0.1, 0, 0.5], [0.1, 0, 0.5]]
    K[[13, 14]] = [[-0.1, 0, 0.08], [0.1, 0, 0.08]]
    assert gravity.standing(K)
    K[[11, 12], 1] = 0.35  # knees bent
    assert not gravity.standing(K)
    rng = np.random.default_rng(0)
    P = np.r_[np.c_[rng.uniform(0, 5, 4000), np.full(4000, 3.0), rng.uniform(0, 2.5, 4000)],
              np.c_[np.full(4000, 0.0), rng.uniform(0, 3, 4000), rng.uniform(0, 2.5, 4000)]]
    ns = gravity.walls(P, [0, 0, 1])
    assert len(ns) == 2 and all(abs(n[2]) < 0.02 for n in ns)


def test_body_jump_is_wrong():
    ts = list(range(0, 40, 2))
    necks = np.array([[0.0, 4.0, 1.5]] * len(ts)) + np.random.default_rng(1).normal(0, 0.01, (len(ts), 3))
    necks[7] += [1.2, 0, 0]  # the body model put this sample on someone else
    eyes = np.zeros((len(ts), 3))
    box = {t: np.array([0.0, 0, 1000, 1000]) for t in ts}
    bad, rep = body_check.wrong_bodies(ts, np.full((len(ts), 2), 500.0), "a", {"a": box}, necks, eyes)
    assert rep["jump"] == [ts[7]] and bad.sum() == 1


def _views_room(door=True):
    """A camera at y = 0 looking at a measured wall along x at y = 4 (x 0..6), with a doorway x 2..3 (z 0..2.1):
    through it the film sees a far wall at y = 8."""
    rng = np.random.default_rng(7)
    views = []
    for ex in np.linspace(1, 5, 6):
        eye = np.array([ex, 0.0, 1.6])
        wall = np.c_[rng.uniform(0, 6, 4000), np.full(4000, 4.0), rng.uniform(0, 2.6, 4000)]
        if door:
            wall = wall[~((wall[:, 0] > 2) & (wall[:, 0] < 3) & (wall[:, 2] < 2.1))]
            far = np.c_[rng.uniform(-2, 8, 8000), np.full(8000, 8.0), rng.uniform(0, 2.6, 8000)]
            s = (4 - eye[1]) / (far[:, 1] - eye[1])
            X = eye + s[:, None] * (far - eye)
            far = far[(X[:, 0] > 2) & (X[:, 0] < 3) & (X[:, 2] < 2.1)]
            wall = np.r_[wall, far]
        views.append((eye, wall))
    return views


def test_completion_adds_a_missing_wall_and_keeps_the_doorway_open():
    from vrecon.analysis import complete
    w = {"axis": "x", "at": 4.0, "from": 0.0, "to": 6.0, "top": 2.6, "points": 9000}
    eyes = np.array([v[0] for v in _views_room()])
    props = complete.proposals([w], [], [], eyes)
    assert len(props) == 1
    kept, dropped = complete.checked(props, _views_room(door=True))
    spans = sorted((k["min"][0], k["max"][0]) for k in kept)
    assert len(spans) == 2 and spans[0][1] <= 2.05 and spans[1][0] >= 2.95  # the doorway stays open
    kept, _ = complete.checked(props, _views_room(door=False))
    assert len(kept) == 1 and kept[0]["max"][0] - kept[0]["min"][0] == 6.0


def test_completion_leaves_built_and_backed_walls():
    from vrecon.analysis import complete
    w = {"axis": "x", "at": 4.0, "from": 0.0, "to": 6.0, "top": 2.6, "points": 9000}
    eyes = np.array([[3.0, 0.0, 1.6]])
    built = [{"min": [0.0, 3.95, 0.0], "max": [6.0, 4.1, 2.6]}]
    assert complete.proposals([w], [], built, eyes) == []
    behind = [{"min": [0.0, 4.6, 0.0], "max": [6.0, 4.75, 2.8]}]  # the set's wall 0.6 m behind: curtains in front
    assert complete.proposals([w], [], behind, eyes) == []
    assert complete.uncovered([w], [], [], built) == [] and len(complete.uncovered([w], [], [], [])) == 1


def test_levels_and_ceilings_mave_style():
    rng = np.random.default_rng(5)
    floor = np.c_[rng.uniform(0, 6, 20000), rng.uniform(0, 6, 20000), rng.normal(0.0, 0.01, 20000)]
    stage = np.c_[rng.uniform(1, 3, 4000), rng.uniform(4, 6, 4000), rng.normal(0.6, 0.01, 4000)]
    P = np.r_[floor[~((floor[:, 0] > 1) & (floor[:, 0] < 3) & (floor[:, 1] > 4))], stage]
    lv = walls.levels(P, np.array(["floor"] * len(P), object))
    assert [round(x["z"], 1) for x in lv] == [0.0, 0.6]
    ceil = np.c_[rng.uniform(0, 6, 5000), rng.uniform(0, 6, 5000), rng.normal(3.0, 0.01, 5000)]
    assert [round(c["z"], 1) for c in walls.ceilings(ceil)] == [3.0]


def test_unexplained_clusters():
    from vrecon.analysis import complete
    rng = np.random.default_rng(3)
    sofa = np.c_[rng.uniform(0, 2, 2000), rng.uniform(0, 1, 2000), rng.uniform(0.2, 0.9, 2000)]
    lamp = np.c_[rng.uniform(4, 4.4, 600), rng.uniform(3, 3.4, 600), rng.uniform(0.2, 1.6, 600)]
    wall = np.c_[rng.uniform(0, 6, 3000), np.full(3000, 5.0), rng.uniform(0, 2.6, 3000)]
    P = np.r_[sofa, lamp, wall]
    N = np.array(["sofa"] * 2000 + ["lamp"] * 600 + ["wall"] * 3000)
    built = [{"min": [0, 0, 0], "max": [2, 1, 0.9]}]
    c = complete.clusters(P, N, built)
    assert len(c) == 1 and c[0]["label"] == "lamp" and 3.9 < c[0]["min"][0] < 4.1
    assert complete.clusters(P, N, built + [{"min": [4, 3, 0], "max": [4.4, 3.4, 1.6]}]) == []
