import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("unseen_plan", Path(__file__).resolve().parents[1] / "scripts/unseen_plan.py")
up = importlib.util.module_from_spec(spec)
spec.loader.exec_module(up)


def test_biggest():
    assert up.biggest("sofa, 2.4 x 0.9 x 0.8 m, about 3 m") == 2.4
    assert up.biggest("floor lamp, 1.6 m tall, 3 m") == 1.6
    assert up.biggest("vase on the shelf") == 0.0


def test_sureness_sets_detail():
    g = {"sides": {
        "a": {"how_sure": "high", "likely": ["vase, 0.2 x 0.2 x 0.3", "sofa, 2.2 x 0.9 x 0.8"]},
        "b": {"how_sure": "medium", "likely": ["vase, 0.2 x 0.2 x 0.3", "sofa, 2.2 x 0.9 x 0.8"]},
        "c": {"how_sure": "low", "likely": ["sofa, 2.2 x 0.9 x 0.8", "table, 1.2 x 0.6 x 0.4", "shelf, 3 x 0.4 x 2", "cabinet, 2.5 x 0.6 x 2.3"]}},
        "layout": {"c": {"open_or_closed": "goes on into a living room", "how_sure": "low"}}}
    p = up.plan(g)["sides"]
    assert len(p["a"]["things"]) == 2 and p["a"]["lod"] == 1
    assert p["b"]["things"] == ["sofa, 2.2 x 0.9 x 0.8"]
    assert len(p["c"]["things"]) == 2 and p["c"]["lod"] == 3
    assert "no invented room" in p["c"]["shell"]
