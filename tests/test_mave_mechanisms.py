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


def test_vehicle_driving_and_parked():
    t = np.arange(0, 30)
    drive = np.c_[np.linspace(0, 12, 30), np.zeros(30), np.full(30, 0.8)] + np.random.default_rng(3).normal(0, 0.03, (30, 3))
    go, why = vehicles.moving(t, drive, 24.0)
    assert go, why
    p = vehicles.path(t, drive, 24.0)
    assert abs(np.median([q[4] for q in p])) < 0.2  # heading along +x
    parked = np.c_[np.full(30, 5.0), np.zeros(30), np.full(30, 0.8)] + np.random.default_rng(4).normal(0, 0.05, (30, 3))
    assert not vehicles.moving(t, parked, 24.0)[0]
    jumpy = parked.copy()
    jumpy[15:, 0] += 4  # one slip of the depth, not driving
    assert not vehicles.moving(t, jumpy, 24.0)[0]


def test_gravity_drops_a_wrong_floor_and_uses_walls():
    from vrecon.analysis import gravity
    true = gravity._unit([0.05, 0.02, 1])
    tilt = np.cross([1.0, 0, 0], true)
    wrong_floor = gravity._unit(true * np.cos(np.radians(20)) + gravity._unit(tilt) * np.sin(np.radians(20)))
    walls_ = [gravity._unit(np.cross(true, [1, 0, 0])), gravity._unit(np.cross(true, [0, 1, 0]))]
    up, rep = gravity.fuse([0, 0, 1], wrong_floor, False, walls_, [true] * 5)
    assert gravity._angle(up, true) < 1.0 and not rep["clues"]["floor"]["used"]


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


def test_raised_level_and_ceiling():
    rng = np.random.default_rng(5)
    floor = np.c_[rng.uniform(0, 6, 20000), rng.uniform(0, 6, 20000), rng.normal(0.03, 0.01, 20000)]
    stage = np.c_[rng.uniform(1, 3, 3000), rng.uniform(4, 6, 3000), rng.normal(0.6, 0.01, 3000)]
    beam = np.c_[rng.uniform(2, 2.2, 800), rng.uniform(0, 0.2, 800), rng.normal(2.4, 0.01, 800)]
    ceil = np.c_[rng.uniform(0, 6, 5000), rng.uniform(0, 6, 5000), rng.normal(3.0, 0.01, 5000)]
    got = walls.levels(np.r_[floor, stage], np.r_[ceil, beam])
    assert [round(x["z"], 1) for x in got["levels"]] == [0.6] and [round(x["z"], 1) for x in got["ceilings"]] == [3.0]
