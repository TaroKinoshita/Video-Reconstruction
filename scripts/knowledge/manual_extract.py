"""Loss-aware offline manual extraction, using only the Python standard library.

Usage: python scripts/knowledge/manual_extract.py HTML_ROOT OUTPUT_ROOT
Original HTML remains authoritative. Extraction is NOT evidence of close reading.
"""
from __future__ import annotations

import collections
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


VOID = set("area base br col embed hr img input link meta param source track wbr".split())
OMIT = {"script", "style"}


class Element:
    def __init__(self, tag, attrs=()):
        self.tag = tag
        self.attrs = dict(attrs)
        self.children = []

    def walk(self):
        yield self
        for child in self.children:
            if isinstance(child, Element):
                yield from child.walk()

    def plain(self):
        if self.tag in OMIT or "headerlink" in self.attrs.get("class", "").split():
            return ""
        value = "".join(c.plain() if isinstance(c, Element) else c for c in self.children)
        if self.tag in {"p", "div", "section", "li", "dt", "dd", "tr", "td", "th", "figcaption", "pre", "br"} or re.fullmatch(r"h[1-6]", self.tag):
            return "\n" + value + "\n"
        return value

    def data(self):
        return {"tag": self.tag, "attrs": self.attrs,
                "children": [c.data() if isinstance(c, Element) else c for c in self.children]}


class Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Element("document")
        self.stack = [self.root]
        self.mismatches = []

    def handle_starttag(self, tag, attrs):
        node = Element(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                if i != len(self.stack) - 1:
                    self.mismatches.append({"closing": tag, "unclosed": [n.tag for n in self.stack[i + 1:]]})
                del self.stack[i:]
                return
        self.mismatches.append({"closing": tag, "unmatched": True})

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def compact(text):
    return re.sub(r"\s+", " ", text).strip()


def markdown(node):
    if isinstance(node, str):
        return re.sub(r"\s+", " ", node)
    tag, attrs = node.tag, node.attrs
    if tag in OMIT or "headerlink" in attrs.get("class", "").split():
        return ""
    if tag == "pre":
        return "\n\n```\n" + node.plain().strip("\n") + "\n```\n\n"
    if tag == "img":
        return f"![{attrs.get('alt', '')}]({attrs.get('src', '')})"
    if tag == "br":
        return "\n"
    body = "".join(markdown(c) for c in node.children)
    if tag in {"sup", "sub"}:
        return f"<{tag}>" + body.strip() + f"</{tag}>"
    if tag == "ol":
        start = int(attrs.get("start", "1"))
        items = [c for c in node.children if isinstance(c, Element) and c.tag == "li"]
        return "\n\n" + "\n".join(f"{start + i}. " + "".join(markdown(c) for c in item.children).strip().replace("\n", "\n   ")
                                  for i, item in enumerate(items)) + "\n\n"
    if tag == "a" and attrs.get("href"):
        return f"[{body.strip()}]({attrs['href']})"
    if re.fullmatch(r"h[1-6]", tag):
        return "\n\n" + "#" * int(tag[1]) + " " + body.strip() + "\n\n"
    if tag in {"strong", "b"}:
        return "**" + body.strip() + "**"
    if tag in {"em", "i"}:
        return "*" + body.strip() + "*"
    if tag == "code":
        return "`" + body.strip() + "`"
    if tag == "li":
        return "\n- " + body.strip().replace("\n", "\n  ") + "\n"
    if tag == "dt":
        return "\n\n**" + body.strip() + "**\n"
    if tag == "dd":
        return "\n" + body.strip() + "\n\n"
    if tag in {"td", "th"}:
        return "\n[CELL] " + body.strip() + "\n"
    if tag == "tr":
        return "\n[ROW]\n" + body.strip() + "\n[/ROW]\n"
    if tag == "table":
        # Delimit cells explicitly: Markdown tables would lose nested figures/lists.
        return "\n\n[TABLE]\n" + body.strip() + "\n[/TABLE]\n\n"
    if "admonition" in attrs.get("class", "").split():
        return "\n\n[ADMONITION " + attrs.get("class", "") + "]\n" + body.strip() + "\n[/ADMONITION]\n\n"
    if tag in {"p", "figure", "figcaption", "ul", "ol", "dl", "section", "blockquote", "div"}:
        return "\n\n" + body.strip() + "\n\n"
    return body


def priority(page):
    groups = [
        (1, ("modeling/meshes/", "modeling/modifiers/")),
        (2, ("render/shader_nodes/", "render/materials/")),
        (3, ("render/lights/", "render/color_management", "render/cameras", "render/cycles/")),
        (4, ("scene_layout/",)),
        (5, ("modeling/curves/", "modeling/geometry_nodes/")),
        (6, ("physics/cloth/",)),
        (7, ("files/asset_libraries/", "files/linked_libraries/")),
    ]
    return next((level for level, prefixes in groups if page.startswith(prefixes)), None)


def extract(raw, page):
    # Sphinx repeats a very large navigation tree on every page. Locate the
    # article boundary first, then parse only that subtree structurally.
    starts = list(re.finditer(r'<article\b[^>]*\brole\s*=\s*[\"\']main[\"\'][^>]*>', raw, re.I))
    if len(starts) != 1:
        raise ValueError(f"Expected one main article; found {len(starts)}")
    end = re.search(r'</article\s*>', raw[starts[0].end():], re.I)
    if end is None:
        raise ValueError("Main article is not closed")
    raw = raw[starts[0].start():starts[0].end() + end.end()]
    doc = Document()
    doc.feed(raw)
    doc.close()
    nodes = list(doc.root.walk())
    articles = [n for n in nodes if n.tag == "article" and n.attrs.get("role") == "main"]
    if len(articles) != 1:
        raise ValueError(f"Expected one main article; found {len(articles)}")
    article = articles[0]
    inside = list(article.walk())
    headings = [{"level": int(n.tag[1]), "text": compact(n.plain())}
                for n in inside if re.fullmatch(r"h[1-6]", n.tag)]
    title = next((h["text"] for h in headings if h["level"] == 1), "")
    body = markdown(article).strip() + "\n"
    record = {
        "page": page, "title": title, "priority": priority(page),
        "headings": headings,
        "anchors": [n.attrs["id"] for n in inside if n.attrs.get("id")],
        "admonitions": [{"classes": n.attrs.get("class", ""), "text": compact(n.plain())}
                        for n in inside if "admonition" in n.attrs.get("class", "").split()],
        "images": [dict(n.attrs) for n in inside if n.tag == "img"],
        "links": [dict(n.attrs, text=compact(n.plain())) for n in inside if n.tag == "a" and n.attrs.get("href")
                  and "headerlink" not in n.attrs.get("class", "").split()],
        "code_blocks": ["".join(c.plain() if isinstance(c, Element) else c for c in n.children) for n in inside if n.tag == "pre"],
        "tables": sum(n.tag == "table" for n in inside),
        "figures": sum(n.tag == "figure" for n in inside),
        "definition_lists": sum(n.tag == "dl" for n in inside),
        "parser_warnings": doc.mismatches,
        "article": article.data(),
    }
    # Screen for omitted/reordered text without mistaking inline markup for
    # missing words: e.g. <em>value</em><sup>2</sup> becomes *value*2.
    # This heuristic is not proof of semantic fidelity; keep the complete tree
    # and manually compare representative original pages as well.
    plain = article.plain()
    original_chars = re.findall(r"\w", plain)
    rendered_chars = re.findall(r"\w", body)
    pos = 0
    for char in rendered_chars:
        if pos < len(original_chars) and char == original_chars[pos]:
            pos += 1
    record["text_audit"] = {"source_word_characters": len(original_chars), "matched_in_order": pos,
                            "all_text_characters_retained": pos == len(original_chars)}
    return record, body


def local_target(root, page, reference):
    parts = urlsplit(reference)
    if parts.scheme or parts.netloc or not parts.path:
        return None
    target = (root / page).parent / unquote(parts.path)
    return target.resolve()


def make(root: Path, out: Path):
    root, out = root.resolve(), out.resolve()
    if out == root or root in out.parents:
        raise ValueError("Output must be outside the original manual")
    pages = sorted(root.rglob("*.html"))
    if not pages:
        raise ValueError("No HTML pages found")
    out.mkdir(parents=True, exist_ok=True)
    inventory, searchable = [], {}
    for number, source in enumerate(pages, 1):
        page = source.relative_to(root).as_posix()
        data = source.read_bytes()
        item = {"page": page, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
                "close_read": False, "api_checked": False, "visually_checked": False}
        try:
            record, body = extract(data.decode("utf-8", errors="strict"), page)
            missing = []
            for ref in [n.get("src", "") for n in record["images"]] + [n["href"] for n in record["links"]]:
                target = local_target(root, page, ref)
                if target is not None and not target.exists():
                    missing.append(ref)
            record["source_sha256"] = item["sha256"]
            record["missing_local_references"] = sorted(set(missing))
            dst = out / "pages" / Path(page).with_suffix(".json")
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            textfile = out / Path(page).with_suffix(".txt")
            textfile.parent.mkdir(parents=True, exist_ok=True)
            textfile.write_text(body, encoding="utf-8")
            searchable[Path(page).with_suffix("").as_posix()] = body
            item.update({k: record[k] for k in ("title", "priority", "tables", "figures", "definition_lists", "text_audit")})
            item.update(status="extracted", images=len(record["images"]), admonitions=len(record["admonitions"]),
                        parser_warnings=len(record["parser_warnings"]), missing_local_references=record["missing_local_references"])
        except Exception as error:
            item.update(status="failed", error=f"{type(error).__name__}: {error}")
        inventory.append(item)
        if number % 500 == 0:
            print(f"Extracted/attempted {number}/{len(pages)} HTML files", file=sys.stderr, flush=True)
    counts = collections.Counter(i["status"] for i in inventory)
    report = {"schema_version": 1, "source_root": str(root), "html_pages": len(pages),
              "counts": dict(counts), "close_read_pages": 0, "api_checked_pages": 0, "visually_checked_pages": 0,
              "text_audit_failures": [i["page"] for i in inventory if i.get("text_audit", {}).get("all_text_characters_retained") is False],
              "parser_warning_pages": [i["page"] for i in inventory if i.get("parser_warnings")],
              "missing_reference_pages": [i["page"] for i in inventory if i.get("missing_local_references")],
              "priority_counts": dict(collections.Counter(str(i.get("priority")) for i in inventory if i["status"] == "extracted")),
              "note": "Extraction does not mean close reading. Relative references resolve against original HTML, not output files."}
    (out / "inventory.jsonl").write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in inventory), encoding="utf-8")
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "all.json").write_text(json.dumps(searchable, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    result = make(Path(sys.argv[1]), Path(sys.argv[2]))
    if result["counts"].get("failed") or result["text_audit_failures"]:
        raise SystemExit(1)
