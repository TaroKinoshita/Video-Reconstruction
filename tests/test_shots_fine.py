"""Cuts in dark footage, where colour changes little from shot to shot."""
import numpy as np

from vrecon.video import detect_shots_fine


def _pattern(seed):
    rng = np.random.default_rng(seed)
    return np.kron(rng.integers(0, 2, (9, 16)), np.ones((20, 20)))[..., None] * [14, 18, 14] + 4


def test_dark_cut_is_found_and_panning_is_not():
    a, b = _pattern(0), _pattern(1)
    frames = [np.roll(a, 2 * i, 1) for i in range(12)] + [np.roll(b, 2 * i, 1) for i in range(12)]
    shots, _ = detect_shots_fine([f.astype(np.uint8) for f in frames])
    assert shots == [(0, 12), (12, 24)]


def test_exposure_change_is_not_a_cut():
    a = _pattern(0)
    frames = [(a * (1 if i < 8 else 3)).astype(np.uint8) for i in range(16)]
    assert len(detect_shots_fine(frames)[0]) == 1
