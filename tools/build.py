#!/usr/bin/env python3
"""Build the static website from data/pieces.json into _site/.

No dependencies beyond the Python standard library. All links are relative,
so the site works on GitHub Pages under /majolika/ and on a custom domain alike.

Usage: python tools/build.py [--data data/pieces.json] [--out _site]
"""
import argparse
import json
import re
import shutil
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_TITLE = "Modranská majolika"
SITE_SUB = "rodinná zbierka"

# ---------------------------------------------------------------- helpers

def e(v):
    return escape(str(v), quote=True)


def split_list(v):
    if v is None:
        return []
    return [x.strip() for x in re.split(r"[;\n]", str(v)) if x.strip()]


def strip_code(v):
    """'P3b SKM rozkvet (1927–1939)' -> 'SKM rozkvet (1927–1939)'; 'B pravdepodobná' -> 'pravdepodobná'; '2 veľmi dobrý' -> 'veľmi dobrý'."""
    if v is None:
        return ""
    s = str(v)
    s = re.sub(r"^(P\d[a-z]?|PX)\s+", "", s)
    s = re.sub(r"^[A-D]\s+(?=\S)", "", s)
    s = re.sub(r"^[0-5]\s+(?=\D)", "", s)
    return s


def cm(v):
    if v in (None, ""):
        return ""
    if isinstance(v, (int, float)):
        return f"{v:g}".replace(".", ",") + " cm"
    return f"{v} cm"


def qs(key, val):
    from urllib.parse import quote
    return f"?{key}={quote(str(val))}"


MOTIF = """<svg class="motif" viewBox="0 0 64 64" aria-hidden="true"><g fill="none" stroke-linecap="round">
<path d="M32 58V30" stroke="#4c7a3a" stroke-width="2.4"/>
<path d="M32 46c-8-1-13-6-14-12 6 0 12 4 14 12zM32 42c8-1 13-6 14-12-6 0-12 4-14 12z" fill="#4c7a3a"/>
<path d="M32 30c-9 0-14-8-12-18 5 3 8 7 9 11 0-6 1-12 3-17 2 5 3 11 3 17 1-4 4-8 9-11 2 10-3 18-12 18z" fill="#24408e"/>
<path d="M32 26c-3-2-4-6-3-10M32 26c3-2 4-6 3-10" stroke="#d49a2a" stroke-width="1.6"/>
<circle cx="32" cy="10" r="2" fill="#b0263f"/></g></svg>"""


def page(title, body, rel, active="", desc=""):
    nav = [("", "Úvod"), ("zbierka/", "Zbierka"), ("o-majolike/", "O modranskej majolike"), ("o-zbierke/", "O zbierke")]
    links = "".join(
        f'<a href="{rel}{href}"{" aria-current=\"page\"" if href == active else ""}>{e(lbl)}</a>' for href, lbl in nav
    )
    full_title = f"{title} · {SITE_TITLE}" if title else f"{SITE_TITLE} · {SITE_SUB}"
    return f"""<!DOCTYPE html>
<html lang="sk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc or 'Rodinná zbierka modranskej majoliky: katalóg kusov s fotografiami, datovaním, značkami a príbehmi.')}">
<link rel="icon" href="{rel}static/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{rel}static/style.css">
</head>
<body>
<header class="site">
  <a class="brand" href="{rel}">{MOTIF}<span><strong>{SITE_TITLE}</strong><small>{SITE_SUB}</small></span></a>
  <nav>{links}</nav>
</header>
<main>
{body}
</main>
<footer class="site">
  <div class="band" aria-hidden="true"></div>
  <p>{SITE_TITLE} · {SITE_SUB}. Fotografie a texty sú súčasťou súkromnej zbierky; prosíme, nepoužívajte ich bez súhlasu.</p>
</footer>
</body>
</html>
"""


def placeholder(cls="ph"):
    return f'<div class="{cls}"><svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="44" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="60" cy="60" r="30" fill="none" stroke="currentColor" stroke-width="1" stroke-dasharray="3 5"/></svg><span>foto pripravujeme</span></div>'


def card(p, rel):
    img = p["photos"][0] if p.get("photos") else None
    pic = (
        f'<img src="{rel}{e(img["thumb"])}" alt="{e(p.get("A2", ""))}" loading="lazy" width="{img["w"]}" height="{img["h"]}">'
        if img else placeholder()
    )
    meta = " · ".join(x for x in [strip_code(p.get("B1")).split(" (")[0], p.get("F1")] if x)
    return f"""<a class="card" href="{rel}kus/{e(p['slug'])}/">
  <div class="pic">{pic}</div>
  <div class="txt"><span class="num">{e(p['A1'])}</span><h3>{e(p.get('A2', ''))}</h3><p>{e(meta)}</p></div>
</a>"""


# ---------------------------------------------------------------- piece page

def dl(rows):
    items = [(k, v) for k, v in rows if v not in (None, "", [])]
    if not items:
        return ""
    return "<dl>" + "".join(f"<dt>{e(k)}</dt><dd>{v}</dd>" for k, v in items) + "</dl>"


def with_certainty(value, cert):
    if not value:
        return ""
    c = strip_code(cert)
    return e(value) + (f' <span class="cert" title="istota určenia">{e(c)}</span>' if c and c != "istá" else "")


def facet_link(rel, key, value, text=None):
    return f'<a href="{rel}zbierka/{qs(key, value)}">{e(text or value)}</a>'


def piece_page(p, data):
    rel = "../../"
    dmg = data.get("damage_codes", {})
    photos = p.get("photos", [])
    if photos:
        main = photos[0]
        gallery = f"""<figure class="main"><a href="{rel}{e(main['src'])}" data-lightbox><img id="mainimg" src="{rel}{e(main['src'])}" alt="{e(p.get('A2',''))}" width="{main['w']}" height="{main['h']}"></a><figcaption id="maincap">{e(main['label'])}</figcaption></figure>"""
        if len(photos) > 1:
            gallery += '<div class="thumbs">' + "".join(
                f'<button type="button" data-src="{rel}{e(ph["src"])}" data-cap="{e(ph["label"])}"{" aria-current=\"true\"" if i == 0 else ""}><img src="{rel}{e(ph["thumb"])}" alt="{e(ph["label"])}" loading="lazy"></button>'
                for i, ph in enumerate(photos)
            ) + "</div>"
    else:
        gallery = f'<figure class="main">{placeholder("ph big")}</figure>'

    period = p.get("B1")
    dating = with_certainty(p.get("B2") or strip_code(period), p.get("B3"))
    if period:
        dating += f'<br><small>{facet_link(rel, "obdobie", period, strip_code(period))}</small>'

    sections = []
    sections.append(("Datovanie a pôvod", dl([
        ("Datovanie", dating),
        ("Základ datovania", e(p.get("B4", "")) if p.get("B4") else ""),
        ("Výrobca", facet_link(rel, "vyrobca", p["B5"]) if p.get("B5") else ""),
        ("Dielňa / majster", e(p.get("B6", "")) if p.get("B6") else ""),
        ("Miesto vzniku", e(p.get("B7", "")) if p.get("B7") else ""),
    ])))
    if p.get("C1") or p.get("C3"):
        sections.append(("Značka na dne", dl([
            ("Značka", e(strip_code(p.get("C1"))) if p.get("C1") not in ("áno",) else ""),
            ("Prepis", f'<q>{e(p["C3"])}</q>' if p.get("C3") else ""),
            ("Druh", e(p.get("C2", "")) if p.get("C2") else ""),
            ("Farba", e(p.get("C4", "")) if p.get("C4") else ""),
            ("Umiestnenie", e(p.get("C5", "")) if p.get("C5") else ""),
            ("Výklad", with_certainty(p.get("C7"), p.get("C8"))),
            ("Kód v registri", e(p.get("C6", "")) if p.get("C6") else ""),
        ])))
    if p.get("D1") or p.get("D2") or p.get("D3") or p.get("D4"):
        sections.append(("Autorstvo", dl([
            ("Signatúra", f'<q>{e(p["D1"])}</q>' if p.get("D1") else ""),
            ("Maliar / maliarka", with_certainty(p.get("D2"), p.get("D5"))),
            ("Návrh vzoru", e(p.get("D3", "")) if p.get("D3") else ""),
            ("Točiar / modelér", e(p.get("D4", "")) if p.get("D4") else ""),
        ])))
    sections.append(("Tvar a dekor", dl([
        ("Kategória", facet_link(rel, "kategoria", p["A3"]) if p.get("A3") else ""),
        ("Tvar", (facet_link(rel, "tvar", p["E2"]) + (f", {e(p['E3'])}" if p.get("E3") else "")) if p.get("E2") else ""),
        ("Tvarovanie", e(p.get("E4", "")) if p.get("E4") else ""),
        ("Funkcia", e(p.get("E5", "")) if p.get("E5") else ""),
        ("Dekor", facet_link(rel, "dekor", p["F1"]) if p.get("F1") else ""),
        ("Kompozícia", e(p.get("F2", "")) if p.get("F2") else ""),
        ("Motívy", ", ".join(facet_link(rel, "tag", m) for m in split_list(p.get("F3")))),
        ("Nápis", f'<q>{e(p["F4"])}</q>' if p.get("F4") else ""),
        ("Letopočet na kuse", e(p.get("F5", "")) if p.get("F5") else ""),
        ("Číslo vzoru", e(p.get("F6", "")) if p.get("F6") else ""),
        ("Kvalita maľby", e(strip_code(p.get("F7")))),
        ("Súbor", f'{e(p["A4"])} ({e(p.get("A5", "?"))} časti)' if p.get("A4") else ""),
    ])))
    sections.append(("Farby a technika", dl([
        ("Podklad", e(p.get("G1", "")) if p.get("G1") else ""),
        ("Farby", ", ".join(e(x) for x in split_list(p.get("G2")))),
        ("Prevažujúca farba", e(p.get("G3", "")) if p.get("G3") else ""),
        ("Technika", e(p.get("G4", "")) if p.get("G4") else ""),
        ("Črep", e(p.get("G5", "")) if p.get("G5") else ""),
        ("Glazúra", e(p.get("G6", "")) if p.get("G6") else ""),
    ])))
    sections.append(("Rozmery", dl([
        ("Výška", cm(p.get("H1"))),
        ("Výška bez viečka", cm(p.get("H2"))),
        ("Priemer max.", cm(p.get("H3"))),
        ("Priemer ústia", cm(p.get("H4"))),
        ("Priemer dna", cm(p.get("H5"))),
        ("Šírka s uchom", cm(p.get("H6"))),
        ("Dĺžka × šírka", cm(p.get("H7"))),
        ("Hmotnosť", f'{e(p["H8"])} g' if p.get("H8") else ""),
        ("Objem", f'{e(p["H9"])} ml' if p.get("H9") else ""),
    ])))
    damages = ", ".join(e(dmg.get(c, c)) for c in split_list(str(p.get("I2", "")).replace(",", ";")))
    sections.append(("Stav", dl([
        ("Celkový stav", e(strip_code(p.get("I1")))),
        ("Poškodenia", damages),
        ("Opis", e(p.get("I3", "")) if p.get("I3") else ""),
        ("Výrobné vady", e(p.get("I4", "")) if p.get("I4") else ""),
    ])))
    if p.get("K1") or p.get("K6") or p.get("K8"):
        sections.append(("Príbeh kusu", dl([
            ("Ako sa dostal do zbierky", e(p.get("K1", "")) + (f" ({e(p['K3'])})" if p.get("K3") else "") if p.get("K1") else ""),
            ("Príbeh", e(p.get("K6", "")) if p.get("K6") else ""),
            ("Výstavy a publikácie", e(p.get("K8", "")) if p.get("K8") else ""),
        ])))

    sec_html = "".join(f'<section class="facts"><h2>{e(h)}</h2>{body}</section>' for h, body in sections if body)
    tags = "".join(f'<a class="tag" href="{rel}zbierka/{qs("tag", t)}">{e(t)}</a>' for t in split_list(p.get("M")))
    rarity = p.get("J7")
    badges = f'<span class="badge r{e(rarity)}" title="trieda vzácnosti v zbierke (A najvyššia)">trieda {e(rarity)}</span>' if rarity else ""
    expert = f'<section class="expert"><h2>Odborný popis</h2><p>{e(p["N2"])}</p></section>' if p.get("N2") else ""

    others = [x for x in data["pieces"] if x is not p]
    idx = data["pieces"].index(p)
    prev_p = data["pieces"][idx - 1] if idx > 0 else None
    next_p = data["pieces"][idx + 1] if idx + 1 < len(data["pieces"]) else None
    pager = '<nav class="pager">' + (
        f'<a href="{rel}kus/{e(prev_p["slug"])}/">← {e(prev_p["A1"])}</a>' if prev_p else "<span></span>"
    ) + f'<a href="{rel}zbierka/">celá zbierka</a>' + (
        f'<a href="{rel}kus/{e(next_p["slug"])}/">{e(next_p["A1"])} →</a>' if next_p else "<span></span>"
    ) + "</nav>"

    body = f"""<article class="piece">
<p class="crumbs"><a href="{rel}zbierka/">Zbierka</a> / {e(p['A1'])}</p>
<div class="piece-grid">
  <div class="gallery">{gallery}</div>
  <div class="info">
    <p class="num">{e(p['A1'])} {badges}</p>
    <h1>{e(p.get('A2', ''))}</h1>
    {f'<p class="lead">{e(p["N1"])}</p>' if p.get('N1') else ''}
    {f'<div class="tags">{tags}</div>' if tags else ''}
    {expert}
    {sec_html}
  </div>
</div>
{pager}
</article>
<dialog id="lightbox"><img alt=""><button type="button" aria-label="Zavrieť">×</button></dialog>
<script src="{rel}static/piece.js" defer></script>"""
    return page(p.get("A2") or p["A1"], body, rel, "zbierka/", p.get("N1", ""))


# ---------------------------------------------------------------- list pages

def gallery_page(data):
    rel = "../"
    pieces = data["pieces"]
    index = [{
        "s": p["slug"], "n": p["A1"], "t": p.get("A2", ""),
        "d": p.get("N1", ""),
        "img": p["photos"][0]["thumb"] if p.get("photos") else "",
        "w": p["photos"][0]["w"] if p.get("photos") else 0,
        "h": p["photos"][0]["h"] if p.get("photos") else 0,
        "obdobie": p.get("B1", ""), "obdobieL": strip_code(p.get("B1", "")),
        "dekor": p.get("F1", ""), "tvar": p.get("E2", ""), "vyrobca": p.get("B5", ""),
        "kategoria": p.get("A3", ""), "trieda": p.get("J7", ""),
        "tags": split_list(p.get("M")) + split_list(p.get("F3")),
        "x": " ".join(str(p.get(k, "")) for k in ("C3", "D1", "D2", "F4", "F5", "G2", "B2")),
    } for p in pieces]
    if pieces:
        cards = "\n".join(card(p, rel) for p in pieces)
        empty = '<p class="empty" hidden>Týmto filtrom nezodpovedá žiadny kus. <button type="button" id="reset2">Zrušiť filtre</button></p>'
    else:
        cards = ""
        empty = '<p class="empty">Zbierku práve fotografujeme a popisujeme. Prvé kusy pribudnú čoskoro.</p>'
    body = f"""<section class="intro narrow">
<h1>Zbierka</h1>
<p><span id="count">{len(pieces)} {plural(len(pieces))}</span> modranskej majoliky. Filtrujte podľa obdobia, dekoru či tvaru, alebo hľadajte podľa značky, maliara či nápisu.</p>
</section>
<form class="filters" id="filters" role="search" onsubmit="return false">
  <input type="search" id="q" placeholder="Hľadať (napr. LV, ruža, 1932)…" aria-label="Hľadať">
  <select id="f-obdobie" aria-label="Obdobie"><option value="">Obdobie</option></select>
  <select id="f-dekor" aria-label="Dekor"><option value="">Dekor</option></select>
  <select id="f-tvar" aria-label="Tvar"><option value="">Tvar</option></select>
  <select id="f-vyrobca" aria-label="Výrobca"><option value="">Výrobca</option></select>
  <select id="f-kategoria" aria-label="Kategória"><option value="">Kategória</option></select>
  <button type="button" id="reset">Zrušiť</button>
  <div id="tagbar" class="tagbar" hidden></div>
</form>
<div class="grid" id="grid">
{cards}
</div>
{empty}
<script id="data" type="application/json">{json.dumps(index, ensure_ascii=False).replace("</", "<\\/")}</script>
<script src="{rel}static/gallery.js" defer></script>"""
    return page("Zbierka", body, rel, "zbierka/")


def plural(n):
    return "kus" if n == 1 else "kusy" if 2 <= n <= 4 else "kusov"


def home_page(data):
    rel = ""
    pieces = data["pieces"]
    ranked = sorted(pieces, key=lambda p: (not p.get("photos"), {"A": 0, "B": 1, "C": 2, "D": 3}.get(p.get("J7"), 4), p["A1"]))
    featured = ranked[:6]
    feat_html = (
        f'<section class="featured"><h2>Vybrané kusy</h2><div class="grid">{"".join(card(p, rel) for p in featured)}</div>'
        f'<p class="more"><a class="btn" href="zbierka/">Celá zbierka ({len(pieces)} {plural(len(pieces))}) →</a></p></section>'
        if pieces else
        '<section class="featured"><p class="empty">Zbierku práve fotografujeme a popisujeme. Prvé kusy pribudnú čoskoro.</p></section>'
    )
    periods = {}
    for p in pieces:
        if p.get("B1"):
            periods[p["B1"]] = periods.get(p["B1"], 0) + 1
    per_html = "".join(
        f'<li><a href="zbierka/{qs("obdobie", k)}"><strong>{e(strip_code(k))}</strong><span>{v} {plural(v)}</span></a></li>'
        for k, v in sorted(periods.items())
    )
    body = f"""<section class="hero">
  <div class="hero-txt">
    <p class="eyebrow">Modra · od roku 1883</p>
    <h1>Biela glazúra, ručne maľovaná ruža, tulipán a klinček</h1>
    <p>Rodinná zbierka modranskej majoliky: džbány, taniere, misy a drobné plastiky z dielne, ktorá v Modre pracuje od roku 1883. Každý kus má vlastnú stránku s fotografiami, značkou na dne, datovaním a príbehom.</p>
    <p><a class="btn" href="zbierka/">Prezrieť zbierku</a> <a class="btn ghost" href="o-majolike/">Čo je modranská majolika</a></p>
  </div>
  <div class="hero-art" aria-hidden="true">{MOTIF}</div>
</section>
{feat_html}
{f'<section class="periods"><h2>Podľa obdobia</h2><ul>{per_html}</ul></section>' if per_html else ''}"""
    return page("", body, rel, "")


def text_page(title, md_path, rel, active):
    html = md_to_html(md_path.read_text(encoding="utf-8"))
    return page(title, f'<article class="prose narrow">{html}</article>', rel, active)


def md_to_html(md):
    """Tiny markdown subset: #/##/### headings, paragraphs, - lists, **bold**, *em*, [text](url), | tables |."""
    out, para, lst, tbl = [], [], [], []

    def inline(s):
        s = e(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
        s = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', s)
        return s

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>"); para.clear()
        if lst:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in lst) + "</ul>"); lst.clear()
        if tbl:
            rows = [[c.strip() for c in r.strip("|").split("|")] for r in tbl if not re.match(r"^\|[\s:|-]+\|$", r)]
            h, *b = rows
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in h) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in b) + "</tbody></table>")
            tbl.clear()

    for line in md.splitlines():
        s = line.rstrip()
        m = re.match(r"^(#{1,3})\s+(.*)", s)
        if m:
            flush(); n = len(m.group(1)); out.append(f"<h{n}>{inline(m.group(2))}</h{n}>"); continue
        if s.startswith("|"):
            if para or lst:
                t = tbl[:]; tbl.clear(); flush(); tbl.extend(t)
            tbl.append(s); continue
        if re.match(r"^[-*]\s+", s):
            if para or tbl:
                l = lst[:]; lst.clear(); flush(); lst.extend(l)
            lst.append(re.sub(r"^[-*]\s+", "", s)); continue
        if not s.strip():
            flush(); continue
        if lst or tbl:
            flush()
        para.append(s.strip())
    flush()
    return "\n".join(out)


# ---------------------------------------------------------------- main

def write(path: Path, html: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "pieces.json")
    ap.add_argument("--out", type=Path, default=ROOT / "_site")
    args = ap.parse_args()

    data = json.loads(args.data.read_text(encoding="utf-8")) if args.data.exists() else {"pieces": []}
    out = args.out
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "static", out / "static")
    if (ROOT / "photos").exists():
        shutil.copytree(ROOT / "photos", out / "photos")

    write(out / "index.html", home_page(data))
    write(out / "zbierka" / "index.html", gallery_page(data))
    for p in data["pieces"]:
        write(out / "kus" / p["slug"] / "index.html", piece_page(p, data))
    write(out / "o-majolike" / "index.html", text_page("O modranskej majolike", ROOT / "content" / "o-majolike.md", "../", "o-majolike/"))
    write(out / "o-zbierke" / "index.html", text_page("O zbierke", ROOT / "content" / "o-zbierke.md", "../", "o-zbierke/"))
    write(out / "404.html", page("Stránka nenájdená", '<section class="narrow prose"><h1>Stránka nenájdená</h1><p><a href="/majolika/">Späť na úvod</a></p></section>', "/majolika/"))
    (out / ".nojekyll").write_text("")
    print(f"built {len(data['pieces'])} piece pages into {out}")


if __name__ == "__main__":
    main()
