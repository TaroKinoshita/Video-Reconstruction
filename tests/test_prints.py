import importlib.util
from pathlib import Path

import numpy as np

s = importlib.util.spec_from_file_location("prints", Path(__file__).parents[1] / "src/vrecon/scene/prints.py")
prints = importlib.util.module_from_spec(s)
s.loader.exec_module(prints)


def test_drawn_patterns_have_no_seam_and_show_the_cloth():
    for T in (prints.bouquets([(.6, .1, .1), (.6, .6, .5)], (.05, .2, .05), n=192), prints.sprigs((.3, .2, .1), n=192)):
        a = T[..., 3]
        assert .02 < a.mean() < .95 and T.min() >= 0 and T.max() <= 1
        for x in (a, a.T):  # across the border it changes no more than inside
            assert np.abs(x[0] - x[-1]).mean() <= np.abs(np.diff(x, axis=0)).mean(1).max()
