"""kuse: how a builder USES a knowledge card (Claude side; GPT's corpus is read, never changed).

The F50/F62 retests found that cards were found but not used: required steps were skipped, a linked
check could not be opened, fixture values were copied as is, and nothing verified the result. kuse turns a
card into an application plan that the builder must close before its final frame.

  kuse.py search "symptom words"            search (recipe of top hit), sample: entries removed
  kuse.py brief CARD --out OUT              card + required steps + linked docs + runnable checks + plan
  kuse.py mark OUT CARD STEP done|replaced|na "how / why" [--value-from-card | --value-own]
  kuse.py check OUT CARD [-- checker args]  run the card's checker on OUT/scene.blend, keep the JSON
  kuse.py gate OUT                          exit 1 with reasons unless every plan is closed

Rules the gate enforces, for any card:
  * every step marked required must be done, or replaced with a reason AND a passing check after it;
  * a card that names a runnable checker must have a passing check on the current scene. Review exits with code 2.
  * every numeric value taken from a card must be marked as card-value or own-value; card values need a
    calibration note (the card's numbers come from its own fixture).
Corpus snapshot: set VRECON_KNOWLEDGE_SNAPSHOT=<dir containing research/> to freeze the corpus.
"""
import hashlib, json, os, re, subprocess, sys, time
from pathlib import Path

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / "src"))
import vrecon.knowledge_mcp as KM  # noqa: E402  (read-only use of GPT's server code)
if os.environ.get("VRECON_KNOWLEDGE_SNAPSHOT"):
    KM.RESEARCH = Path(os.environ["VRECON_KNOWLEDGE_SNAPSHOT"]) / "research"
BLENDER = os.environ.get("VRECON_BLENDER", "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
SCOPE = {"blender_version": "5.2.0", "engine": "CYCLES"}
REQ = re.compile(r"\*\*required[^*]*\*\*|\brequired\b|\bmust\b|\bnever\b|\balways\b", re.I)
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
NUM = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?:\s?(?:mm|cm|m|°|deg|%|fps))?")
MAX_DOC = 12000


def K():
    return KM.Knowledge()


def card_file(cid):
    for p in (KM.RESEARCH / "cards").glob("*.md"):
        if p.stem == cid:
            return p
    return None


def resolve(link, base):
    """A repo-internal link target as a file, or None (web links and anything outside the repo)."""
    if re.match(r"^[a-z]+://", link):
        return None
    rel = link.split("#")[0]
    # a frozen snapshot keeps research/ only, so links that leave research/ are tried from the live tree too
    for start in (base.parent, R / "scripts/knowledge/research" / base.parent.name):
        t = (start / rel).resolve()
        try:
            t.relative_to(R)
        except ValueError:
            continue
        if t.is_file():
            return t
    return None


def checkers_in(text, base):
    """Runnable checkers: linked or quoted src/vrecon/scene/check_*.py files, with example command lines."""
    found = {}
    for _, link in LINK.findall(text):
        f = resolve(link, base)
        if f and f.suffix == ".py" and f.name.startswith("check_"):
            found[f.name] = f
    for m in re.findall(r"src/vrecon/scene/check_\w+\.py", text):
        f = R / m
        if f.is_file():
            found[f.name] = f
    examples = [b.strip() for b in re.findall(r"```[a-z]*\n(.*?)```", text, re.S) if "check_" in b]
    return found, examples


def steps_of(text, conditions):
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("- "):
            continue
        s = s[2:]
        if s.lower().startswith(("use when", "scope", "see ", "example fixture")):
            continue
        out.append({"text": s, "required": bool(REQ.search(s)), "numbers": sorted(set(NUM.findall(s)))})
    for c in conditions or []:
        out.append({"text": c, "required": True, "numbers": sorted(set(NUM.findall(c))), "from": "mandatory_conditions"})
    for i, s in enumerate(out):
        s.update(id=f"S{i + 1}", status="todo", how="", value_source=None)
    return out


def cmd_search(words):
    r = K().call("blender_knowledge_search", {"query": " ".join(words), "scope": SCOPE, "limit": 5, "include_recipe": True})
    print(json.dumps(r, ensure_ascii=False, indent=1))


def cmd_brief(cid, out):
    kd = Path(out) / "kuse"; kd.mkdir(parents=True, exist_ok=True)
    g = K().call("blender_knowledge_get", {"ids": [cid], "scope": SCOPE})
    u = (g.get("units") or [None])[0]
    if not u:
        sys.exit(f"no unit {cid}: {json.dumps(g)[:300]}")
    text = u.get("text", "")
    base = card_file(cid) or (KM.RESEARCH / "cards" / f"{cid}.md")
    docs, all_text = [], text
    for label, link in LINK.findall(text):
        f = resolve(link, base)
        if f and f.suffix == ".md" and f.stat().st_size < 200_000:
            body = f.read_text("utf-8")
            docs.append({"label": label, "path": f.relative_to(R).as_posix(), "text": body[:MAX_DOC]})
            all_text += "\n" + body
    chk, examples = checkers_in(all_text, base)
    for d in docs:
        c2, e2 = checkers_in(d["text"], R / d["path"])
        chk.update(c2); examples += e2
    steps = steps_of(text, u.get("mandatory_conditions"))
    plan = {"card": cid, "revision": g.get("corpus_revision"), "unit_revision": u.get("revision_sha256"),
            "metadata_status": u.get("metadata_status"), "scope": u.get("scope_assessment"),
            "checkers": {k: v.relative_to(R).as_posix() for k, v in chk.items()}, "steps": steps, "checks": []}
    pf = kd / f"plan_{cid}.json"
    if pf.exists():  # keep marks already made
        old = json.loads(pf.read_text("utf-8"))
        marks = {s["text"]: s for s in old.get("steps", [])}
        for s in steps:
            o = marks.get(s["text"])
            if o:
                s.update(status=o["status"], how=o["how"], value_source=o.get("value_source"))
        if old.get("unit_revision") == plan["unit_revision"]:
            plan["checks"] = old.get("checks", [])
    pf.write_text(json.dumps(plan, ensure_ascii=False, indent=1), "utf-8")
    md = [f"# Application brief: {cid}", f"corpus {g.get('corpus_revision')} · status {u.get('metadata_status')}", "",
          "## Card", text, "", "## Steps to close (kuse.py mark OUT CARD Sn done|replaced|na \"how\")"]
    for s in steps:
        md.append(f"- {s['id']} {'**REQUIRED** ' if s['required'] else ''}{s['text']}"
                  + (f"  · numbers from the card's fixture: {', '.join(s['numbers'])}; calibrate to your scene" if s["numbers"] else ""))
    md += ["", "A required step may be replaced only with a reason AND a passing check run after the change.",
           "Card numbers come from the card's own test fixture (its size, mesh density and lights). Scale them to your object,",
           "try them on a low-resolution probe render first, and mark each one --value-from-card or --value-own."]
    if chk:
        md += ["", "## Runnable checks (run with kuse.py check OUT " + cid + " -- ARGS)"]
        md += [f"- {k}: {v.relative_to(R).as_posix()}" for k, v in chk.items()]
        md += ["", "Examples from the card's documents:"] + [f"```\n{e}\n```" for e in examples[:3]]
    for d in docs:
        md += ["", f"## Linked document: {d['label']} ({d['path']})", d["text"]]
    (kd / f"brief_{cid}.md").write_text("\n".join(md), "utf-8")
    print("\n".join(md))


def load(out, cid):
    pf = Path(out) / "kuse" / f"plan_{cid}.json"
    if not pf.exists():
        sys.exit(f"run: kuse.py brief {cid} --out {out}")
    return pf, json.loads(pf.read_text("utf-8"))


def cmd_mark(out, cid, sid, status, how, vs):
    if status not in ("done", "replaced", "na"):
        sys.exit("status: done | replaced | na")
    pf, p = load(out, cid)
    s = next((s for s in p["steps"] if s["id"] == sid), None)
    if not s:
        sys.exit(f"no step {sid}")
    if status == "na" and s["required"]:
        sys.exit(f"{sid} is required: mark it done, or replaced with the alternative you used (a passing check must follow)")
    if not how.strip():
        sys.exit("say how (done) or what replaced it and why (replaced)")
    s.update(status=status, how=how, value_source=vs, t=time.time())
    pf.write_text(json.dumps(p, ensure_ascii=False, indent=1), "utf-8"); print(f"{cid} {sid} -> {status}")


def scene_hash(out):
    b = Path(out) / "scene.blend"
    return hashlib.sha256(b.read_bytes()).hexdigest()[:16] if b.exists() else None


def cmd_check(out, cid, args):
    pf, p = load(out, cid)
    if not p["checkers"]:
        sys.exit(f"{cid} names no runnable checker; verify with your own query and an alternate view, then note it with mark")
    name, rel = next(iter(p["checkers"].items()))
    before = scene_hash(out)
    if not before:
        sys.exit("Save OUT/scene.blend before running a checker.")
    if "--output" in args or any(arg.startswith("--output=") for arg in args):
        sys.exit("The checker output path is managed by kuse.")
    image = None
    if name == "check_woven_contrast.py":
        if "--image" not in args or args.index("--image") + 1 >= len(args):
            sys.exit("Supply --image followed by the final PNG path.")
        image = Path(args[args.index("--image") + 1]).resolve()
    image_hash = hashlib.sha256(image.read_bytes()).hexdigest() if image and image.is_file() else None
    n = len(p["checks"]) + 1
    res = Path(out).resolve() / "kuse" / f"check_{cid}_{n}.json"
    cmd = [BLENDER, "-b", "--factory-startup", str((Path(out) / "scene.blend").resolve()), "--python-exit-code", "1",
           "--python", str(R / rel), "--", *args, "--output", str(res)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        d = json.loads(res.read_text("utf-8"))
        status = d.get("status", "unknown") if r.returncode == 0 else "error"
    except Exception:
        d, status = {"stderr": r.stderr[-1500:], "stdout": r.stdout[-1500:]}, "error"
    p["checks"].append({"n": n, "checker": name, "args": args, "status": status, "scene": before,
                        "image": str(image) if image else None, "image_sha256": image_hash,
                        "t": time.time(), "file": res.name})
    pf.write_text(json.dumps(p, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({"status": status, "result": d}, ensure_ascii=False, indent=1)[:6000])


def cmd_gate(out):
    plans = sorted((Path(out) / "kuse").glob("plan_*.json"))
    bad, now = [], scene_hash(out)
    reviews = []
    for pf in plans:
        p = json.loads(pf.read_text("utf-8")); c = p["card"]
        last = p["checks"][-1] if p["checks"] else None
        current = bool(last and now and last["scene"] == now and last["checker"] in p["checkers"])
        if current and last.get("image"):
            image = Path(last["image"])
            if not image.is_file() or hashlib.sha256(image.read_bytes()).hexdigest() != last["image_sha256"]:
                bad.append(f"{c} image changed since the last check")
        ok_check = current and last["status"] == "pass"
        needs_review = current and last["status"] == "review"
        for s in p["steps"]:
            if s["required"] and s["status"] == "todo":
                bad.append(f"{c} {s['id']} REQUIRED step not closed: {s['text'][:110]}")
            if s["required"] and s["status"] == "replaced" and p["checkers"] and not ok_check:
                bad.append(f"{c} {s['id']} replaced, but no passing check on the current scene after it")
            if s["status"] != "todo" and s["numbers"] and not s.get("value_source"):
                bad.append(f"{c} {s['id']} uses card numbers {s['numbers']}: mark --value-from-card or --value-own")
        if p["checkers"] and not ok_check and not needs_review:
            why = "never run" if not last else (f"last status {last['status']}" if last["scene"] == now else "scene changed since the last check")
            bad.append(f"{c} checker {list(p['checkers'])[0]}: {why}")
        if needs_review:
            reviews.append(f"{c} unresolved check. Inspect inputs and rerun after resolving the uncertainty.")
    if not plans:
        print("no card plans: gate passes (no card was applied)")
    state = "fail" if bad else "review" if reviews else "pass"
    print(json.dumps({"gate": state, "reasons": bad + reviews}, ensure_ascii=False, indent=1))
    sys.exit({"pass": 0, "fail": 1, "review": 2}[state])


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    c = a[0]
    if c == "search":
        cmd_search(a[1:])
    elif c == "brief":
        cmd_brief(a[1], a[a.index("--out") + 1])
    elif c == "mark":
        vs = "card" if "--value-from-card" in a else ("own" if "--value-own" in a else None)
        rest = [x for x in a[1:] if not x.startswith("--value")]
        cmd_mark(rest[0], rest[1], rest[2], rest[3], " ".join(rest[4:]), vs)
    elif c == "check":
        extra = a[a.index("--") + 1:] if "--" in a else []
        cmd_check(a[1], a[2], extra)
    elif c == "gate":
        cmd_gate(a[1])
    else:
        sys.exit(__doc__)
