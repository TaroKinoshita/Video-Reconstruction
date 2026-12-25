"""kuse: steps are parsed with REQUIRED flags, and the gate refuses unclosed required steps and missing checks."""
import importlib.util, json
from pathlib import Path

import pytest

R = Path(__file__).resolve().parents[1]


def kuse():
    spec = importlib.util.spec_from_file_location("kuse", R / "scripts/kuse/kuse.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


CARD = """# Card
- Use when x.
- **Required for this setup.** Pin the inboard edge at weight 1.
- Add Collision after the bevel.
- Noise Scale 15 and threshold 0.54 produced chips.
- Scope. Blender 5.2.0.
"""


def test_steps_flag_required_and_numbers():
    k = kuse()
    s = k.steps_of(CARD, ["Keep a weighted pinned edge."])
    # bullets are required only when they say so; the card's mandatory_conditions are always required
    assert [x["required"] for x in s] == [True, False, False, True] and s[-1]["from"] == "mandatory_conditions"
    assert "15" in s[2]["numbers"] and "0.54" in s[2]["numbers"]


def plan(tmp, steps, checkers=None, checks=None):
    kd = tmp / "kuse"; kd.mkdir(parents=True, exist_ok=True)
    (tmp / "scene.blend").write_bytes(b"scene-1")
    p = {"card": "c", "checkers": checkers or {}, "steps": steps, "checks": checks or []}
    (kd / "plan_c.json").write_text(json.dumps(p), "utf-8")


def gate(k, tmp, capsys):
    with pytest.raises(SystemExit) as e:
        k.cmd_gate(str(tmp))
    return e.value.code, json.loads(capsys.readouterr().out.split("\n", 1)[-1] if capsys else "{}")


def step(req, status="todo", numbers=(), vs=None):
    return {"id": "S1", "text": "t", "required": req, "status": status, "how": "h", "numbers": list(numbers), "value_source": vs}


def test_gate_refuses_open_required(tmp_path, capsys):
    k = kuse(); plan(tmp_path, [step(True)])
    with pytest.raises(SystemExit) as e:
        k.cmd_gate(str(tmp_path))
    assert e.value.code == 1 and "REQUIRED step not closed" in capsys.readouterr().out


def test_gate_needs_value_source_and_current_check(tmp_path, capsys):
    k = kuse()
    plan(tmp_path, [step(True, "done", ["15"], None)], {"check_x.py": "src/x.py"})
    with pytest.raises(SystemExit) as e:
        k.cmd_gate(str(tmp_path))
    out = capsys.readouterr().out
    assert e.value.code == 1 and "value-from-card" in out and "never run" in out
    h = k.scene_hash(str(tmp_path))
    plan(tmp_path, [step(True, "done", ["15"], "own")], {"check_x.py": "src/x.py"},
         [{"n": 1, "checker": "check_x.py", "status": "pass", "scene": h}])
    with pytest.raises(SystemExit) as e:
        k.cmd_gate(str(tmp_path))
    assert e.value.code == 0
    (tmp_path / "scene.blend").write_bytes(b"scene-2")  # edited after the check
    with pytest.raises(SystemExit) as e:
        k.cmd_gate(str(tmp_path))
    assert e.value.code == 1 and "scene changed" in capsys.readouterr().out


def test_mark_refuses_na_on_required(tmp_path):
    k = kuse(); plan(tmp_path, [step(True)])
    with pytest.raises(SystemExit) as e:
        k.cmd_mark(str(tmp_path), "c", "S1", "na", "brief says rests freely", None)
    assert "required" in str(e.value.code)


def test_review_and_changed_render_are_not_passes(tmp_path, capsys):
    k = kuse()
    checker = {"check_x.py": "src/x.py"}
    plan(tmp_path, [], checker)
    record = dict(checker="check_x.py", status="review", scene=k.scene_hash(str(tmp_path)))
    plan(tmp_path, [], checker, [record])
    with pytest.raises(SystemExit) as result:
        k.cmd_gate(str(tmp_path))
    assert result.value.code == 2
    assert json.loads(capsys.readouterr().out)["gate"] == "review"
    image = tmp_path / "final.png"
    image.write_bytes(b"new")
    record.update(status="pass", image=str(image), image_sha256="old")
    plan(tmp_path, [], checker, [record])
    with pytest.raises(SystemExit) as result:
        k.cmd_gate(str(tmp_path))
    assert result.value.code == 1
    assert "image changed" in capsys.readouterr().out
