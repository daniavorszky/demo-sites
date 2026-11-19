#!/usr/bin/env python3
"""Velta Doors: generează 3 site-uri statice complete din data.json (aceleași texte, trei skin-uri).
  python3 tools/velta/build.py            → static/velta-casa/, static/velta-atelier/, static/velta-mostrar/
Tipuri de pagini: homepage, categorie (21), produs (113), despre noi, sustenabilitate, cariere, contact,
rețea de vânzări (119 magazine, hartă + căutare), politica de confidențialitate, termeni.
Textele vin verbatim din data.json; titlurile de secțiune noi sunt doar etichete de navigare.
"""
import json, re, html, shutil
from pathlib import Path

D = json.loads(Path("tools/velta/data.json").read_text())
CATS = {c["slug"]: c for c in D["cats"]}
BYID = {c["id"]: c for c in D["cats"]}
TOP = ["usi-vopsite", "usi-infoliate-modulare", "usi-culisante", "usi-economice", "riflaje", "accesorii"]
# culorile colecțiilor din catalogul Velta Doors 2025
COLOR = {"usi-vopsite": "#9E0B15", "pantografate": "#9E0B15", "premium-living": "#6F2483", "class-living": "#273A7F",
         "usi-infoliate-modulare": "#2E7F3A", "usi-culisante": "#8A5E14", "usi-economice": "#A13415",
         "riflaje": "#6E3A3E", "accesorii": "#55504A"}
SWATCH = {"alb": "#F4F3EF", "antracit": "#3A3D40", "negru": "#1F1F1F", "frasin": "#C9B79C", "gri": "#9A9B9C",
          "stejar": "#B8925E", "șampanie": "#D9C7A7", "gri șampanie": "#BDB3A3", "nevopsită": "#E8E2D6",
          "wenge": "#4A3527", "nuc": "#6E4A2E", "maro": "#6B4A35", "gri piatră": "#8E8B85", "nuc african": "#7A5236",
          "măslin": "#7D7A5A", "twist": "#A89A86", "cașmir": "#D8CBB8", "natur": "#D6B98C", "stejar alb": "#E2D6C2",
          "pin nordic": "#D9C49E", "gri stejar": "#9C948A"}
e = html.escape

def children(slug):
    cid = CATS[slug]["id"]
    return [c for c in D["cats"] if c["parent"] == cid and c["count"]]

def top_of(slug):
    c = CATS[slug]
    while c["parent"]: c = BYID[c["parent"]]
    return c["slug"]

def color(slug):
    c = CATS.get(slug)
    while c:
        if c["slug"] in COLOR: return COLOR[c["slug"]]
        c = BYID.get(c["parent"])
    return "#55504A"

def descendants(slug):
    out = {slug}
    for c in D["cats"]:
        if c["parent"] == CATS[slug]["id"]: out |= descendants(c["slug"])
    return out

def prods_in(slug):
    """Produsele categoriei, inclusiv din subcategorii (Woo leagă unele produse doar de frunză)."""
    ds = descendants(slug)
    return [p for p in D["products"] if ds & set(p["cats"])]

def prod_cat(p):
    """Cea mai specifică categorie a produsului (frunza)."""
    leaves = [s for s in p["cats"] if s in CATS and not any(s2 != s and CATS[s2]["parent"] == CATS[s]["id"] for s2 in p["cats"] if s2 in CATS)]
    return leaves[0] if leaves else p["cats"][0]

def finishes(p):
    return p["attrs"].get("Finisaj", [])

def parse_short(p):
    s = p["short"]
    m = re.match(r"DESCRIERE:\s*(.*?)\s*FINISAJ:\s*(.*)$", s, re.S)
    return (m.group(1), m.group(2)) if m else (s, "")

def sections(p):
    """Descrierea Woo → [(titlu, [rânduri])]. Titlurile sunt cele din descriere (DISPONIBIL IN DIMENSIUNILE etc.)."""
    h = re.sub(r"Add to Wishlist.*", "", p["desc"], flags=re.S)
    parts = re.split(r"<(?:b|strong)>(.*?)</(?:b|strong)>", h)
    out = []
    lead = [l for l in (re.sub(r"<[^>]+>", "\n", parts[0]).split("\n")) if l.strip()]
    if lead: out.append(("", lead))
    for i in range(1, len(parts), 2):
        title = html.unescape(parts[i]).strip().rstrip(":").strip()
        body = re.sub(r"<[^>]+>", "\n", parts[i + 1] if i + 1 < len(parts) else "")
        lines = [re.sub(r"^[·•\-\s:]+", "", html.unescape(l)).strip() for l in body.split("\n")]
        lines = [l for l in lines if l and l != "\xa0"]
        if title and lines: out.append((title, lines))
        elif title and not lines and out: out[-1][1].append(title)
    return out

def nice(t):
    """DISPONIBIL IN DIMENSIUNILE → Disponibil în dimensiunile (doar majusculele)."""
    if t != t.upper(): return t
    t = t.lower().replace(" in ", " în ").replace("usa", "ușa").replace("tehnice", "tehnice")
    return t[0].upper() + t[1:]

def page_blocks(slug):
    return D["pages"][slug]["blocks"]

def blocks_html(bl, skip=0):
    out, ul = [], False
    for b in bl[skip:]:
        if b["k"] == "li":
            if not ul: out.append("<ul>"); ul = True
            out.append(f"<li>{e(b['t'])}</li>"); continue
        if ul: out.append("</ul>"); ul = False
        tag = {"h": "h2", "h3": "h3"}.get(b["k"], "p")
        out.append(f"<{tag}>{e(b['t'])}</{tag}>")
    if ul: out.append("</ul>")
    return "\n".join(out)

HOME_TXT = {  # homepage veltadoors.ro, verbatim
 "hero": "Uși pentru fiecare dintre noi",
 "slider": "Uși către lumea ta",
 "cine": ["La Velta Doors, credem că o ușă nu e doar un obiect funcțional – e începutul fiecărei povești de acasă.",
          "De peste două decenii, proiectăm și construim uși care oferă mai mult decât siguranță: oferă liniște, confort și un sentiment de „aici aparțin”.",
          "Folosim materiale de calitate, tehnologii moderne și un design atent gândit, pentru ca fiecare ușă să reziste în timp și să se integreze perfect în stilul casei tale."],
 "semnatura": "Velta Doors. O ușă. O promisiune. Un acasă.",
 "inseamna": ["Când închizi ușa în urma ta, începe acasă.", "Locul în care ești liber să fii tu – oricând, oricum.",
              "Unde te așteaptă cei dragi, fie că vorbim de copii, familie sau de Max, Kitty, Musette și Blană.",
              "Acolo unde sunteți voi – împreună, în siguranță, cu râsete, jocuri și povești.",
              "Velta Doors înseamnă mai mult decât o ușă – e începutul unui cămin.", "Pentru familii de 7 sau de 2."],
 "mereu": "Velta Doors – mereu liber, dincolo de prag",
 "retea": "Folosește harta de mai jos pentru a găsi cel mai apropiat magazin al partenerilor noștri autorizați",
}
CONTACT = {"addr": "Str. Principală nr. 94, Petelea, Jud. Mureș, România.", "tel": "+40 746 233107", "mail": "office@veltadoors.ro"}
CATALOG_PDF = "https://www.veltadoors.ro/wp-content/uploads/2025/10/VELTA_DOORS_CATALOG_2025.pdf"
A = "/velta-assets"

# ───────────────────────────── skin-uri ─────────────────────────────
SKINS = {
 "casa": {
  "title": "Casa", "fonts": "family=Newsreader:opsz,wght@6..72,300;6..72,400;6..72,500&family=Work+Sans:wght@400;500",
  "css": """
:root{--bg:#FFFFFF;--ink:#2A2724;--soft:#6A635B;--line:#E6E1DA;--tint:#F5F2EE;--acc:#8A5E14;--head:"Newsreader",Georgia,serif;--ui:"Work Sans",system-ui,sans-serif}
body{font:400 17px/1.6 var(--ui)}
h1,h2,h3,.serif{font-family:var(--head);font-weight:400;letter-spacing:-.005em}
h1{font-size:clamp(40px,5.2vw,76px);line-height:1.02}
h2{font-size:clamp(30px,3vw,44px);line-height:1.1}
.hero-casa{position:relative;height:min(88vh,860px);background:#ddd center/cover}
.hero-casa .cap{position:absolute;left:var(--pad);right:var(--pad);bottom:clamp(28px,5vw,64px);color:#fff;max-width:760px;text-shadow:0 1px 24px rgba(0,0,0,.35)}
.hero-casa .cap p{font-family:var(--head);font-size:clamp(20px,1.8vw,26px);margin-top:12px}
.hero-casa:after{content:"";position:absolute;inset:50% 0 0;background:linear-gradient(transparent,rgba(30,24,18,.45))}
.hero-casa .cap{z-index:1}
.photoline{display:grid;grid-template-columns:1.4fr 1fr 1fr;gap:20px}
.photoline a .ph{aspect-ratio:3/4;overflow:hidden}.photoline a:first-child .ph{aspect-ratio:auto;height:100%}
.photoline figcaption{font-family:var(--head);font-size:19px;padding-top:10px}
.photoline small{display:block;font:400 14px var(--ui);color:var(--soft)}
.quote{font-family:var(--head);font-size:clamp(24px,2.4vw,34px);line-height:1.35;max-width:880px}
.quote p+p{margin-top:.4em}
.withface{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:clamp(32px,6vw,96px);align-items:end}
.withface img{width:100%}
""",
 },
 "atelier": {
  "title": "Atelier", "fonts": "family=IBM+Plex+Sans:wght@300;400;500;600&family=IBM+Plex+Mono:wght@400;500",
  "css": """
:root{--bg:#F6F2EA;--ink:#24211D;--soft:#5E574E;--line:#DCD3C4;--tint:#EDE6D9;--acc:#966511;--head:"IBM Plex Sans",system-ui,sans-serif;--ui:"IBM Plex Sans",system-ui,sans-serif;--mono:"IBM Plex Mono",ui-monospace,monospace}
body{font:400 17px/1.62 var(--ui)}
h1,h2,h3{font-family:var(--head);font-weight:300;letter-spacing:-.015em}
h1{font-size:clamp(38px,4.8vw,68px);line-height:1.05}
h2{font-size:clamp(28px,2.8vw,40px);line-height:1.12}
.mono,.specs dt{font-family:var(--mono);font-size:14px}
.hero-at{display:grid;grid-template-columns:1.25fr 1fr;min-height:min(84vh,820px)}
.hero-at .ph{background:#ccc center/cover}
.hero-at .t{padding:clamp(32px,5vw,72px) var(--pad);display:flex;flex-direction:column;justify-content:flex-end;gap:20px}
.hero-at .t p{color:var(--soft);max-width:520px}
.two-mak{display:grid;grid-template-columns:1fr 1fr 1fr;gap:clamp(24px,4vw,56px);align-items:start}
.two-mak img{width:100%;aspect-ratio:4/5;object-fit:cover}
.two-mak h3{font-size:22px;font-weight:500;margin-bottom:8px}
.coll-tech a{display:grid;grid-template-columns:200px 1fr 1fr;gap:28px;padding:28px 0;border-top:1px solid var(--line);align-items:start}
.coll-tech a:last-child{border-bottom:1px solid var(--line)}
.coll-tech img{width:200px;height:140px;object-fit:cover}
.coll-tech h3{font-size:26px;font-weight:400}
.coll-tech .mono{color:var(--soft);line-height:1.8}
.coll-tech a:hover h3{color:var(--acc)}
""",
 },
 "mostrar": {
  "title": "Mostrar", "fonts": "family=Instrument+Sans:wght@400;500;600;700",
  "css": """
:root{--bg:#FFFFFF;--ink:#1F1D1B;--soft:#5F5A55;--line:#E4DED6;--tint:#ECE6DE;--acc:#9E0B15;--head:"Instrument Sans",system-ui,sans-serif;--ui:"Instrument Sans",system-ui,sans-serif}
body{font:400 16.5px/1.6 var(--ui)}
h1,h2,h3{font-family:var(--head);font-weight:600;letter-spacing:-.02em}
h1{font-size:clamp(40px,5.4vw,80px);line-height:1}
h2{font-size:clamp(28px,2.8vw,42px);line-height:1.08}
.faces{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}
.faces img{width:100%;aspect-ratio:3/4;object-fit:cover}
.hero-mo .t{display:flex;justify-content:space-between;align-items:flex-end;gap:32px;flex-wrap:wrap;padding:clamp(28px,4vw,48px) var(--pad) 0}
.hero-mo .t p{max-width:440px;color:var(--soft)}
.shelf{background:var(--tint);padding:40px var(--pad) 28px;margin-top:0}
.shelf .row{display:flex;gap:18px;overflow-x:auto;padding-bottom:12px;scrollbar-width:thin}
.shelf .door{flex:0 0 150px;text-align:center;font-size:14px}
.shelf .door img{width:150px;height:220px;object-fit:contain;mix-blend-mode:multiply}
.shelf .door b{display:block;font-weight:600;margin-top:6px}
.blocks{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.blocks a{display:flex;flex-direction:column;justify-content:space-between;min-height:300px;padding:24px;color:#fff;background:var(--c) center/cover;position:relative;overflow:hidden}
.blocks a .im{position:absolute;inset:0;background:center/cover;mix-blend-mode:multiply;opacity:.55;transition:opacity .6s}
.blocks a:hover .im{opacity:.75}
.blocks a *{position:relative}
.blocks h3{font-size:30px;line-height:1.05}
.blocks small{font-size:14px;opacity:.9}
""",
 },
}

BASE_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
:root{--pad:clamp(20px,4.5vw,64px)}
body{background:var(--bg);color:var(--ink)}
a{color:inherit;text-decoration:none}
img{display:block;max-width:100%}
.wrap{padding:0 var(--pad)}
section{padding:clamp(64px,8vw,112px) var(--pad) 0}
header.site{display:flex;align-items:center;gap:28px;padding:16px var(--pad);border-bottom:1px solid var(--line);background:var(--bg);position:sticky;top:0;z-index:20}
header.site .logo img{height:50px;width:auto}
header.site nav{display:flex;gap:24px;font-size:15px}
header.site nav a:hover,header.site nav a.on{color:var(--acc)}
header.site form{margin-left:auto;display:flex;align-items:center;gap:8px;border-bottom:1px solid var(--line);padding:6px 0;min-width:0;flex:0 1 300px}
header.site input{border:0;background:none;font:inherit;font-size:15px;color:var(--ink);outline:none;flex:1;min-width:0}
header.site .buy{font-size:15px;font-weight:500;border-bottom:1.5px solid var(--acc);padding-bottom:2px;white-space:nowrap}
.menu-btn{display:none;background:none;border:0;font:inherit;font-size:15px;color:var(--ink);cursor:pointer}
.crumb{font-size:14px;color:var(--soft);padding:22px var(--pad) 0}
.crumb a:hover{color:var(--ink)}
.lead{font-size:19px;color:var(--soft);max-width:640px;margin-top:14px}
.btn{display:inline-block;background:var(--ink);color:var(--bg);padding:14px 22px;font-weight:500;font-size:15px}
.btn.l{background:none;color:var(--ink);border:1px solid var(--ink)}
.more{font-weight:500;border-bottom:1.5px solid var(--acc);padding-bottom:2px}
.sh{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;flex-wrap:wrap;margin-bottom:32px}
/* grilă produse */
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:40px 22px}
.card .ph{aspect-ratio:4/5;background:var(--tint);overflow:hidden}
.card .ph img{width:100%;height:100%;object-fit:contain;mix-blend-mode:multiply;transition:transform .8s cubic-bezier(.2,.7,.2,1)}
.card:hover .ph img{transform:scale(1.035)}
.card h3{font-family:var(--ui);font-size:16px;font-weight:500;letter-spacing:0;margin-top:12px}
.card p{font-size:14px;color:var(--soft)}
.card[hidden]{display:none}
.dots{display:flex;gap:5px;margin-top:6px}
.dot{width:14px;height:14px;border-radius:50%;border:1px solid rgba(0,0,0,.15);display:inline-block}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 28px}
.chip{border:1px solid var(--line);background:none;padding:8px 14px;font:inherit;font-size:14px;color:var(--ink);cursor:pointer}
.chip.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.chip .dot{width:10px;height:10px;vertical-align:-1px;margin-right:6px}
/* pagina de categorie */
.cat-top{display:grid;grid-template-columns:1fr 1fr;gap:clamp(24px,4vw,64px);align-items:end;padding:28px var(--pad) 0}
.cat-top .ph{aspect-ratio:16/10;background:var(--tint) center/cover}
.cat-top .bar{width:44px;height:6px;background:var(--c);margin-bottom:18px}
.subs{display:flex;gap:28px;flex-wrap:wrap;margin-top:22px;font-size:15px}
.subs a{border-bottom:1px solid var(--line);padding-bottom:3px}
.subs a:hover{border-color:var(--c)}
/* pagina de produs */
.prod{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:clamp(28px,5vw,80px);padding:24px var(--pad) 0;align-items:start}
.gal .main{background:var(--tint);aspect-ratio:4/5;display:flex;align-items:center;justify-content:center}
.gal .main img{max-height:100%;object-fit:contain;mix-blend-mode:multiply}
.gal .th{display:flex;gap:10px;margin-top:10px}
.gal .th img{width:84px;height:100px;object-fit:contain;background:var(--tint);cursor:pointer;mix-blend-mode:multiply;border:1px solid transparent}
.gal .th img.on{border-color:var(--ink)}
.info .col{display:inline-flex;align-items:center;gap:8px;font-size:14px;color:var(--soft)}
.info .col i{width:10px;height:10px;background:var(--c);display:inline-block}
.info h1{font-size:clamp(34px,3.6vw,52px);margin:10px 0 14px}
.info .desc{font-size:18px;max-width:520px}
.fin{margin-top:26px}
.fin h3,.specs h3{font-family:var(--ui);font-size:14px;font-weight:600;letter-spacing:0;margin-bottom:10px}
.fin .dots .dot{width:26px;height:26px}
.fin .dots{gap:10px;flex-wrap:wrap;align-items:center}
.fin span{font-size:14px;color:var(--soft);margin-right:12px}
.acts{display:flex;gap:12px;flex-wrap:wrap;margin-top:30px}
.specs{margin-top:36px;border-top:1px solid var(--line)}
.specs>div{padding:18px 0;border-bottom:1px solid var(--line)}
.specs ul{list-style:none;font-size:15.5px;line-height:1.75}
.specs details summary{cursor:pointer;font-size:14px;font-weight:600}
.specs details ul{margin-top:10px;font-size:14px;color:var(--soft)}
/* pagini de text */
.textpage{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,640px);gap:clamp(28px,6vw,96px);padding:28px var(--pad) 0}
.prose h2{font-size:clamp(24px,2.2vw,30px);margin:1.6em 0 .5em}
.prose h2:first-child{margin-top:0}
.prose h3{font-size:19px;margin:1.3em 0 .4em}
.prose p,.prose li{margin-bottom:.8em;color:var(--ink)}
.prose ul{padding-left:1.1em}
.side img{width:100%;margin-bottom:16px}
/* magazine */
.stores{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:28px;padding:24px var(--pad) 0}
#map{height:620px;background:var(--tint)}
.slist{max-height:620px;overflow:auto;border-top:1px solid var(--line)}
.slist .s{padding:14px 0;border-bottom:1px solid var(--line);font-size:15px}
.slist .s b{display:block;font-weight:600}
.slist .s span{color:var(--soft);font-size:14px}
.sfind{display:flex;gap:10px;margin-bottom:16px}
.sfind input{flex:1;border:1px solid var(--line);padding:12px 14px;font:inherit;background:none;color:var(--ink)}
.ask{display:flex;gap:10px;max-width:640px;border:1px solid var(--line);padding:6px 6px 6px 16px;align-items:center;background:var(--bg)}
.ask input{flex:1;border:0;font:inherit;outline:none;background:none;color:var(--ink);min-width:0}
.ask button{border:0;background:var(--ink);color:var(--bg);padding:12px 18px;font:inherit;font-size:15px;cursor:pointer}
footer.site{margin-top:clamp(80px,10vw,140px);padding:48px var(--pad);border-top:1px solid var(--line);display:grid;grid-template-columns:1.4fr 1fr 1fr 1fr;gap:28px;font-size:15px;color:var(--soft)}
footer.site b{display:block;color:var(--ink);font-weight:500;margin-bottom:8px}
footer.site a:hover{color:var(--ink)}
footer.site .roca img{height:46px;margin-top:6px}
@media (max-width:1100px){header.site nav{display:none}.menu-btn{display:block}header.site.open nav{display:flex;flex-direction:column;position:absolute;top:100%;left:0;right:0;background:var(--bg);padding:16px var(--pad);border-bottom:1px solid var(--line)}}
@media (max-width:900px){
 .grid{grid-template-columns:repeat(2,1fr);gap:28px 14px}
 .cat-top,.prod,.textpage,.stores{grid-template-columns:1fr}
 #map{height:320px}.slist{max-height:none}
 footer.site{grid-template-columns:1fr 1fr}
 header.site form{display:none}
 .photoline,.two-mak,.withface,.hero-at,.blocks{grid-template-columns:1fr}
 .coll-tech a{grid-template-columns:110px 1fr}.coll-tech img{width:110px;height:90px}.coll-tech a>.mono:last-child{display:none}
 .faces{grid-template-columns:repeat(2,1fr)}
 .hero-at .ph{min-height:52vh}
}
"""

# după skin: pe mobil, toate grilele cu mai multe coloane devin o coloană (inclusiv cele cu stil inline)
MOBILE_CSS = """
@media (max-width:900px){
 .photoline,.two-mak,.withface,.hero-at,.blocks{grid-template-columns:1fr!important}
 .photoline a .ph,.photoline a:first-child .ph{aspect-ratio:4/3;height:auto}
 .withface img{max-width:320px}
 .hero-casa{height:72vh}
 h1{overflow-wrap:break-word}
}
"""

NAV = [("Uși vopsite", "c/usi-vopsite/"), ("Uși înfoliate", "c/usi-infoliate-modulare/"), ("Culisante", "c/usi-culisante/"),
       ("Economice", "c/usi-economice/"), ("Riflaje", "c/riflaje/"), ("Accesorii", "c/accesorii/"), ("Despre noi", "despre-noi/")]

def shell(skin, B, title, body, active="", desc=""):
    S = SKINS[skin]
    nav = "".join(f'<a href="{B}/{u}"{" class=on" if active and u.startswith(active) else ""}>{e(n)}</a>' for n, u in NAV)
    return f"""<!doctype html>
<html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>{e(title)}</title>
<meta name="description" content="{e(desc or title)}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?{S['fonts']}&display=swap" rel="stylesheet">
<style>{BASE_CSS}{S['css']}{MOBILE_CSS}</style></head>
<body>
<header class="site"><a class="logo" href="{B}/"><img src="{A}/LOGO_VELTA_DOORS-02.png" alt="Velta Doors"></a>
<nav>{nav}</nav>
<form action="{B}/cauta/" role="search"><svg width="15" height="15" viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="7" cy="7" r="5.5" stroke="currentColor" stroke-width="1.4"/><path d="M11 11l3.5 3.5" stroke="currentColor" stroke-width="1.4"/></svg><input name="q" placeholder="Caută un model sau pune o întrebare" aria-label="Caută"></form>
<a class="buy" href="{B}/retea-de-vanzari/">Unde cumpăr</a>
<button class="menu-btn" onclick="this.parentNode.classList.toggle('open')">Meniu</button></header>
<main>{body}</main>
<footer class="site">
<div><b>{e(HOME_TXT['semnatura'])}</b>{e(CONTACT['addr'])}<br>{e(CONTACT['tel'])} · {e(CONTACT['mail'])}</div>
<div><b>Produse</b>{"<br>".join(f'<a href="{B}/c/{s}/">{e(CATS[s]["name"])}</a>' for s in TOP)}</div>
<div><b>Velta Doors</b><a href="{B}/despre-noi/">Despre noi</a><br><a href="{B}/sustenabilitate/">Sustenabilitate</a><br><a href="{B}/cariere/">Cariere</a><br><a href="{B}/contact/">Contact</a><br><a href="{CATALOG_PDF}">Catalog 2025 (PDF)</a></div>
<div><b>Legal</b><a href="{B}/politica-de-confidentialitate/">Politica de confidențialitate</a><br><a href="{B}/termeni-si-conditii/">Termeni și condiții</a><div class="roca"><img src="{A}/blacklogoroca@2x.png" alt="ROCA Industry"></div></div>
</footer>
</body></html>"""

def card(B, p):
    f = finishes(p)
    dots = "".join(f'<i class="dot" style="background:{SWATCH.get(x, "#ccc")}" title="{e(x)}"></i>' for x in f)
    return (f'<a class="card" href="{B}/p/{p["slug"]}/" data-f="{e("|".join(f))}"><div class="ph"><img loading="lazy" src="{p["img"][0]}" alt="{e(p["name"])}"></div>'
            f'<h3>{e(p["name"])}</h3><p>{e(CATS[prod_cat(p)]["name"])}</p>{"<div class=dots>" + dots + "</div>" if dots else ""}</a>')

FILTER_JS = """<script>
// filtrul de finisaj pe grilă
document.querySelectorAll('.chips [data-f]').forEach(b=>b.onclick=()=>{const on=!b.classList.contains('on');document.querySelectorAll('.chips [data-f]').forEach(x=>x.classList.remove('on'));if(on)b.classList.add('on');const f=on?b.dataset.f:'';document.querySelectorAll('.grid .card').forEach(c=>c.hidden=!!f&&!c.dataset.f.split('|').includes(f))});
</script>"""

def cat_page(skin, B, slug):
    c = CATS[slug]; col = color(slug); ps = prods_in(slug)
    parent = BYID.get(c["parent"])
    crumb = f'<a href="{B}/">Acasă</a> / ' + (f'<a href="{B}/c/{parent["slug"]}/">{e(parent["name"])}</a> / ' if parent else "") + e(c["name"])
    subs = children(slug)
    subs_html = ('<div class="subs">' + "".join(f'<a href="{B}/c/{s["slug"]}/">{e(s["name"])} <span style="color:var(--soft)">{s["count"]}</span></a>' for s in subs) + "</div>") if subs else ""
    fins = sorted({x for p in ps for x in finishes(p)}, key=lambda x: -sum(x in finishes(p) for p in ps))
    chips = ('<div class="chips">' + "".join(f'<button class="chip" data-f="{e(x)}"><i class="dot" style="background:{SWATCH.get(x, "#ccc")}"></i>{e(x)}</button>' for x in fins) + "</div>") if len(fins) > 1 else ""
    img = c.get("img") or (CATS[top_of(slug)].get("img")) or ""
    intro = c.get("intro") or ""
    body = f"""<div class="crumb">{crumb}</div>
<div class="cat-top" style="--c:{col}"><div><div class="bar"></div><h1>{e(c["name"])}</h1>{f'<p class="lead">{e(intro)}</p>' if intro else ""}<p class="lead">{len(ps)} {"model" if len(ps) == 1 else "modele"}</p>{subs_html}</div>
<div class="ph" style="background-image:url({img})"></div></div>
<section style="padding-top:48px">{chips}<div class="grid">{"".join(card(B, p) for p in ps)}</div></section>{FILTER_JS}"""
    return shell(skin, B, f"{c['name']} – Velta Doors", body, "c/" + top_of(slug))

def prod_page(skin, B, p):
    pc = prod_cat(p); col = color(pc); top = top_of(pc)
    desc, fin = parse_short(p)
    secs = sections(p)
    crumb = f'<a href="{B}/">Acasă</a> / <a href="{B}/c/{top}/">{e(CATS[top]["name"])}</a>' + (f' / <a href="{B}/c/{pc}/">{e(CATS[pc]["name"])}</a>' if pc != top else "") + f" / {e(p['name'])}"
    th = "".join(f'<img src="{u}" alt="" onclick="document.getElementById(\'mi\').src=this.src;this.parentNode.querySelectorAll(\'img\').forEach(x=>x.classList.toggle(\'on\',x===this))"{" class=on" if i == 0 else ""}>' for i, u in enumerate(p["img"])) if len(p["img"]) > 1 else ""
    fins = finishes(p)
    fin_html = (f'<div class="fin"><h3>Finisaj</h3><div class="dots">' + "".join(f'<i class="dot" style="background:{SWATCH.get(x, "#ccc")}"></i><span>{e(x)}</span>' for x in fins) + "</div></div>") if fins else ""
    spec = []
    for t, lines in secs:
        if not t:
            continue
        lst = "".join(f"<li>{e(l)}</li>" for l in lines)
        if re.search(r"COD|ACCESORII|DOCUMENTE", t, re.I):
            spec.append(f"<div><details><summary>{e(nice(t))}</summary><ul>{lst}</ul></details></div>")
        else:
            spec.append(f"<div><h3>{e(nice(t))}</h3><ul>{lst}</ul></div>")
    lead = "".join(f"<p>{e(l)}</p>" for t, ls in secs if not t for l in ls)
    rel = [x for x in prods_in(pc) if x["slug"] != p["slug"]][:4]
    body = f"""<div class="crumb">{crumb}</div>
<div class="prod" style="--c:{col}"><div class="gal"><div class="main"><img id="mi" src="{p["img"][0]}" alt="{e(p["name"])}"></div><div class="th">{th}</div></div>
<div class="info"><span class="col"><i></i>{e(CATS[pc]["name"])}</span><h1>{e(p["name"])}</h1>
<p class="desc">{e(desc)}{(" Finisaj: " + e(fin) + ".") if fin else ""}</p>{lead and f'<div class="desc" style="margin-top:10px;font-size:16px;color:var(--soft)">{lead}</div>'}
{fin_html}
<div class="acts"><a class="btn" href="{B}/retea-de-vanzari/">Găsește un magazin</a><a class="btn l" href="{B}/contact/?model={e(p["name"])}">Întreabă despre acest model</a></div>
<div class="specs">{"".join(spec)}</div></div></div>
{f'<section><div class="sh"><h2>Din aceeași colecție</h2><a class="more" href="{B}/c/{pc}/">Toate modelele</a></div><div class="grid">{"".join(card(B, x) for x in rel)}</div></section>' if rel else ""}"""
    return shell(skin, B, f"{p['name']} – Velta Doors", body, "c/" + top, desc)

def text_page(skin, B, slug, side_img=None, skip=0, extra=""):
    pg = D["pages"][slug]
    side = f'<div class="side"><img src="{side_img}" alt=""></div>' if side_img else "<div></div>"
    body = f"""<div class="crumb"><a href="{B}/">Acasă</a> / {e(pg["title"])}</div>
<div class="textpage">{side}<div class="prose"><h1 style="margin-bottom:28px">{e(pg["title"])}</h1>{blocks_html(pg["blocks"], skip)}{extra}</div></div>"""
    return shell(skin, B, f"{pg['title']} – Velta Doors", body, slug)

def stores_page(skin, B):
    st = D["stores"]
    items = "".join(f'<div class="s" data-q="{e((s["title"] + " " + (s["city"] or "") + " " + (s["address"] or "")).lower())}" data-ll="{s["lat"]},{s["lng"]}"><b>{e(s["title"])}</b><span>{e(s["address"] or "")}</span>{f"<br><span>{e(s["phone"])}</span>" if s.get("phone") else ""}</div>' for s in sorted(st, key=lambda s: (s["city"] or "")))
    body = f"""<div class="crumb"><a href="{B}/">Acasă</a> / Rețea de vânzări</div>
<div class="wrap" style="padding-top:24px"><h1>Rețea de vânzări</h1><p class="lead">{e(HOME_TXT["retea"])}</p></div>
<div class="stores"><div><div class="sfind"><input id="sq" placeholder="Oraș, județ sau magazin" aria-label="Caută"><button class="btn" id="geo" type="button">Caută după locația ta</button></div><div class="slist" id="sl">{items}</div></div><div id="map"></div></div>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script>
const m=L.map('map',{{scrollWheelZoom:false}}).setView([45.9,24.9],7);
L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',{{attribution:'© OpenStreetMap'}}).addTo(m);
const rows=[...document.querySelectorAll('#sl .s')];const mk=rows.map(r=>{{const [a,b]=r.dataset.ll.split(',').map(Number);const x=L.circleMarker([a,b],{{radius:6,color:'#222',weight:1,fillColor:getComputedStyle(document.body).getPropertyValue('--acc'),fillOpacity:.9}}).addTo(m).bindPopup(r.innerHTML);r.onclick=()=>{{m.setView([a,b],13);x.openPopup()}};return [r,x,a,b]}});
document.getElementById('sq').oninput=e=>{{const q=e.target.value.toLowerCase().trim();const vis=[];mk.forEach(([r,x,a,b])=>{{const ok=!q||r.dataset.q.includes(q);r.hidden=!ok;ok?x.addTo(m):x.remove();if(ok)vis.push([a,b])}});if(q&&vis.length)m.fitBounds(vis,{{maxZoom:12,padding:[30,30]}})}};
document.getElementById('geo').onclick=()=>navigator.geolocation&&navigator.geolocation.getCurrentPosition(p=>{{const {{latitude:a,longitude:b}}=p.coords;m.setView([a,b],11);mk.sort((u,v)=>((u[2]-a)**2+(u[3]-b)**2)-((v[2]-a)**2+(v[3]-b)**2)).forEach(([r])=>r.parentNode.appendChild(r))}});
</script>"""
    return shell(skin, B, "Rețea de vânzări – Velta Doors", body, "retea", HOME_TXT["retea"])

def search_page(skin, B):
    idx = [{"n": p["name"], "u": f"{B}/p/{p['slug']}/", "i": p["img"][0], "c": CATS[prod_cat(p)]["name"], "f": finishes(p)} for p in D["products"]]
    body = f"""<div class="crumb"><a href="{B}/">Acasă</a> / Căutare</div>
<div class="wrap" style="padding-top:24px"><h1>Caută</h1>
<form class="ask" style="margin-top:20px" onsubmit="return false"><input id="q" placeholder="Ex.: ușă albă cu geam, Velta Cube, riflaj stejar" aria-label="Caută"><button>Caută</button></form>
<p class="lead" id="note" style="font-size:16px">Caută după nume, colecție sau finisaj. Întrebările puse în propoziție primesc răspuns de la asistentul Velta Doors, din catalog.</p></div>
<section style="padding-top:32px"><div class="grid" id="res"></div></section>
<script>
const I={json.dumps(idx, ensure_ascii=False)};
const q=document.getElementById('q'),R=document.getElementById('res');
function run(){{const t=q.value.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').split(/\\s+/).filter(w=>w.length>1);
R.innerHTML=I.filter(p=>{{const h=(p.n+' '+p.c+' '+p.f.join(' ')).toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');return t.length&&t.every(w=>h.includes(w)||w.length<4)}}).slice(0,24).map(p=>`<a class="card" href="${{p.u}}"><div class="ph"><img src="${{p.i}}" alt=""></div><h3>${{p.n}}</h3><p>${{p.c}}</p></a>`).join('')}}
q.value=new URLSearchParams(location.search).get('q')||'';q.oninput=run;run();
</script>"""
    return shell(skin, B, "Caută – Velta Doors", body)

def contact_page(skin, B):
    pg = D["pages"]["contact"]
    form = f"""<form class="cform" onsubmit="this.innerHTML='<p>Mulțumim. Formularul e demonstrativ în această propunere.</p>';return false" style="display:grid;gap:12px;margin-top:28px">
<input placeholder="Nume" required style="padding:12px;border:1px solid var(--line);font:inherit;background:none;color:var(--ink)"><input type="email" placeholder="Email" required style="padding:12px;border:1px solid var(--line);font:inherit;background:none;color:var(--ink)"><input placeholder="Telefon" style="padding:12px;border:1px solid var(--line);font:inherit;background:none;color:var(--ink)">
<textarea id="msg" rows="5" placeholder="Cu ce vă putem ajuta?" style="padding:12px;border:1px solid var(--line);font:inherit;background:none;color:var(--ink)"></textarea>
<label style="font-size:14px;color:var(--soft)"><input type="checkbox" required> Am citit și sunt de acord cu <a href="{B}/politica-de-confidentialitate/" style="text-decoration:underline">Politica de confidențialitate</a>.</label><button class="btn" style="justify-self:start;border:0;cursor:pointer">Trimite</button></form>
<script>const m=new URLSearchParams(location.search).get('model');if(m)document.getElementById('msg').value='Despre modelul '+m+': ';</script>"""
    extra = f"<h2>Aveți întrebări?</h2><p>{e(CONTACT['addr'])}<br>{e(CONTACT['tel'])}<br>{e(CONTACT['mail'])}</p>{form}"
    return text_page(skin, B, "contact", None, 0, extra)

# ───────────────────────────── homepage-uri ─────────────────────────────
def home_casa(B):
    tops = [CATS[s] for s in TOP if CATS[s].get("img")]
    pl = "".join(f'<a href="{B}/c/{c["slug"]}/"><figure><div class="ph"><img src="{c["img"]}" alt="" style="width:100%;height:100%;object-fit:cover"></div><figcaption>{e(c["name"])}<small>{len(prods_in(c["slug"]))} modele</small></figcaption></figure></a>' for c in tops[:3])
    pl2 = "".join(f'<a href="{B}/c/{c["slug"]}/"><figure><div class="ph"><img src="{c["img"]}" alt="" style="width:100%;height:100%;object-fit:cover"></div><figcaption>{e(c["name"])}<small>{len(prods_in(c["slug"]))} modele</small></figcaption></figure></a>' for c in tops[3:6])
    picks = [p for s in ("pantografate", "premium-living", "class-living", "infoliate-modulare") for p in prods_in(s)[:2]]
    body = f"""<div class="hero-casa" style="background-image:url({A}/k/i-034-329.jpg)"><div class="cap"><h1>{e(HOME_TXT["hero"])}</h1><p>{e(HOME_TXT["inseamna"][0])}</p></div></div>
<section><div class="quote">{"".join(f"<p>{e(t)}</p>" for t in HOME_TXT["cine"][:2])}</div><p style="margin-top:22px"><a class="more" href="{B}/despre-noi/">Povestea noastră</a></p></section>
<section><div class="sh"><h2>Portofoliu produse</h2><a class="more" href="{CATALOG_PDF}">Catalog 2025 (PDF)</a></div>
<div class="photoline">{pl}</div><div class="photoline" style="margin-top:20px;grid-template-columns:1fr 1fr 1.4fr">{pl2}</div></section>
<section><div class="sh"><h2>Câteva modele</h2><a class="more" href="{B}/c/usi-vopsite/">Toate ușile</a></div><div class="grid">{"".join(card(B, p) for p in picks)}</div></section>
<section><div class="withface"><div><h2 style="margin-bottom:24px">Ce înseamnă ușa Velta Doors</h2><div class="quote" style="font-size:clamp(20px,1.9vw,26px)">{"".join(f"<p>{e(t)}</p>" for t in HOME_TXT["inseamna"][1:])}</div><p style="margin-top:22px;font-weight:500">{e(HOME_TXT["mereu"])}</p></div><img src="{A}/k/i-042-365.jpg" alt="Portret din uși Velta Doors"></div></section>
<section><div class="sh"><div><h2>Rețea de vânzări</h2><p class="lead">{e(HOME_TXT["retea"])}</p></div></div>
<form class="ask" action="{B}/retea-de-vanzari/"><input placeholder="Orașul tău" aria-label="Oraș"><button>Caută</button></form>
<p style="margin-top:28px;color:var(--soft)">Aveți întrebări? <a class="more" href="{B}/cauta/">Întreabă asistentul Velta Doors</a> sau <a class="more" href="{B}/contact/">scrie-ne</a>.</p></section>"""
    return shell("casa", B, "Velta Doors – Uși de interior", body, "", HOME_TXT["cine"][0])

def tech_line(slug):
    """O linie tehnică din caracteristicile primului produs al colecției (text Velta)."""
    for p in prods_in(slug):
        for t, ls in sections(p):
            if re.search(r"CARACTERISTICI|Specificații", t, re.I): return ls[:3]
    return []

def dims_line(slug):
    for p in prods_in(slug):
        for t, ls in sections(p):
            if re.search(r"DIMENSIUN", t, re.I): return ls[:3]
    return []

def home_atelier(B):
    rows = ""
    for s in TOP:
        c = CATS[s]
        rows += f'<a href="{B}/c/{s}/"><img src="{c["img"]}" alt=""><div><h3>{e(c["name"])}</h3><p style="color:var(--soft);font-size:15px">{len(prods_in(s))} modele · {", ".join(e(x["name"]) for x in children(s)) or "&nbsp;"}</p></div><div class="mono">{"<br>".join(e(l) for l in (tech_line(s) or dims_line(s)))}</div></a>'
    fins = sorted({x for p in D["products"] for x in finishes(p)}, key=lambda x: -sum(x in finishes(p) for p in D["products"]))
    sw = "".join(f'<div style="text-align:center;font-size:13px"><div style="width:84px;height:84px;background:{SWATCH.get(x, "#ccc")};border:1px solid var(--line)"></div><div class="mono" style="margin-top:6px">{e(x)}</div></div>' for x in fins[:14])
    sus = [b for b in page_blocks("sustenabilitate") if b["k"] in ("h", "h3")][:3]
    ab = page_blocks("despre-noi")
    eco = next((b["t"] for b in ab if b["t"].startswith("Eco Euro Doors, cu")), "")
    ws = next((b["t"] for b in ab if b["t"].startswith("Workshop Doors este")), "")
    body = f"""<div class="hero-at"><div class="ph" style="background-image:url({A}/k/i-004-011.jpg)"></div>
<div class="t"><h1>Povestea ușii începe cu mult înainte de a ajunge în casa ta.</h1><p>{e(next((b["t"] for b in ab if b["t"].startswith("Povestea ușii")), "")[len("Povestea ușii începe cu mult înainte de a ajunge în casa ta. "):])}</p><p><a class="more" href="{B}/despre-noi/">Despre noi</a></p></div></div>
<section><div class="two-mak"><img src="{A}/k/i-003-009.jpg" alt="Șlefuirea unei uși"><div><h3>Eco Euro Doors</h3><p>{e(eco)}</p></div><div><h3>Workshop Doors</h3><p>{e(ws)}</p></div></div></section>
<section><div class="sh"><h2>Portofoliu produse</h2><a class="more" href="{CATALOG_PDF}">Catalog 2025 (PDF)</a></div><div class="coll-tech">{rows}</div></section>
<section><div class="sh"><h2>Finisaje</h2></div><div style="display:flex;flex-wrap:wrap;gap:18px">{sw}</div></section>
<section><div class="sh"><h2>Sustenabilitate</h2><a class="more" href="{B}/sustenabilitate/">Citește mai mult</a></div><div class="two-mak" style="grid-template-columns:repeat(3,1fr)">{"".join(f"<div><h3>{e(b['t'])}</h3><p>{e(next((x['t'] for x in page_blocks('sustenabilitate')[page_blocks('sustenabilitate').index(b)+1:] if x['k']=='p'), ''))}</p></div>" for b in sus)}</div></section>
<section><h2 style="margin-bottom:12px">Aveți întrebări?</h2><form class="ask" action="{B}/cauta/"><input name="q" placeholder="Ex.: ce include ușa Velta Cube?" aria-label="Întrebare"><button>Întreabă</button></form>
<p style="margin-top:16px;color:var(--soft)">sau <a class="more" href="{B}/retea-de-vanzari/">găsește un magazin partener</a></p></section>"""
    return shell("atelier", B, "Velta Doors – Uși de interior", body, "", HOME_TXT["cine"][0])

def home_mostrar(B):
    faces = "".join(f'<img src="{A}/k/{f}.jpg" alt="Portret din uși Velta Doors">' for f in ("i-016-161", "i-021-206", "i-033-327", "i-042-365"))
    shelf_p = [p for s in ("pantografate", "premium-living", "class-living", "celulare-infolliate", "infoliate-cu-folie-decor") for p in prods_in(s)[:3]]
    shelf = "".join(f'<a class="door" href="{B}/p/{p["slug"]}/"><img loading="lazy" src="{p["img"][0]}" alt=""><b>{e(p["name"].replace("Velta ", ""))}</b><span style="color:var(--soft)">{e(CATS[prod_cat(p)]["name"])}</span></a>' for p in shelf_p)
    blocks = []
    for s in ["pantografate", "premium-living", "class-living", "usi-infoliate-modulare", "usi-culisante", "usi-economice", "riflaje", "accesorii"]:
        c = CATS[s]; img = c.get("img") or CATS[top_of(s)].get("img")
        blocks.append(f'<a href="{B}/c/{s}/" style="--c:{color(s)}"><div class="im" style="background-image:url({img})"></div><small>{e(CATS[top_of(s)]["name"]) if top_of(s) != s else "&nbsp;"}</small><div><h3>{e(c["name"])}</h3><small>{len(prods_in(s))} modele</small></div></a>')
    body = f"""<div class="hero-mo"><div class="faces">{faces}</div><div class="t"><h1>{e(HOME_TXT["hero"])}</h1><p>{e(HOME_TXT["inseamna"][-2])} {e(HOME_TXT["inseamna"][-1])}</p></div></div>
<section style="padding-left:0;padding-right:0"><div class="shelf"><div class="sh" style="margin-bottom:18px"><h2>Portofoliu produse</h2><a class="more" href="{B}/c/usi-vopsite/">Toate modelele</a></div><div class="row">{shelf}</div></div></section>
<section><div class="blocks">{"".join(blocks)}</div></section>
<section><div class="sh"><div><h2>Rețea de vânzări</h2><p class="lead">{len(D["stores"])} de magazine partenere. {e(HOME_TXT["retea"])}</p></div><a class="btn" href="{B}/retea-de-vanzari/">Deschide harta</a></div></section>
<section><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:28px;border-top:1px solid var(--line);padding-top:28px">
<div><h3 style="font-size:22px;margin-bottom:8px">Povestea noastră</h3><p style="color:var(--soft)">{e(HOME_TXT["cine"][1])}</p><p style="margin-top:12px"><a class="more" href="{B}/despre-noi/">Despre noi</a></p></div>
<div><h3 style="font-size:22px;margin-bottom:8px">Catalog 2025</h3><p style="color:var(--soft)">Toate colecțiile, finisajele și dimensiunile, într-un singur document.</p><p style="margin-top:12px"><a class="more" href="{CATALOG_PDF}">Descarcă PDF</a></p></div>
<div><h3 style="font-size:22px;margin-bottom:8px">Aveți întrebări?</h3><p style="color:var(--soft)">Asistentul Velta Doors răspunde din catalog.</p><p style="margin-top:12px"><a class="more" href="{B}/cauta/">Întreabă</a></p></div></div></section>"""
    return shell("mostrar", B, "Velta Doors – Uși de interior", body, "", HOME_TXT["cine"][0])

HOMES = {"casa": home_casa, "atelier": home_atelier, "mostrar": home_mostrar}
SIDE = {"despre-noi": f"{A}/k/i-003-009.jpg", "sustenabilitate": f"{A}/2.jpg", "cariere": f"{A}/k/i-004-011.jpg"}

def write(path, s):
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(s)

n = 0
for skin in SKINS:
    root = Path("static") / f"velta-{skin}"
    if root.exists(): shutil.rmtree(root)
    B = f"/velta-{skin}"
    write(root / "index.html", HOMES[skin](B)); n += 1
    for c in D["cats"]:
        if c["count"]: write(root / "c" / c["slug"] / "index.html", cat_page(skin, B, c["slug"])); n += 1
    for p in D["products"]:
        write(root / "p" / p["slug"] / "index.html", prod_page(skin, B, p)); n += 1
    for s in ("despre-noi", "sustenabilitate", "cariere", "politica-de-confidentialitate", "termeni-si-conditii"):
        write(root / s / "index.html", text_page(skin, B, s, SIDE.get(s))); n += 1
    write(root / "contact" / "index.html", contact_page(skin, B)); n += 1
    write(root / "retea-de-vanzari" / "index.html", stores_page(skin, B)); n += 1
    write(root / "cauta" / "index.html", search_page(skin, B)); n += 1
    write(root / "_meta.json", json.dumps({"label": f"Velta Doors · {SKINS[skin]['title']} (site complet)", "source": D["source"],
          "note": "propunere redesign, toate paginile, texte și poze veltadoors.ro + catalog 2025", "company": "Velta Doors", "contact": "Madalina"}, ensure_ascii=False))

# verificare: fiecare link intern duce la o pagină generată
import glob
bad = set()
for f in glob.glob("static/velta-casa/**/index.html", recursive=True) + glob.glob("static/velta-atelier/**/index.html", recursive=True) + glob.glob("static/velta-mostrar/**/index.html", recursive=True):
    for href in re.findall(r'href="(/velta-(?:casa|atelier|mostrar)/[^"?#]*)', Path(f).read_text()):
        if not Path("static" + href.rstrip("/") + "/index.html").exists() and not Path("static" + href).is_file():
            bad.add(href)
assert not bad, f"linkuri rupte: {sorted(bad)[:10]}"
print(f"ok: {n} pagini în 3 skin-uri, 0 linkuri interne rupte")
