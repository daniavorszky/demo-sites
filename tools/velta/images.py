#!/usr/bin/env python3
"""Descarcă pozele din data.json (produse + categorii), le micșorează și scrie căile locale înapoi în data.json.
Produse: max 3 poze, 900 px, JPEG 74. Categorii: 1600 px. Ieșire: static/velta-assets/p/ și /c/.
Rulează din rădăcina demo-sites: python3 tools/velta/images.py
"""
import json, subprocess, urllib.request, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

ROOT = Path("static/velta-assets")
DATA = Path("tools/velta/data.json")
d = json.loads(DATA.read_text())

def fetch(url, sub, size):
    name = Path(url).stem[:60] + "-" + hashlib.md5(url.encode()).hexdigest()[:6] + ".jpg"
    out = ROOT / sub / name
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".src")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        tmp.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "74", "-Z", str(size), str(tmp), "--out", str(out)],
                       check=True, capture_output=True)
        tmp.unlink()
    return "/velta-assets/" + sub + "/" + name

jobs = [(p, i, u) for p in d["products"] for i, u in enumerate(p["images"][:3])]
with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(lambda j: fetch(j[2], "p", 900), jobs))
for p in d["products"]:
    p["img"] = []
for (p, i, u), local in zip(jobs, res):
    p["img"].append(local)
for c in d["cats"]:
    c["img"] = fetch(c["image"], "c", 1600) if c.get("image") else None

DATA.write_text(json.dumps(d, ensure_ascii=False, indent=1))
assert all(p["img"] for p in d["products"])
print(f"ok: {len(res)} poze produs, {sum(1 for c in d['cats'] if c['img'])} poze categorie")
