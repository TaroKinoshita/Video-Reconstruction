import numpy as np

from vrecon.analysis.set_fit import carry, move, solve


def test_a_shifted_wall_is_put_back_and_bad_matches_are_ignored():
    rng = np.random.default_rng(0)
    n, f = 400, 900.0
    wall = np.c_[rng.uniform(-4, 4, n), np.full(n, 10.0), rng.uniform(0, 4, n)]
    house = np.c_[rng.uniform(-15, 15, n), np.full(n, 40.0), rng.uniform(0, 15, n)]
    true = np.r_[wall, house]
    drawn = np.r_[wall + [0.25, 0, -0.1], house]
    R = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # looks along +y
    cam = np.tile(np.eye(4), (2 * n, 1, 1))
    cam[:, :3, :3] = R
    cam[:, :3, 3] = np.c_[rng.choice([-1, 0, 1], 2 * n), np.zeros(2 * n), np.full(2 * n, 1.6)]
    p = np.einsum("nj,njk->nk", true - cam[:, :3, 3], cam[:, :3, :3])
    q = np.c_[-p[:, 0] / p[:, 2] * f + 640, p[:, 1] / p[:, 2] * f + 360]
    q[::10] += rng.uniform(-80, 80, (len(q[::10]), 2))
    field, cuts, before, after = solve(drawn, cam, np.full(2 * n, f), (1280, 720), q, np.zeros(2 * n), np.ones(2 * n))
    assert np.median(before[:n]) > 15 and np.median(after) < 2.5 and not cuts
    wall_drawn = drawn[:n]
    sign = wall_drawn - [0, 0.01, 0]  # hangs 1 cm in front of the wall and must stay there
    back = move(wall_drawn, field)
    assert np.median(np.abs(back - wall)[:, [0, 2]]) < 0.06
    assert (move(sign, field)[:, 1] < back[:, 1] - 0.005).all()


def test_a_cut_that_drifts_is_carried_back():
    rng = np.random.default_rng(1)
    n, f = 900, 900.0
    X = np.c_[rng.uniform(-5, 5, n), rng.uniform(6, 25, n), rng.uniform(0, 5, n)]
    t = rng.integers(0, 100, n)
    cam = np.tile(np.eye(4), (n, 1, 1))
    cam[:, :3, :3] = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
    cam[:, 2, 3] = 1.6
    where = cam.copy()
    where[:, 0, 3] += 0.1 + 0.002 * t  # where the film's camera really was
    p = np.einsum("nj,njk->nk", X - where[:, :3, 3], where[:, :3, :3])
    q = np.c_[-p[:, 0] / p[:, 2] * f + 640, p[:, 1] / p[:, 2] * f + 360]
    _, cuts, before, after = solve(X, cam, np.full(n, f), (1280, 720), q, np.zeros(n), np.ones(n), 0.3, t)
    assert np.median(before) > 8 and np.median(after) < 1
    E = carry(np.array([0, 99]), cuts[0])
    assert (E @ cam[0])[1, 0, 3] - (E @ cam[0])[0, 0, 3] > 0.08
