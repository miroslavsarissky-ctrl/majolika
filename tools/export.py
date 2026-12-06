#!/usr/bin/env python3
"""Export the public part of the catalogue spreadsheet for the website.

Reads the catalogue workbook (sheet "Katalóg", one row per piece, field codes in
row 1) and an optional folder of photos named like MJ-0001_05_dno.jpg, and writes

  data/pieces.json          only the fields that are safe to publish
  photos/<slug>/<file>.jpg  web-sized copies, EXIF (incl. GPS) removed

Only rows whose field A8 "Zverejniť na webe" is "áno" or "len foto" are exported.
Internal fields (location, prices, value estimate, names of sellers and previous
owners, private notes) are never written, so the public repository never holds them.

Usage:
  python tools/export.py path/to/majolika-katalog.xlsx [--photos DIR] [--include-example]
"""
import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

import openpyxl
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent

# Field codes that may appear on the website. Anything not listed is dropped.
PUBLIC_FIELDS = [
    "A1", "A2", "A3", "A4", "A5",
    "B1", "B2", "B3", "B4", "B5", "B6", "B7",
    "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8",
    "D1", "D2", "D3", "D4", "D5",
    "E2", "E3", "E4", "E5",
    "F1", "F2", "F3", "F4", "F5", "F6", "F7",
    "G1", "G2", "G3", "G4", "G5", "G6",
    "H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8", "H9",
    "I1", "I2", "I3", "I4",
    "J7",
    "K1", "K3", "K6", "K8", "K9",
    "M", "N1", "N2",
]
# In "len foto" mode only these are kept.
PHOTO_ONLY_FIELDS = ["A1", "A2", "A3", "B1", "E2", "F1", "M", "N1"]

PHOTO_RE = re.compile(r"^(MJ-\d{4}(?:[-_/]\d{2})?)_(\d{2})(?:-(\d+))?(?:_[^.]*)?\.(jpe?g|png|webp|tif?f)$", re.I)
SKIP_SHOTS = {"00"}  # 00 = the paper ticket with the number
SHOT_LABELS = {
    "01": "predok", "02": "zadná strana", "03": "bok s uchom", "04": "pohľad zhora",
    "05": "dno", "06": "značka", "07": "detail dekoru", "08": "poškodenie", "09": "s mierkou",
}
FULL_PX = 1600
THUMB_PX = 600


def slugify(num: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", num).strip("-")


def clean(v):
    if v is None:
        return None
    if isinstance(v, (datetime, date)):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, str):
        v = v.strip()
        if not v or v.startswith("="):
            return None
    return v


def rarity_class(row):
    pts = [row.get(k) for k in ("J1", "J2", "J3", "J4", "J5", "J6")]
    pts = [p for p in pts if isinstance(p, (int, float))]
    if not pts:
        return None
    s = sum(pts)
    return "A" if s >= 14 else "B" if s >= 10 else "C" if s >= 6 else "D"


def read_rows(xlsx: Path):
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    damage = {}
    if "Slovníky" in wb.sheetnames:
        sl = wb["Slovníky"]
        heads = [c.value for c in sl[1]]
        if "Poskodenia" in heads:
            col = heads.index("Poskodenia")
            for r in sl.iter_rows(min_row=2, values_only=True):
                v = r[col]
                if isinstance(v, str) and " " in v:
                    code, text = v.split(" ", 1)
                    damage[code.strip()] = text.strip()
    ws = wb["Katalóg"]
    codes = [c.value for c in ws[1]]
    labels = {codes[i]: c.value for i, c in enumerate(ws[2]) if codes[i]}
    rows = []
    for r in ws.iter_rows(min_row=3, values_only=True):
        row = {codes[i]: clean(v) for i, v in enumerate(r) if i < len(codes) and codes[i]}
        if row.get("A1"):
            rows.append(row)
    return rows, labels, damage


def find_photos(photo_dir: Path):
    found = {}
    if not photo_dir:
        return found
    for p in sorted(photo_dir.rglob("*")):
        m = PHOTO_RE.match(p.name)
        if not m:
            continue
        found.setdefault(slugify(m.group(1)), []).append((m.group(2), int(m.group(3) or 1), p))
    return found


def save_photo(src: Path, dest_dir: Path, stem: str):
    dest_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        full = im.copy()
        full.thumbnail((FULL_PX, FULL_PX))
        full.save(dest_dir / f"{stem}.jpg", "JPEG", quality=84, optimize=True, progressive=True)
        thumb = im.copy()
        thumb.thumbnail((THUMB_PX, THUMB_PX))
        thumb.save(dest_dir / f"{stem}-s.jpg", "JPEG", quality=80, optimize=True, progressive=True)
        return full.size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx", type=Path)
    ap.add_argument("--photos", type=Path, help="folder with photos named MJ-0001_05_dno.jpg")
    ap.add_argument("--include-example", action="store_true", help="also export the PRÍKLAD row (local preview only)")
    args = ap.parse_args()

    rows, labels, damage = read_rows(args.xlsx)
    photos = find_photos(args.photos)
    out_photos = ROOT / "photos"
    pieces = []
    for row in rows:
        num = str(row["A1"])
        if num.upper() == "PRÍKLAD" and not args.include_example:
            continue
        publish = (row.get("A8") or "").lower()
        if publish not in ("áno", "len foto") and not (num.upper() == "PRÍKLAD" and args.include_example):
            continue
        row["J7"] = row.get("J7") or rarity_class(row)
        keep = PHOTO_ONLY_FIELDS if publish == "len foto" else PUBLIC_FIELDS
        piece = {k: row[k] for k in keep if row.get(k) not in (None, "")}
        slug = slugify(num)
        piece["slug"] = slug
        shots = sorted(photos.get(slug, []), key=lambda t: (t[0] != "01", t[0], t[1]))
        piece["photos"] = []
        for shot, idx, path in shots:
            if shot in SKIP_SHOTS:
                continue
            stem = f"{slug}_{shot}" + (f"-{idx}" if idx > 1 else "")
            w, h = save_photo(path, out_photos / slug, stem)
            piece["photos"].append({
                "src": f"photos/{slug}/{stem}.jpg",
                "thumb": f"photos/{slug}/{stem}-s.jpg",
                "w": w, "h": h,
                "label": SHOT_LABELS.get(shot, ""),
            })
        pieces.append(piece)

    pieces.sort(key=lambda p: p["A1"])
    (ROOT / "data").mkdir(exist_ok=True)
    out = {"labels": {k: labels.get(k) for k in PUBLIC_FIELDS}, "damage_codes": damage, "pieces": pieces}
    (ROOT / "data" / "pieces.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    n_ph = sum(len(p["photos"]) for p in pieces)
    print(f"exported {len(pieces)} pieces, {n_ph} photos (skipped {len(rows) - len(pieces)} rows)")


if __name__ == "__main__":
    sys.exit(main())
