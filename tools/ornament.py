"""Painted-plate SVG ornaments in the Modra majolika palette.

Used wherever the collection has no photograph yet (hero plate, period discs,
decor swatches, piece placeholders). Drawn from simple tapering shapes so the
plates read as brush-painted, not geometric.
"""
import math

GLAZE = "#f7f1e3"
COBALT = "#1e3f8c"
COBALT_D = "#142c66"
GREEN = "#3e7a45"
YELLOW = "#e0a526"
ORANGE = "#c8642a"
VIOLET = "#6b3f5e"
CARMINE = "#a8244a"
INK = "#22201c"
BROWN = "#6b4a2e"
CLAY = "#c9a27a"

SCHEMES = {
    # ground, rim, rim2, leaf, flower, flower2, centre, dot
    "hero":      (COBALT,  GLAZE,  YELLOW, GREEN,  YELLOW, ORANGE,  CARMINE, GLAZE),
    "pestry":    (GLAZE,   COBALT, YELLOW, GREEN,  CARMINE, YELLOW, COBALT,  ORANGE),
    "habansky":  (GLAZE,   COBALT, GREEN,  GREEN,  COBALT, YELLOW,  VIOLET,  YELLOW),
    "zeleny":    (GLAZE,   GREEN,  BROWN,  GREEN,  BROWN,  GREEN,   BROWN,   GREEN),
    "modry":     (GLAZE,   COBALT, COBALT, COBALT, COBALT, COBALT,  COBALT,  COBALT),
    "holicsky":  (GLAZE,   CARMINE, GREEN, GREEN,  CARMINE, VIOLET, CARMINE, YELLOW),
    "vlnka":     (GLAZE,   COBALT, YELLOW, GREEN,  COBALT, YELLOW,  COBALT,  COBALT),
    "neutral":   (GLAZE,   CLAY,   CLAY,   CLAY,   CLAY,   CLAY,    CLAY,    CLAY),
}

DECOR_SCHEME = {
    "pestrý": "pestry", "habánsky": "habansky", "zelený": "zeleny", "modrý": "modry",
    "holíčsky": "holicsky", "vlnka": "vlnka",
}


def _leaf(x, y, length, width, angle, fill):
    """A tapering leaf: round at the base, pointed at the tip."""
    a = math.radians(angle)
    tx, ty = x + length * math.cos(a), y + length * math.sin(a)
    nx, ny = -math.sin(a) * width, math.cos(a) * width
    mx, my = x + 0.45 * length * math.cos(a), y + 0.45 * length * math.sin(a)
    return (f'<path d="M{x:.1f} {y:.1f} Q{mx + nx:.1f} {my + ny:.1f} {tx:.1f} {ty:.1f} '
            f'Q{mx - nx:.1f} {my - ny:.1f} {x:.1f} {y:.1f}Z" fill="{fill}"/>')


def _tulip(cx, cy, s, c1, c2):
    return (f'<path d="M{cx} {cy + 6*s} C{cx - 9*s} {cy + 4*s} {cx - 11*s} {cy - 6*s} {cx - 7*s} {cy - 12*s} '
            f'C{cx - 4*s} {cy - 7*s} {cx - 2*s} {cy - 6*s} {cx} {cy - 14*s} C{cx + 2*s} {cy - 6*s} {cx + 4*s} {cy - 7*s} '
            f'{cx + 7*s} {cy - 12*s} C{cx + 11*s} {cy - 6*s} {cx + 9*s} {cy + 4*s} {cx} {cy + 6*s}Z" fill="{c1}"/>'
            f'<path d="M{cx} {cy + 3*s} C{cx - 3*s} {cy - 2*s} {cx - 2*s} {cy - 7*s} {cx} {cy - 10*s} '
            f'C{cx + 2*s} {cy - 7*s} {cx + 3*s} {cy - 2*s} {cx} {cy + 3*s}Z" fill="{c2}"/>')


def _rose(cx, cy, r, c1, c2, c3):
    petals = "".join(
        f'<ellipse cx="{cx}" cy="{cy - r * 0.55:.1f}" rx="{r * 0.38:.1f}" ry="{r * 0.55:.1f}" fill="{c1}" '
        f'transform="rotate({i * 45} {cx} {cy})"/>' for i in range(8))
    return (petals + f'<circle cx="{cx}" cy="{cy}" r="{r * 0.55:.1f}" fill="{c2}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.3:.1f}" fill="{c3}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.1:.1f}" fill="{GLAZE}"/>')


def plate(scheme="pestry", size=400, centre=True, sprays=8, label=None, wave=False):
    g, rim, rim2, leaf, fl, fl2, ctr, dot = SCHEMES.get(scheme, SCHEMES["pestry"])
    c = 200
    parts = [f'<circle cx="{c}" cy="{c}" r="199" fill="{g}"/>',
             f'<circle cx="{c}" cy="{c}" r="190" fill="none" stroke="{rim}" stroke-width="7"/>',
             f'<circle cx="{c}" cy="{c}" r="180" fill="none" stroke="{rim2}" stroke-width="2.5"/>']
    if wave or scheme == "vlnka":
        pts = []
        for i in range(0, 361, 3):
            a = math.radians(i)
            rr = 160 + 7 * math.sin(math.radians(i * 12))
            pts.append(f"{c + rr * math.cos(a):.1f},{c + rr * math.sin(a):.1f}")
        parts.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{rim}" stroke-width="4" stroke-linecap="round"/>')
        parts += [f'<circle cx="{c + 146 * math.cos(math.radians(i * 15 + 7.5)):.1f}" cy="{c + 146 * math.sin(math.radians(i * 15 + 7.5)):.1f}" r="4" fill="{dot}"/>' for i in range(24)]
        sprays = 0
    spray = []
    # one spray drawn pointing up from the rim, then rotated around the plate
    y0 = 172
    spray.append(f'<path d="M{c} {y0} Q{c + 6} {y0 - 30} {c} {y0 - 52}" fill="none" stroke="{leaf}" stroke-width="3" stroke-linecap="round"/>')
    spray.append(_leaf(c, y0 - 18, 34, 7, -150, leaf))
    spray.append(_leaf(c, y0 - 26, 34, 7, -30, leaf))
    spray.append(_tulip(c, y0 - 62, 1.25, fl, fl2))
    spray.append(f'<circle cx="{c - 22}" cy="{y0 - 58}" r="3.2" fill="{dot}"/><circle cx="{c + 22}" cy="{y0 - 58}" r="3.2" fill="{dot}"/>')
    s = "".join(spray)
    for i in range(sprays):
        parts.append(f'<g transform="rotate({i * 360 / sprays:.1f} {c} {c})"><g transform="translate(0 {105 - y0})">{s}</g></g>')
    if centre:
        parts.append(_rose(c, c, 44, fl, fl2 if fl2 != fl else g, ctr))
        for i in range(12):
            a = math.radians(i * 30 + 15)
            parts.append(f'<circle cx="{c + 66 * math.cos(a):.1f}" cy="{c + 66 * math.sin(a):.1f}" r="3.4" fill="{dot}"/>')
    aria = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    return (f'<svg class="plate-svg" viewBox="0 0 400 400" width="{size}" height="{size}" {aria} '
            f'xmlns="http://www.w3.org/2000/svg">{"".join(parts)}</svg>')


TULIP_MARK = """<svg class="brand-tulip" viewBox="0 0 46 60" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
<path d="M22.5 34C14 33 7.5 25.5 8 15.5C8.3 10.5 11.2 7.5 13.5 9.5C16.2 12 18.5 18.5 21 26" stroke="#a8244a" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M23.5 34C32 33 38.5 25.5 38 15.5C37.7 10.5 34.8 7.5 32.5 9.5C29.8 12 27.5 18.5 25 26" stroke="#a8244a" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M23 34C18.2 26 17.8 15 23 5.5C28.2 15 27.8 26 23 34Z" stroke="#a8244a" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M23 34.5V56.5" stroke="#a8244a" stroke-width="2.5" stroke-linecap="round"/>
<path d="M22.5 49C16.5 48.5 11.5 45 9.5 39.5C14.5 40 19.2 43.2 22.5 47.5" stroke="#a8244a" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M23.5 49C29.5 48.5 34.5 45 36.5 39.5C31.5 40 26.8 43.2 23.5 47.5" stroke="#a8244a" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""
