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

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ornament import plate, TULIP_MARK, DECOR_SCHEME  # noqa: E402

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


ERAS = [
    # key, name, years, period codes, plate scheme
    ("habanske", "Habánske korene", "16. – 19. storočie", ("P0", "P1"), "habansky"),
    ("micka", "Mičkova dielňa", "1883 – 1911", ("P2",), "vlnka"),
    ("skm", "Slovenská keramika", "1912 – 1951", ("P3",), "holicsky"),
    ("slm", "Slovenská ľudová majolika", "1952 – 2015", ("P4", "P5"), "pestry"),
    ("sucasnost", "Súčasnosť", "od 2016", ("P6",), "modry"),
]
DECORS = [("pestrý", "Pestrý"), ("habánsky", "Habánsky"), ("zelený", "Zelený"), ("modrý", "Modrý")]
RANK = {"A": 0, "B": 1, "C": 2, "D": 3}


def era_of(p):
    code = str(p.get("B1") or "").split(" ")[0]
    for key, _n, _y, codes, _s in ERAS:
        if any(code.startswith(c) for c in codes):
            return key
    return ""


def scheme_of(p):
    return DECOR_SCHEME.get(str(p.get("F1") or ""), "pestry")


def ranked(pieces):
    return sorted(pieces, key=lambda p: (not p.get("photos"), RANK.get(p.get("J7"), 4), p["A1"]))


def photo_for(p, prefer=("04", "01")):
    """Pick the best photo of a piece: e.g. the top view for round frames."""
    phs = p.get("photos") or []
    for shot in prefer:
        for ph in phs:
            if f"_{shot}" in ph["src"].rsplit("/", 1)[-1]:
                return ph
    return phs[0] if phs else None


def img(ph, rel, alt, cls="", size="thumb", lazy=True):
    return (f'<img src="{rel}{e(ph[size])}" alt="{e(alt)}"{f' class="{cls}"' if cls else ""}'
            f'{" loading=\"lazy\"" if lazy else ""} width="{ph["w"]}" height="{ph["h"]}">')


def page(title, body, rel, active="", desc="", head_band=None):
    nav = [("zbierka/", "Zbierka"), ("o-majolike/", "O majolike"), ("o-zbierke/", "O zbierke")]
    links = "".join(
        f'<a href="{rel}{href}" class="nav-link{" is-active" if href == active else ""}"'
        f'{" aria-current=\"page\"" if href == active else ""}>{e(lbl)}</a>' for href, lbl in nav
    )
    flinks = "".join(f'<a href="{rel}{href}" class="footer-link">{e(lbl)}</a>' for href, lbl in [("", "Úvod")] + nav)
    full_title = f"{title} · {SITE_TITLE}" if title else f"{SITE_TITLE} · {SITE_SUB}"
    band = ""
    if head_band:
        h1, sub = head_band
        band = (f'<section class="page-head"><div class="container"><h1 class="page-title">{e(h1)}</h1>'
                f'{f"<p class=\"page-sub\">{sub}</p>" if sub else ""}</div></section>')
    return f"""<!DOCTYPE html>
<html lang="sk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc or 'Súkromná zbierka modranskej majoliky: katalóg kusov s fotografiami, datovaním, značkami a príbehmi.')}">
<link rel="icon" href="{rel}static/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{rel}static/fonts/tinos-700-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{rel}static/fonts.css">
<link rel="stylesheet" href="{rel}static/style.css">
</head>
<body>
<header class="site-header">
  <div class="header-inner">
    <a href="{rel}" class="brand" aria-label="{SITE_TITLE}, úvod">{TULIP_MARK}<span class="brand-wordmark">{SITE_TITLE}</span></a>
    <nav class="site-nav" aria-label="Hlavná navigácia">{links}</nav>
  </div>
</header>
<main id="top">
{band}
{body}
</main>
<footer class="site-footer glaze-band">
  <div class="vlnka-band" aria-hidden="true">
    <svg class="vlnka-svg" viewBox="0 0 1440 76" preserveAspectRatio="none"><path class="vlnka-path" d="M 0 38 C 45 8, 135 68, 180 38 C 225 8, 315 68, 360 38 C 405 8, 495 68, 540 38 C 585 8, 675 68, 720 38 C 765 8, 855 68, 900 38 C 945 8, 1035 68, 1080 38 C 1125 8, 1215 68, 1260 38 C 1305 8, 1395 68, 1440 38"/></svg>
  </div>
  <div class="container">
    <div class="footer-columns">
      <p class="footer-statement">Súkromná zbierka niekoľkých stoviek kusov modranskej majoliky. Fotografie a texty, prosíme, nepoužívajte bez súhlasu.</p>
      <nav class="footer-nav" aria-label="Pätička">{flinks}</nav>
      <p class="footer-note">Spoznali ste značku alebo maliara? Opravy a doplnenia radi privítame.</p>
    </div>
  </div>
  <div class="rim-stripe" aria-hidden="true"><span class="rim-cobalt"></span><span class="rim-yellow"></span><span class="rim-green"></span><span class="rim-clay"></span></div>
  <div class="copyright-band"><p>© 2026 {SITE_TITLE} · {SITE_SUB}</p></div>
</footer>
<script src="{rel}static/site.js" defer></script>
</body>
</html>
"""


def placeholder(p=None, scheme=None):
    sch = scheme or (scheme_of(p) if p else "neutral")
    return f'<div class="ph">{plate(sch, 400)}<span>foto pripravujeme</span></div>'


def card(p, rel, cls="piece-card"):
    ph = p["photos"][0] if p.get("photos") else None
    pic = img(ph, rel, p.get("A2", "")) if ph else placeholder(p)
    period = strip_code(p.get("B1")).split(" (")[0]
    return f"""<a class="{cls}" href="{rel}kus/{e(p['slug'])}/">
  <div class="piece-panel">{pic}</div>
  <div class="piece-meta"><div class="piece-num">{e(p['A1'])}</div><div class="piece-name">{e(p.get('A2', ''))}</div><div class="piece-period">{e(period)}</div></div>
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
        gallery = f'<figure class="main">{placeholder(p)}</figure>'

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

    body = f"""<section class="glaze-band piece-band"><div class="container"><article class="piece">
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
</article></div></section>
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
        "kategoria": p.get("A3", ""), "trieda": p.get("J7", ""), "era": era_of(p),
        "tags": split_list(p.get("M")) + split_list(p.get("F3")),
        "x": " ".join(str(p.get(k, "")) for k in ("C3", "D1", "D2", "F4", "F5", "G2", "B2")),
    } for p in pieces]
    if pieces:
        cards = "\n".join(card(p, rel) for p in pieces)
        empty = '<p class="empty" hidden>Týmto filtrom nezodpovedá žiadny kus. <button type="button" id="reset2">Zrušiť filtre</button></p>'
    else:
        cards = ""
        empty = '<p class="empty">Zbierku práve fotografujeme a popisujeme. Prvé kusy pribudnú čoskoro.</p>'
    sub = (f'<span id="count">{len(pieces)} {plural(len(pieces))}</span> modranskej majoliky. '
           'Filtrujte podľa obdobia, dekoru či tvaru, alebo hľadajte podľa značky, maliara či nápisu.')
    eras = "".join(f'<option value="{k}">{e(n)} ({e(y)})</option>' for k, n, y, _c, _s in ERAS)
    body = f"""<section class="glaze-band gallery-band"><div class="container">
<form class="filters" id="filters" role="search" onsubmit="return false">
  <input type="search" id="q" placeholder="Hľadať (napr. LV, ruža, 1932)…" aria-label="Hľadať">
  <select id="f-era" aria-label="Éra"><option value="">Éra</option>{eras}</select>
  <select id="f-obdobie" aria-label="Obdobie"><option value="">Obdobie</option></select>
  <select id="f-dekor" aria-label="Dekor"><option value="">Dekor</option></select>
  <select id="f-tvar" aria-label="Tvar"><option value="">Tvar</option></select>
  <select id="f-vyrobca" aria-label="Výrobca"><option value="">Výrobca</option></select>
  <select id="f-kategoria" aria-label="Kategória"><option value="">Kategória</option></select>
  <button type="button" id="reset">Zrušiť</button>
  <div id="tagbar" class="tagbar" hidden></div>
</form>
<div class="gallery-grid" id="grid">
{cards}
</div>
{empty}
</div></section>
<script id="data" type="application/json">{json.dumps(index, ensure_ascii=False).replace("</", "<\\/")}</script>
<script src="{rel}static/gallery.js" defer></script>"""
    return page("Zbierka", body, rel, "zbierka/", head_band=("Zbierka", sub))


def plural(n):
    return "kus" if n == 1 else "kusy" if 2 <= n <= 4 else "kusov"


def home_page(data):
    rel = ""
    pieces = data["pieces"]
    order = ranked(pieces)
    with_photo = [p for p in order if p.get("photos")]

    # hero plate: best piece seen from above, else a painted plate
    if with_photo:
        hp = with_photo[0]
        ph = photo_for(hp)
        hero_img = f'<a href="kus/{e(hp["slug"])}/" class="hero-plate-link" tabindex="-1" aria-hidden="true">{img(ph, rel, hp.get("A2", ""), size="src", lazy=False)}</a><div class="hero-shade"></div>'
    else:
        hero_img = plate("hero", 800, centre=False, sprays=12)
    orbit = ""
    for i, p in enumerate(with_photo[1:7]):
        orbit += f'<div class="orbit-piece orbit-{i + 1}">{img(photo_for(p), rel, "")}</div>'
    if not orbit:
        orbit = "".join(f'<div class="orbit-piece orbit-{i + 1}">{plate(s, 112, sprays=6)}</div>'
                        for i, s in enumerate(["pestry", "modry", "habansky", "holicsky", "zeleny", "vlnka"]))

    # featured
    if pieces:
        feat = "".join(card(p, rel) for p in order[:4])
        featured = f"""<section id="vybrane-kusy" class="featured-band glaze-band" aria-labelledby="vybrane-heading">
  <div class="container">
    <div class="featured-header"><h2 id="vybrane-heading" class="section-heading">Vybrané kusy</h2>
      <a href="zbierka/" class="featured-all-link">Pozrieť celú zbierku ({len(pieces)} {plural(len(pieces))}) →</a></div>
    <div class="featured-grid" id="featuredGrid">{feat}</div>
  </div>
</section>"""
    else:
        featured = """<section id="vybrane-kusy" class="featured-band glaze-band is-empty">
  <div class="container"><h2 class="section-heading">Vybrané kusy</h2>
  <p class="empty">Zbierku práve fotografujeme a popisujeme. Prvé kusy pribudnú čoskoro.</p></div>
</section>"""

    # periods
    cards = ""
    for key, name, years, _codes, scheme in ERAS:
        members = [p for p in order if era_of(p) == key]
        withp = [p for p in members if p.get("photos")]
        disc = img(photo_for(withp[0]), rel, name) if withp else plate(scheme, 374)
        count = f'<span class="period-count">{len(members)} {plural(len(members))}</span>' if members else ""
        cards += f"""<a href="zbierka/?era={key}" class="period-card">
  <div class="period-disc"><div class="period-disc-rotator">{disc}</div></div>
  <div class="period-label"><span class="period-name{" is-accent" if key == "skm" else ""}">{e(name)}</span><span class="period-years">{e(years)}</span>{count}</div>
</a>"""

    # decors
    decors = ""
    for val, label in DECORS:
        members = [p for p in order if p.get("F1") == val and p.get("photos")]
        sw = img(photo_for(members[0], ("07", "04", "01")), rel, label) if members else plate(DECOR_SCHEME[val], 165, sprays=6)
        decors += f'<a href="zbierka/{qs("dekor", val)}" class="decor-item"><div class="decor-swatch">{sw}</div><span class="decor-name">{e(label)}</span></a>'

    body = f"""<section class="hero" aria-label="Úvod">
  <div class="hero-inner">
    <div class="hero-stage">
      <div class="hero-plate-frame">{hero_img}</div>
      <div class="hero-title-wrap"><h1 class="hero-title">Modranská majolika</h1></div>
      <div class="orbit-layer" id="orbitLayer" aria-hidden="true">{orbit}</div>
    </div>
    <div class="hero-copy-block">
      <p class="hero-intro">Súkromná zbierka niekoľkých stoviek kusov<br>modranskej majoliky</p>
      <div class="hero-actions">
        <a href="zbierka/" class="btn btn-primary">Prezrieť zbierku</a>
        <a href="o-majolike/" class="btn btn-outline">Čo je modranská majolika</a>
      </div>
    </div>
  </div>
</section>
{featured}
<section id="cesta-casom" class="timeline-band" aria-labelledby="cesta-heading">
  <div class="container"><h2 id="cesta-heading" class="section-heading timeline-heading">Cesta časom</h2></div>
  <div class="timeline-strip-wrap" id="timelineStrip" tabindex="0" role="region" aria-label="Obdobia modranskej majoliky">
    <div class="timeline-strip">{cards}</div>
  </div>
</section>
<section id="podla-dekoru" class="decor-band glaze-band" aria-labelledby="dekor-heading">
  <div class="container">
    <h2 id="dekor-heading" class="section-heading decor-heading">Podľa dekoru</h2>
    <div class="decor-row">{decors}</div>
  </div>
</section>"""
    return page("", body, rel, "")


def text_page(title, md_path, rel, active):
    html = md_to_html(md_path.read_text(encoding="utf-8"))
    html = re.sub(r"^<h1>.*?</h1>\n?", "", html)
    return page(title, f'<section class="glaze-band prose-band"><div class="container"><article class="prose">{html}</article></div></section>',
                rel, active, head_band=(title, ""))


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
    if (ROOT / "pages").exists():  # standalone pages, e.g. the photo guide at /fotenie/
        shutil.copytree(ROOT / "pages", out, dirs_exist_ok=True)
    if (ROOT / "photos").exists():
        shutil.copytree(ROOT / "photos", out / "photos")

    write(out / "index.html", home_page(data))
    write(out / "zbierka" / "index.html", gallery_page(data))
    for p in data["pieces"]:
        write(out / "kus" / p["slug"] / "index.html", piece_page(p, data))
    write(out / "o-majolike" / "index.html", text_page("O modranskej majolike", ROOT / "content" / "o-majolike.md", "../", "o-majolike/"))
    write(out / "o-zbierke" / "index.html", text_page("O zbierke", ROOT / "content" / "o-zbierke.md", "../", "o-zbierke/"))
    write(out / "404.html", page("Stránka nenájdená", '<section class="glaze-band prose-band"><div class="container prose"><p><a href="/majolika/">Späť na úvod</a></p></div></section>', "/majolika/", head_band=("Stránka nenájdená", "")))
    (out / ".nojekyll").write_text("")
    print(f"built {len(data['pieces'])} piece pages into {out}")


if __name__ == "__main__":
    main()
