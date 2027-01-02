#!/usr/bin/env python3
"""Build PRYORS Windows hardware cursor (.cur) files from canonical specs.

Approved design: 1C (Osso Fofo) — Bone #E2DCD0 fill, Ink #0F0D0C rounded outline,
soft drop shadow. Writes uncompressed 32-bit BGRA .cur files (32x32 + 48x48)
to Content/Slate/Cursors/ for zero-latency UE 5.9 hardware cursors.
"""

from __future__ import annotations

import math
import os
import struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "Content" / "Slate" / "Cursors"

BONE = (226, 220, 208, 255)  # #E2DCD0
INK = (15, 13, 12, 255)      # #0F0D0C


def sample_cubic(p0, p1, p2, p3, steps=24):
    pts = []
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = (mt**3) * p0[0] + 3 * (mt**2) * t * p1[0] + 3 * mt * (t**2) * p2[0] + (t**3) * p3[0]
        y = (mt**3) * p0[1] + 3 * (mt**2) * t * p1[1] + 3 * mt * (t**2) * p2[1] + (t**3) * p3[1]
        pts.append((x, y))
    return pts


def default_polygon_32():
    """Exact cubic Bezier outline of approved 1C (Osso Fofo) in 32x32 space."""
    pts = [(5.4, 5.0)]
    pts += sample_cubic((5.4, 5.0), (6.4, 4.0), (8.0, 4.3), (9.4, 5.1))
    pts.append((20.8, 12.2))
    pts += sample_cubic((20.8, 12.2), (22.8, 13.5), (22.4, 16.2), (20.1, 17.0))
    pts += sample_cubic((20.1, 17.0), (16.6, 18.2), (14.4, 20.0), (12.0, 22.8))
    pts += sample_cubic((12.0, 22.8), (10.4, 24.6), (7.4, 24.0), (6.6, 21.6))
    pts.append((4.6, 8.2))
    pts += sample_cubic((4.6, 8.2), (4.4, 6.6), (4.7, 5.6), (5.4, 5.0))
    return pts


def hand_polygon_32():
    """Matching rounded Bone+Ink hand silhouette in 32x32 space."""
    pts = [(11.6, 4.2)]
    pts += sample_cubic((11.6, 4.2), (11.6, 2.9), (13.8, 2.9), (13.8, 4.2))
    pts.append((13.8, 11.4))
    pts += sample_cubic((13.8, 11.4), (14.6, 10.6), (16.4, 10.7), (16.8, 12.0))
    pts += sample_cubic((16.8, 12.0), (17.6, 11.3), (19.3, 11.5), (19.6, 12.8))
    pts += sample_cubic((19.6, 12.8), (20.4, 12.3), (22.0, 12.8), (22.0, 14.4))
    pts.append((22.0, 19.2))
    pts += sample_cubic((22.0, 19.2), (22.0, 23.0), (19.4, 25.4), (15.6, 25.4))
    pts.append((12.4, 25.4))
    pts += sample_cubic((12.4, 25.4), (9.8, 25.4), (8.0, 23.6), (7.0, 20.8))
    pts.append((5.2, 16.4))
    pts += sample_cubic((5.2, 16.4), (4.6, 14.9), (6.5, 13.7), (7.8, 14.8))
    pts.append((10.2, 17.0))
    pts.append((10.2, 11.4))
    pts.append((11.6, 11.4))
    return pts


def draw_thick_outline_poly(poly_32, size: int, stroke_32: float, shadow_alpha=128) -> Image.Image:
    ss = 8
    dim = size * ss
    scale = dim / 32.0
    pts = [(x * scale, y * scale) for x, y in poly_32]

    # Build solid shape + dilated ink outline via round joins
    shape = Image.new("RGBA", (dim, dim), (0, 0, 0, 0))
    d = ImageDraw.Draw(shape)
    stroke_px = max(2, int(round(stroke_32 * scale)))
    # Draw ink outline by stamping circles along polygon + thick line + fill
    d.polygon(pts, fill=INK)
    d.line(pts + [pts[0]], fill=INK, width=stroke_px, joint="curve")
    r = stroke_px / 2.0
    for x, y in pts:
        d.ellipse((x - r, y - r, x + r, y + r), fill=INK)

    # Drop shadow from outer silhouette
    alpha = shape.split()[3]
    shadow_layer = Image.new("RGBA", (dim, dim), (0, 0, 0, 0))
    shadow_fill = Image.new("RGBA", (dim, dim), (0, 0, 0, shadow_alpha))
    shadow_layer.paste(shadow_fill, (int(round(0.6 * scale)), int(round(1.4 * scale))), alpha)
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=1.25 * scale))

    # Inner Bone fill
    inner = Image.new("RGBA", (dim, dim), (0, 0, 0, 0))
    ImageDraw.Draw(inner).polygon(pts, fill=BONE)

    comp = Image.alpha_composite(shadow_layer, shape)
    comp = Image.alpha_composite(comp, inner)
    return comp.resize((size, size), Image.Resampling.LANCZOS)


def draw_beam(size: int) -> Image.Image:
    ss = 8
    dim = size * ss
    scale = dim / 32.0

    def draw_bars(color, width_32):
        layer = Image.new("RGBA", (dim, dim), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        w = max(2, int(round(width_32 * scale)))
        r = w / 2.0
        segs = [
            ((11.0, 5.5), (21.0, 5.5)),
            ((16.0, 5.5), (16.0, 26.5)),
            ((11.0, 26.5), (21.0, 26.5)),
        ]
        for (x1, y1), (x2, y2) in segs:
            p1 = (x1 * scale, y1 * scale)
            p2 = (x2 * scale, y2 * scale)
            d.line([p1, p2], fill=color, width=w)
            d.ellipse((p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r), fill=color)
            d.ellipse((p2[0] - r, p2[1] - r, p2[0] + r, p2[1] + r), fill=color)
        return layer

    ink_layer = draw_bars(INK, 4.4)
    bone_layer = draw_bars(BONE, 2.0)

    alpha = ink_layer.split()[3]
    shadow_layer = Image.new("RGBA", (dim, dim), (0, 0, 0, 0))
    shadow_fill = Image.new("RGBA", (dim, dim), (0, 0, 0, 128))
    shadow_layer.paste(shadow_fill, (int(round(0.5 * scale)), int(round(1.2 * scale))), alpha)
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=1.0 * scale))

    comp = Image.alpha_composite(shadow_layer, ink_layer)
    comp = Image.alpha_composite(comp, bone_layer)
    return comp.resize((size, size), Image.Resampling.LANCZOS)


def encode_dib_32bpp(im: Image.Image) -> bytes:
    """Encode RGBA PIL image into uncompressed bottom-up 32-bit BGRA DIB + 1-bit AND mask."""
    im = im.convert("RGBA")
    w, h = im.size
    # BITMAPINFOHEADER (40 bytes): biHeight = 2 * h (XOR + AND)
    header = struct.pack(
        "<IiiHHIIiiII",
        40,          # biSize
        w,           # biWidth
        h * 2,       # biHeight
        1,           # biPlanes
        32,          # biBitCount
        0,           # biCompression = BI_RGB
        w * h * 4,   # biSizeImage
        0, 0, 0, 0,
    )
    px = im.load()
    xor_rows = bytearray()
    for y in range(h - 1, -1, -1):
        for x in range(w):
            r, g, b, a = px[x, y]
            xor_rows.extend((b, g, r, a))

    # 1-bit AND mask, rows padded to 4-byte boundary (bottom-up)
    and_stride = ((w + 31) // 32) * 4
    and_rows = bytearray()
    for y in range(h - 1, -1, -1):
        row = bytearray(and_stride)
        for x in range(w):
            if px[x, y][3] == 0:
                row[x // 8] |= 1 << (7 - (x % 8))
        and_rows.extend(row)

    return header + bytes(xor_rows) + bytes(and_rows)


def write_cur(path: Path, frames: list[tuple[Image.Image, tuple[int, int]]]) -> None:
    """Write a multi-size Windows .cur file (type=2)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    count = len(frames)
    # ICONDIR: reserved(2)=0, type(2)=2 (CUR), count(2)
    out = bytearray(struct.pack("<HHH", 0, 2, count))
    blobs = [encode_dib_32bpp(im) for im, _ in frames]
    offset = 6 + count * 16
    for (im, (hx, hy)), blob in zip(frames, blobs):
        w, h = im.size
        out.extend(
            struct.pack(
                "<BBBBHHII",
                0 if w >= 256 else w,
                0 if h >= 256 else h,
                0,
                0,
                hx,
                hy,
                len(blob),
                offset,
            )
        )
        offset += len(blob)
    for blob in blobs:
        out.extend(blob)
    path.write_bytes(out)


def build_all() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    specs = [
        ("PryorsDefault", lambda s: draw_thick_outline_poly(default_polygon_32(), s, 2.2), (5, 5)),
        ("PryorsHand", lambda s: draw_thick_outline_poly(hand_polygon_32(), s, 2.0), (12, 4)),
        ("PryorsBeam", draw_beam, (16, 16)),
    ]

    preview_imgs = []
    for name, fn, (hx32, hy32) in specs:
        frames = []
        for size in (32, 48):
            im = fn(size)
            hx = int(round(hx32 * (size / 32.0)))
            hy = int(round(hy32 * (size / 32.0)))
            frames.append((im, (hx, hy)))
            if size == 32:
                preview_imgs.append((name, im))
        cur_path = OUT_DIR / f"{name}.cur"
        write_cur(cur_path, frames)
        print(f"Wrote {cur_path.relative_to(ROOT)} ({cur_path.stat().st_size} bytes)")

    # Save visual check sheet in output/cursor-study/cur_verify.png
    verify_dir = ROOT / "output" / "cursor-study"
    verify_dir.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGBA", (420, 220), (24, 22, 20, 255))
    for i, (name, im) in enumerate(preview_imgs):
        x = 20 + i * 130
        big = im.resize((96, 96), Image.Resampling.NEAREST)
        sheet.paste((28, 26, 24, 255), (x, 12, x + 104, 116))
        sheet.paste(big, (x + 4, 16), big)
        sheet.paste((226, 220, 208, 255), (x, 124, x + 104, 210))
        sheet.paste(im, (x + 36, 151), im)
    sheet.save(verify_dir / "cur_verify.png")
    print(f"Saved {(verify_dir / 'cur_verify.png').relative_to(ROOT)}")


if __name__ == "__main__":
    build_all()
