import importlib.util
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location("v11_parts", Path(__file__).resolve().parents[1] / "scripts" / "v11_parts.py")
v11 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v11)


def test_pieces_from_two_prompts_get_separate_ids():
    g = np.zeros((20, 40), np.int32)
    table = np.zeros_like(g, bool)
    table[2:6, 2:8] = True
    bench = np.zeros_like(g, bool)
    bench[10:14, 25:35] = True
    v11.add_pieces(g, table)
    v11.add_pieces(g, bench)
    assert len(set(np.unique(g[table]))) == 1
    assert len(set(np.unique(g[bench]))) == 1
    assert g[table][0] != g[bench][0]


def test_two_chairs_in_one_mask_are_two_pieces_and_nothing_is_overwritten():
    g = np.zeros((20, 40), np.int32)
    g[0:2, 0:2] = 7  # already labelled by an earlier prompt
    chairs = np.zeros_like(g, bool)
    chairs[0:4, 0:4] = True
    chairs[0:4, 20:24] = True
    v11.add_pieces(g, chairs)
    assert (g[0:2, 0:2] == 7).all()
    ids = set(np.unique(g[chairs])) - {7}
    assert len(ids) == 2
