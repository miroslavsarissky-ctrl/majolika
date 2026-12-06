# Modranská majolika – rodinná zbierka

Static website for a family collection of majolica from Modra, Slovakia. It is generated from the catalogue spreadsheet and published with GitHub Pages.

## How it works

1. **Export** (run locally, not in the repo): `tools/export.py` reads the catalogue workbook and the photo folder and writes
   - `data/pieces.json` – only pieces marked *Zverejniť na webe = áno* (or *len foto*), and only public fields. Location, prices, value estimates, sellers' and previous owners' names and notes are never exported.
   - `photos/<id>/…jpg` – web-sized copies (1600 px + 600 px thumbnails) with EXIF/GPS removed. The shot `00` (number ticket) is skipped.
2. **Build** (runs on GitHub Actions on every push to `main`): `tools/build.py` turns `data/pieces.json` and `content/*.md` into `_site/` – home, filterable gallery, one page per piece, and text pages.

The spreadsheet itself is never committed (`*.xlsx` is ignored).

```sh
pip install -r requirements.txt
python tools/export.py path/to/majolika-katalog.xlsx --photos path/to/photos
python tools/build.py
python -m http.server -d _site 8000   # preview at http://localhost:8000
```

Photo file names follow the catalogue standard: `MJ-0001_01.jpg` (front), `_02` back, `_03` side, `_04` top, `_05` bottom, `_06` mark (`_06-2` for a second mark), `_07` decor detail, `_08` damage, `_09` with scale. Anything after a second underscore is ignored (`MJ-0001_05_dno.jpg`).

## Photo processing

`tools/process_photos.py RAW OUT` prepares raw photos (already named `MJ-0001_01.jpg`…): white balance from the neutral background, gentle levels, and for shots 01–04 a background cut-out (BiRefNet via rembg, free, local) centred on the site's glaze colour with a soft shadow. Originals are never changed. Needs `pip install "rembg[cpu]" pillow pillow-heif numpy`.

## Pages

- `/` úvod, `/zbierka/` gallery with filters (period, decor, shape, maker, category, tag, full-text search; filters are kept in the URL so they can be shared), `/kus/MJ-0001/` piece pages, `/o-majolike/` and `/o-zbierke/` text pages (edit in `content/`).
