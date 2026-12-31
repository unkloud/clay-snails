#!/usr/bin/env python3
"""Compose the 12-frame contact sheet for "Coda's Lemon Waltz".

Reads the final on-twos frames from build/squid_piano/final/frames/ and
writes exports/2026-coda-piano/coda_piano_sheet.png.  Run after
`build_squid_piano.py --mode final` (or the chunked `--range` render).

Usage (from clay-snails/):
  python3 scripts/make_piano_sheet.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(ROOT, 'build', 'squid_piano', 'final', 'frames')
EXPORTS = os.path.join(ROOT, 'exports', '2026-coda-piano')

FONT_SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
FONT_SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_SANS_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

W = 2420
BG = (13, 30, 34)
INK = (243, 238, 220)
MUTED = (150, 176, 172)
ACCENT = (246, 208, 17)

CELL_W, CELL_H = 572, 322
GAP_X, GAP_Y = 20, 18
MARGIN_X = (W - 4 * CELL_W - 3 * GAP_X) // 2
TOP = 110
CAPTION_H = 24
FOOT_H = 64

# (frame number, label) -- frames are odd (on twos); even frames are copies.
CELLS = [
    (1,   'BAR 1 · G · BASS G4 + MELODY B5'),
    (13,  'BAR 1 BEAT 2 · B4 + D5 DYAD · B5 -> A5'),
    (25,  'BAR 1 BEAT 3 · B4 + D5 DYAD · G5'),
    (61,  'BAR 2 · Em · G5 -> F#5 -> G5'),
    (97,  'BAR 3 · C · A5 -> G5 -> A5'),
    (145, 'BAR 5 · G · BASS G4 + MELODY B5'),
    (193, 'BAR 6 · C · G5 -> A5 -> B5'),
    (253, 'BAR 8 · G · BASS G4 + HELD G5'),
    (265, 'BAR 8 · CHORD RINGS UNDER HELD G5'),
    (289, 'OUTRO · ARMS CHEER · FINAL CHORD RINGS'),
    (301, 'OUTRO BEAT 2 · HIGH B5 "DING" TWINKLE'),
    (317, 'TA-DA · HAPPY WOBBLE · NOTES DRIFT OFF'),
]


def main():
    rows = (len(CELLS) + 3) // 4
    row_h = CELL_H + CAPTION_H + GAP_Y
    H = TOP + rows * row_h - GAP_Y + FOOT_H + 8

    sheet = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(sheet)

    # header
    f_title = ImageFont.truetype(FONT_SERIF, 46)
    f_sub = ImageFont.truetype(FONT_SANS, 19)
    f_meta = ImageFont.truetype(FONT_SANS, 16)
    f_cap = ImageFont.truetype(FONT_SANS_BOLD, 18)
    f_foot = ImageFont.truetype(FONT_SANS, 14)

    title = "CODA'S LEMON WALTZ"
    d.text((MARGIN_X, 12), title, font=f_title, fill=INK)
    tw = d.textlength(title, font=f_title)
    d.text((MARGIN_X + tw + 22, 28), 'the clay squid plays a toy upright piano',
           font=ImageFont.truetype(FONT_SERIF, 28), fill=ACCENT)
    d.text((MARGIN_X + 2, 66),
           'Squid_Piano.blend  ·  13.5 s @ 24 fps on twos (162 poses)  ·  '
           'original 8-bar waltz in G major + 3-beat outro  ·  120 bpm 3/4',
           font=f_sub, fill=MUTED)

    for i, line in enumerate((
            '62 notes · 4 playing arms (08 bass, 01/02 chords, 03 melody)',
            '10 appendages: 8 arms + 2 feeding tentacles · 24 hinged keys · AAC 48 kHz')):
        lw = d.textlength(line, font=f_meta)
        d.text((W - MARGIN_X - lw, 22 + i * 24), line, font=f_meta, fill=MUTED)

    ry = 98
    d.rectangle((MARGIN_X, ry, W - MARGIN_X, ry + 2), fill=(42, 74, 78))
    d.rectangle((MARGIN_X, ry, MARGIN_X + 150, ry + 2), fill=ACCENT)

    for i, (frame_no, label) in enumerate(CELLS):
        col, row = i % 4, i // 4
        x0 = MARGIN_X + col * (CELL_W + GAP_X)
        y0 = TOP + row * row_h
        path = os.path.join(FRAMES, f'frame_{frame_no:04d}.png')
        if not os.path.exists(path):
            raise SystemExit(f'missing final frame: {path}')
        im = Image.open(path).convert('RGB').resize((CELL_W, CELL_H), Image.LANCZOS)
        sheet.paste(im, (x0, y0))
        text = f'f{frame_no:03d}  ·  {label}'
        d.text((x0 + 4, y0 + CELL_H + 3), text, font=f_cap, fill=INK)

    d.rectangle((MARGIN_X, H - FOOT_H + 2, W - MARGIN_X, H - FOOT_H + 3), fill=(34, 62, 66))
    d.text((MARGIN_X, H - FOOT_H + 24),
           'Coda the clay squid + clay toy upright + floating clay notes  ·  Squid_Piano.blend  ·  '
           'scripts/build_squid_piano.py  ·  Blender 5.2 LTS  ·  Cycles  ·  Khronos PBR Neutral  ·  '
           '© 2026 ew (Longmarch)  ·  non-commercial use only',
           font=f_foot, fill=MUTED)

    os.makedirs(EXPORTS, exist_ok=True)
    out = os.path.join(EXPORTS, 'coda_piano_sheet.png')
    sheet.save(out, optimize=True)
    print('wrote', os.path.relpath(out, ROOT), sheet.size)


if __name__ == '__main__':
    main()
