"""kq.py search "words" [--lighting-setup=studio_key_fill] | get ID [ID ID] | evidence REF.
GPT's corpus through vrecon.knowledge_mcp.Knowledge (scope fixed to Blender 5.2.0, CYCLES), plus the Claude-made
cards from good sample scenes in scripts/knowledge/sample_cards/ (IDs "sample:NAME"; each rendered and looked at)."""
import json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / "src"))
import os
import vrecon.knowledge_mcp as KM
if os.environ.get("VRECON_KNOWLEDGE_SNAPSHOT"):  # a frozen copy of GPT's corpus, so a test is not changed mid-run
    KM.RESEARCH = Path(os.environ["VRECON_KNOWLEDGE_SNAPSHOT"]) / "research"
from vrecon.knowledge_mcp import Knowledge
SC = {"sample:" + p.stem: p.read_text("utf-8") for p in sorted((R / "scripts/knowledge/sample_cards").glob("*.md"))}
k = Knowledge(); S = {"blender_version": "5.2.0", "engine": "CYCLES"}
c, a = sys.argv[1], sys.argv[2:]
F = {f for f in a if f.startswith("--")}; a = [w for w in a if not w.startswith("--")]
lighting = [flag.split('=', 1)[1] for flag in F if flag.startswith('--lighting-setup=')]
if len(lighting) > 1:
    sys.exit('Supply at most one --lighting-setup value.')
if lighting:
    S['lighting_setup'] = lighting[0]
if c == "search":  # --recipe: full card of the top hit; --workflow: the ordered related cards when the hit is in one
    r = k.call("blender_knowledge_search", {"query": " ".join(a), "scope": S, "limit": 4,
                                            "include_recipe": "--recipe" in F, "include_workflow": "--workflow" in F})
    W = [w for w in re.findall(r"[a-z]+", " ".join(a).lower()) if len(w) > 2]
    hits = sorted(((sum(t.lower().count(w) for w in W), i) for i, t in SC.items()), reverse=True)
    r["sample_cards"] = [{"id": i, "title": SC[i].splitlines()[0].lstrip("# "), "kind": "sample_card (rendered, look-checked)"} for n, i in hits if n][:3]
elif c == "get":
    mine = [i for i in a if i in SC]
    r = k.call("blender_knowledge_get", {"ids": [i for i in a if i not in SC], "scope": S}) if len(mine) < len(a) else {"units": []}
    r["sample_cards"] = [{"id": i, "text": SC[i]} for i in mine]
else:
    r = k.call("blender_knowledge_evidence", {"reference": a[0]})
print(json.dumps(r, ensure_ascii=False, indent=1))
