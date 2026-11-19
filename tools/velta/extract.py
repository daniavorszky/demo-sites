#!/usr/bin/env python3
"""Velta Doors: datele brute de pe veltadoors.ro (WooCommerce Store API, WP pages, store locator) → data.json.
Textele rămân verbatim; se schimbă doar majusculele din numele de categorii (UȘI ÎNFOLIATE → Uși înfoliate).
Folosire: python3 tools/velta/extract.py <folder cu prod1.json prod2.json cats.json pages.json stores.json>
"""
import json, re, sys, html
from html.parser import HTMLParser
from pathlib import Path

SRC = Path(sys.argv[1])
OUT = Path(__file__).with_name("data.json")

class Blocks(HTMLParser):
    """Elementor HTML → listă de blocuri text (h2..h6, p, li). Ignoră script/style/nav/footer/form."""
    KEEP = {"h1": "h", "h2": "h", "h3": "h", "h4": "h3", "h5": "h3", "h6": "h3", "p": "p", "li": "li"}
    SKIP = {"script", "style", "form", "nav", "footer", "button", "select", "svg"}
    def __init__(self):
        super().__init__(); self.out = []; self.cur = None; self.buf = []; self.skip = 0; self.bold = False
    def handle_starttag(self, t, a):
        if t in self.SKIP: self.skip += 1
        if self.skip: return
        if t in self.KEEP: self.flush(); self.cur = self.KEEP[t]
        if t == "br" and self.cur: self.buf.append("\n")
    def handle_endtag(self, t):
        if t in self.SKIP: self.skip = max(0, self.skip - 1); return
        if t in self.KEEP: self.flush()
    def handle_data(self, d):
        if not self.skip and self.cur: self.buf.append(d)
    def flush(self):
        txt = re.sub(r"[ \t ]+", " ", "".join(self.buf)).strip()
        if self.cur and txt and (not self.out or self.out[-1]["t"] != txt):
            self.out.append({"k": self.cur, "t": txt})
        self.cur = None; self.buf = []

def blocks(h):
    p = Blocks(); p.feed(h or ""); p.flush(); return p.out

def text(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h or ""))).strip()

def clean_html(h):
    """Descrierea de produs: păstrează doar p, ul, li, strong, br; scoate &nbsp; goale."""
    h = re.sub(r"<(?!/?(p|ul|ol|li|strong|b|br)\b)[^>]+>", "", h or "")
    h = re.sub(r"<(p|ul|ol|li|strong|b)\s[^>]*>", r"<\1>", h)
    h = re.sub(r"<p>(\s|&nbsp;)*</p>", "", h)
    return h.strip()

def title_case(s):
    """UȘI ÎNFOLIATE → Uși înfoliate; păstrează mm, Alkorcel etc."""
    if re.sub(r"\d+\s?mm", "", s) != re.sub(r"\d+\s?mm", "", s).upper(): return s
    w = s.lower()
    w = w[0].upper() + w[1:]
    return re.sub(r"(\d)\s?mm", r"\1 mm", w)

cats_raw = json.loads((SRC / "cats.json").read_text())
cats = []
for c in cats_raw:
    img = (c.get("image") or {}).get("src") or (re.search(r'src="([^"]+)"', c.get("description") or "") or [None, None])[1]
    cats.append({"id": c["id"], "parent": c["parent"], "slug": c["slug"], "name": title_case(c["name"]),
                 "count": c["count"], "image": img, "intro": text(re.sub(r"<img[^>]*>", "", c.get("description") or ""))})

prods = json.loads((SRC / "prod1.json").read_text()) + json.loads((SRC / "prod2.json").read_text())
products = []
for p in prods:
    products.append({
        "id": p["id"], "slug": p["slug"], "name": html.unescape(p["name"]),
        "cats": [c["slug"] for c in p["categories"]],
        "short": re.sub(r"^Descriere scurtă\s*:\s*", "", text(p["short_description"])),
        "desc": clean_html(p["description"]),
        "images": [i["src"] for i in p["images"]][:4],
        "attrs": {a["name"]: [t["name"] for t in a["terms"]] for a in p["attributes"]},
        "url": p["permalink"],
    })

PAGES = ["despre-noi", "sustenabilitate", "cariere", "contact", "catalog", "retea-de-vanzari",
         "politica-de-confidentialitate", "termeni-si-conditii"]
pages = {}
for pg in json.loads((SRC / "pages.json").read_text()):
    if pg["slug"] in PAGES:
        pages[pg["slug"]] = {"title": html.unescape(pg["title"]["rendered"]), "blocks": blocks(pg["content"]["rendered"])}

stores = [{k: s.get(k) for k in ("title", "address", "city", "phone", "email", "website", "lat", "lng")}
          for s in json.loads((SRC / "stores.json").read_text())]

data = {"source": "https://www.veltadoors.ro/", "extracted": "2026-11-19",
        "cats": cats, "products": products, "pages": pages, "stores": stores}
OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1))

# verificare: nimic important lipsă
assert len(products) == len(prods) and all(p["images"] for p in products), "produs fără imagine"
assert all(s in pages for s in PAGES), f"pagini lipsă: {set(PAGES) - set(pages)}"
assert len(stores) > 100
print(f"ok: {len(cats)} categorii, {len(products)} produse, {len(pages)} pagini, {len(stores)} magazine → {OUT}")
