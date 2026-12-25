"""Information fidelity checks for the manual ingestion boundary."""
import importlib.util
import json
from pathlib import Path

import pytest


spec = importlib.util.spec_from_file_location("manual_extract", Path(__file__).parents[1] / "scripts/knowledge/manual_extract.py")
manual = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manual)


def test_body_boundary_and_nested_warnings_tables_figures_code():
    raw = '''<html><nav>Wrong navigation</nav><article role="main">
    <h1>Bevel <em>Modifier</em><a class="headerlink" href="#b">¶</a></h1>
    <div class="admonition warning"><p>Warning</p><p>Keep <strong>scale</strong> uniform.</p></div>
    <dl><dt>Width</dt><dd>In meters.<dl><dt>Offset</dt><dd>Not percent.</dd></dl></dd></dl>
    <table><tr><th>Mode</th><th>Result</th></tr><tr><td>A</td><td><figure id="f">
    <img src="../_images/a.png" alt="Rounded edge"><figcaption>Edge example</figcaption></figure></td></tr></table>
    <pre>if a &lt; b:\n    width = 0.002\n</pre><p><a href="other.html#tip">Read tip</a></p>
    </article><footer>Wrong footer</footer></html>'''
    record, text = manual.extract(raw, "modeling/bevel.html")
    assert "Wrong navigation" not in text and "Wrong footer" not in text and "¶" not in text
    assert record["title"] == "Bevel Modifier"
    assert record["text_audit"]["all_text_characters_retained"]
    assert record["admonitions"][0]["text"] == "Warning Keep scale uniform."
    assert record["tables"] == 1 and record["figures"] == 1 and record["definition_lists"] == 2
    assert record["images"][0]["src"] == "../_images/a.png"
    assert record["code_blocks"] == ["if a < b:\n    width = 0.002\n"]
    assert "    width = 0.002" in text
    assert record["links"][0]["href"] == "other.html#tip"
    assert not record["parser_warnings"]
    assert record["article"]["tag"] == "article"


def test_no_fallback_to_navigation():
    with pytest.raises(ValueError, match="found 0"):
        manual.extract('<nav>Some searchable text</nav>', "search.html")


def test_inline_word_boundaries_do_not_trigger_false_text_loss():
    record, text = manual.extract('<article role="main"><h1>Test</h1><p><em>value</em><sup>2</sup> and <b>L</b>_<i>calf</i></p></article>', 'test.html')
    assert record['text_audit']['all_text_characters_retained']
    assert '<sup>2</sup>' in text


def test_inventory_includes_failed_and_root_pages_and_never_marks_read(tmp_path):
    root, out = tmp_path / "manual", tmp_path / "out"
    root.mkdir()
    (root / "index.html").write_text('<article role="main"><h1>Index</h1><img src="missing.png"></article>', encoding="utf-8")
    (root / "search.html").write_text('<nav>Search</nav>', encoding="utf-8")
    report = manual.make(root, out)
    inventory = [json.loads(line) for line in (out / "inventory.jsonl").read_text(encoding="utf-8").splitlines()]
    assert report["html_pages"] == 2 and report["counts"] == {"extracted": 1, "failed": 1}
    assert all(not i["close_read"] and not i["api_checked"] and not i["visually_checked"] for i in inventory)
    assert inventory[0]["missing_local_references"] == ["missing.png"]
    assert "index" in json.loads((out / "all.json").read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="outside"):
        manual.make(root, root / "generated")
