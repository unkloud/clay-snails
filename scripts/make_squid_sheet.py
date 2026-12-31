"""Compose the finished squid renders into one contact sheet -> renders/squid_sheet.png.

Usage (from clay-snails/):
  python3 scripts/make_squid_sheet.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RENDERS = os.path.join(ROOT, "renders")

FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

BG = (13, 30, 34)
PANEL = (22, 48, 53)
INK = (243, 238, 220)
MUTED = (150, 176, 172)
ACCENT = (246, 208, 17)

M = 60                      # page margin
GAP = 24                    # main gap
W = 2364                    # 60 + 1500 + 24 + 720 + 60
HERO_W, HERO_H = 1500, 1200
SIDE_W = 720
COL_H = 1200
TOP = 50
HEADER_H = 114


def font(path, size):
    return ImageFont.truetype(path, size)


def rounded(im, radius):
    """RGBA image with rounded corners."""
    im = im.convert("RGB")
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle((0, 0, im.size[0] - 1, im.size[1] - 1), radius=radius, fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def load(name, size=None):
    im = Image.open(os.path.join(RENDERS, name)).convert("RGB")
    if size is not None and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    return im


def load_cover(name, size):
    """Fill exactly `size` without stretching: resize + centre crop."""
    im = Image.open(os.path.join(RENDERS, name)).convert("RGB")
    tw, th = size
    scale = max(tw / im.size[0], th / im.size[1])
    nw, nh = max(tw, int(round(im.size[0] * scale))), max(th, int(round(im.size[1] * scale)))
    im = im.resize((nw, nh), Image.LANCZOS)
    left = (nw - tw) // 2
    top = (nh - th) // 2
    return im.crop((left, top, left + tw, top + th))


def draw_tracked(draw, xy, text, fnt, fill, tracking=0.0):
    x, y = xy
    if tracking <= 0:
        draw.text((x, y), text, font=fnt, fill=fill)
        return
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + tracking


def main():
    row2_h = 430
    row2_gap = 20
    label_h = 44
    row2_w = (W - 2 * M - 4 * row2_gap) // 5
    footer_h = 44
    H = TOP + HEADER_H + COL_H + 30 + row2_h + label_h + footer_h + 36

    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)

    # soft vignette-like top glow
    for i in range(180):
        t = i / 180.0
        c = (
            int(BG[0] + (28 - BG[0]) * (1 - t) * 0.35),
            int(BG[1] + (58 - BG[1]) * (1 - t) * 0.35),
            int(BG[2] + (64 - BG[2]) * (1 - t) * 0.35),
        )
        d.rectangle((0, i, W, i + 1), fill=c)

    # ---------------- header ----------------
    title_f = font(FONT_SERIF, 54)
    sub_f = font(FONT_SANS, 21)
    meta_f = font(FONT_SANS, 18)
    y0 = TOP
    d.text((M, y0 - 8), "Coda", font=title_f, fill=INK)
    coda_w = d.textlength("Coda", font=title_f)
    d.text((M + coda_w + 20, y0 + 2), "the clay squid", font=font(FONT_SERIF, 34), fill=ACCENT)
    d.text((M + 2, y0 + 55),
           "Hand-sculpted butter-yellow polymer clay  ·  10 appendages: 8 arms + 2 feeding tentacles  ·  "
           "paired mantle fins, funnel, collar, beak & chromatophores",
           font=sub_f, fill=MUTED)

    line1 = "10 independent appendages: 8 arms + 2 feeding tentacles"
    line2 = "8 arms: 2→1 sucker rows  ·  clubs: 4 rows  ·  391 cups total"
    for i, line in enumerate((line1, line2)):
        w = d.textlength(line, font=meta_f)
        d.text((W - M - w, y0 + 12 + i * 27), line, font=meta_f, fill=MUTED)

    # thin accent rule under header
    ry = TOP + HEADER_H - 16
    d.rectangle((M, ry, W - M, ry + 2), fill=(42, 74, 78))
    d.rectangle((M, ry, M + 150, ry + 2), fill=ACCENT)

    # ---------------- hero + right column ----------------
    y1 = TOP + HEADER_H
    hero = rounded(load("squid_hero.png"), 22)
    sheet.paste(hero, (M, y1), hero)

    x_side = M + HERO_W + GAP
    tile_h = (COL_H - GAP) // 2
    top_side = rounded(load_cover("squid_closeup.png", (SIDE_W, tile_h)), 22)
    bot_side = rounded(load_cover("squid_suckers.png", (SIDE_W, tile_h)), 22)
    sheet.paste(top_side, (x_side, y1), top_side)
    sheet.paste(bot_side, (x_side, y1 + tile_h + GAP), bot_side)

    tag_f = font(FONT_SANS_BOLD, 15)
    for label, (x, y) in (
        ("HEAD, FUNNEL & ARMS", (x_side + 18, y1 + tile_h - 38)),
        ("TENTACULAR CLUB MACRO", (x_side + 18, y1 + tile_h + GAP + tile_h - 38)),
    ):
        tw = d.textlength(label, font=tag_f)
        pad = 12
        d.rounded_rectangle((x - pad, y - 7, x + tw + pad, y + 24), radius=10, fill=(11, 27, 31))
        draw_tracked(d, (x, y), label, tag_f, INK, tracking=1.6)

    # ---------------- turnaround row ----------------
    y2 = y1 + COL_H + 30
    row2 = [
        ("FACE · EYES · BEAK", "squid_face.png"),
        ("TOP · 8 ARMS + 2 TENTACLES", "squid_top.png"),
        ("FRONT", "squid_front.png"),
        ("SIDE", "squid_side.png"),
        ("BACK", "squid_back.png"),
    ]
    cap_f = font(FONT_SANS_BOLD, 16)
    for i, (label, fname) in enumerate(row2):
        x = M + i * (row2_w + row2_gap)
        panel = Image.new("RGB", (row2_w, row2_h), PANEL)
        im = load(fname)
        scale = min(row2_w / im.size[0], row2_h / im.size[1])
        nw, nh = int(round(im.size[0] * scale)), int(round(im.size[1] * scale))
        im = im.resize((nw, nh), Image.LANCZOS)
        panel.paste(im, ((row2_w - nw) // 2, (row2_h - nh) // 2))
        panel = rounded(panel, 16)
        sheet.paste(panel, (x, y2), panel)
        draw_tracked(d, (x + 3, y2 + row2_h + 14), label, cap_f, MUTED, tracking=1.5)

    # ---------------- footer ----------------
    yf = H - 50
    d.rectangle((M, yf - 16, W - M, yf - 15), fill=(34, 62, 66))
    foot_f = font(FONT_SANS, 17)
    d.text((M, yf), "Squid.blend  ·  scripts/build_squid.py  ·  Cycles / Khronos PBR Neutral  ·  clay-snails",
           font=foot_f, fill=MUTED)
    rt = "REBUILD:  ../blender/bin/blender -b -P scripts/build_squid.py -- --render all"
    mono_f = font("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 15)
    rw = d.textlength(rt, font=mono_f)
    d.text((W - M - rw, yf + 2), rt, font=mono_f, fill=MUTED)

    out = os.path.join(RENDERS, "squid_sheet.png")
    sheet.save(out, optimize=True)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
