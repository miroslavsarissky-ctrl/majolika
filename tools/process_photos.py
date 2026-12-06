#!/usr/bin/env python3
"""Prepare raw collection photos for the catalogue and the website.

Input: a folder of photos already named by the catalogue standard
(MJ-0001_01.jpg, MJ-0001_05.jpg, …). Originals are never changed.
Output: a folder with the processed versions under the same names, ready for
tools/export.py --photos.

What happens to each photo:
  * EXIF orientation applied, GPS and other metadata dropped
  * colour: white balance taken from the background around the piece (assumed
    neutral: white paper or a grey card), then a gentle levels stretch.
    No saturation boost: colours must stay true (karmín vs. red matters for dating).
  * shots 01–04 (front, back, side, top): background removed with BiRefNet
    (free, runs locally), piece centred on the site's glaze colour with a soft
    shadow, square, same margin for every piece
  * other shots (bottom, mark, decor detail, damage, scale): colour only, no cut-out

Needs: pip install "rembg[cpu]" pillow pillow-heif numpy   (model ~1 GB, downloaded once)

Usage: python tools/process_photos.py RAW_DIR OUT_DIR [--model birefnet-general] [--no-cutout]
"""
import argparse
import gc
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

try:  # iPhone photos are HEIC by default
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

GLAZE = (247, 241, 227)
SHADOW = (170, 155, 130)
CUTOUT_SHOTS = {"01", "02", "03", "04"}
NAME_RE = re.compile(r"^(MJ-\d{4}(?:-\d{2})?)_(\d{2})(-\d+)?", re.I)
MAX_PX = 2400


def white_balance(im: Image.Image, mask=None) -> Image.Image:
    """Scale channels so the background (or the image border) is neutral grey/white."""
    a = np.asarray(im).astype(np.float32)
    if mask is not None:
        bg = a[np.asarray(mask) < 20]
    else:
        h, w = a.shape[:2]
        b = max(4, min(h, w) // 20)
        bg = np.concatenate([a[:b].reshape(-1, 3), a[-b:].reshape(-1, 3), a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)])
    if len(bg) < 100:
        return im
    ref = np.percentile(bg, 60, axis=0)
    if ref.min() < 60:          # dark or coloured background: don't trust it
        return im
    gain = ref.mean() / ref
    gain = np.clip(gain, 0.85, 1.18)  # gentle: never more than ~15 %
    a = np.clip(a * gain, 0, 255)
    # levels: put the 0.5th / 99.5th percentile at 4 / 251, no clipping of highlights on glaze
    lo, hi = np.percentile(a, 0.5), np.percentile(a, 99.5)
    if hi - lo > 40:
        a = np.clip((a - lo) * (247.0 / (hi - lo)) + 4, 0, 255)
    return Image.fromarray(a.astype(np.uint8))


def cutout(im: Image.Image, session) -> Image.Image:
    from rembg import remove
    return remove(im, session=session)


def compose(cut: Image.Image) -> Image.Image:
    alpha = cut.getchannel("A")
    bbox = alpha.point(lambda v: 255 if v > 20 else 0).getbbox()
    if not bbox:
        return cut.convert("RGB")
    cut = cut.crop(bbox)
    w, h = cut.size
    side = int(max(w, h) * 1.18)
    canvas = Image.new("RGB", (side, side), GLAZE)
    ox, oy = (side - w) // 2, (side - h) // 2
    # soft contact shadow under the piece
    sh = Image.new("L", (side, side), 0)
    eh = max(8, h // 12)
    ell = Image.new("L", (w, eh), 0)
    ImageDraw.Draw(ell).ellipse((0, 0, w - 1, eh - 1), fill=90)
    sh.paste(ell, (ox, oy + h - int(eh * 0.8)))
    sh = sh.filter(ImageFilter.GaussianBlur(side / 60))
    canvas.paste(SHADOW, (0, 0), sh)
    canvas.paste(cut, (ox, oy), cut.getchannel("A"))
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--model", default="birefnet-general", help="rembg model; isnet-general-use is ~15x faster, a bit rougher")
    ap.add_argument("--no-cutout", action="store_true")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    session = None
    files = sorted(p for p in args.raw.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".heic", ".webp"))
    for p in files:
        m = NAME_RE.match(p.name)
        if not m:
            print("skip (name):", p.name)
            continue
        shot = m.group(2)
        if shot == "00":
            continue
        with Image.open(p) as src:
            im = ImageOps.exif_transpose(src).convert("RGB")  # drops EXIF incl. GPS
        im.thumbnail((MAX_PX, MAX_PX))
        if shot in CUTOUT_SHOTS and not args.no_cutout:
            if session is None:
                import onnxruntime as ort
                from rembg import new_session
                opts = ort.SessionOptions()
                opts.enable_cpu_mem_arena = False   # otherwise memory grows by GBs per photo
                opts.enable_mem_pattern = False
                session = new_session(args.model, sess_opts=opts)
            cut = cutout(im, session)
            im = white_balance(im, cut.getchannel("A"))
            cut = Image.merge("RGBA", (*im.split(), cut.getchannel("A")))
            out = compose(cut)
        else:
            out = white_balance(im)
        dest = args.out / (p.stem + ".jpg")
        out.save(dest, "JPEG", quality=90, optimize=True, progressive=True)
        print("ok", dest.name, flush=True)
        del im, out
        gc.collect()


if __name__ == "__main__":
    main()
