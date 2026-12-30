#!/usr/bin/env python3
"""Compose the 8-frame contact sheets for the Snowman demo animatics.

Reads the rendered frames from build/shots/<shot_id>/animatic/frames/ and
writes exports/<film>/<shot_id>_sheet.png.  Run after `build_shot.py --render
animatic --export` for s010_breeze and s010_twins.
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, 'build', 'shots')
EXPORTS = os.path.join(ROOT, 'exports')

FONT_SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
FONT_SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_SANS_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

W, H = 3304, 1098
BG = (16, 22, 30)
TITLE_COL = (238, 214, 186)
SUB_COL = (150, 165, 180)
FOOT_COL = (120, 134, 148)
CELL_X0, CELL_Y0 = 28, 108
CELL_W, CELL_H = 800, 450
GAP_X, GAP_Y = 16, 16


def make_shot_sheet(shot_id, film_slug, title, subtitle, cells, footer):
    sheet = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(sheet)
    f_title = ImageFont.truetype(FONT_SERIF, 36)
    f_sub = ImageFont.truetype(FONT_SANS, 17)
    f_cap = ImageFont.truetype(FONT_SANS_BOLD, 19)
    f_foot = ImageFont.truetype(FONT_SANS, 14)

    d.text((CELL_X0, 18), title, font=f_title, fill=TITLE_COL)
    tw = d.textlength(title, font=f_title)
    d.text((CELL_X0 + tw + 24, 34), subtitle, font=f_sub, fill=SUB_COL)

    frames_dir = os.path.join(BUILD, shot_id, 'animatic', 'frames')
    for i, (frame_no, label) in enumerate(cells):
        col, row = i % 4, i // 4
        x0 = CELL_X0 + col * (CELL_W + GAP_X)
        y0 = CELL_Y0 + row * (CELL_H + GAP_Y)
        frame_path = os.path.join(frames_dir, f'frame_{frame_no:04d}.png')
        if not os.path.exists(frame_path):
            raise SystemExit(f'missing animatic frame: {frame_path}')
        im = Image.open(frame_path).convert('RGB').resize((CELL_W, CELL_H), Image.LANCZOS)
        sheet.paste(im, (x0, y0))
        # caption pill
        pad = 10
        text = f'f{frame_no:03d}  ·  {label}'
        cw = d.textlength(text, font=f_cap)
        d.rounded_rectangle([x0 + 14, y0 + 14, x0 + 14 + cw + pad * 2, y0 + 46],
                            radius=9, fill=BG)
        d.text((x0 + 14 + pad, y0 + 20), text, font=f_cap, fill=TITLE_COL)

    d.text((CELL_X0, H - 52), footer, font=f_foot, fill=FOOT_COL)
    out_path = os.path.join(EXPORTS, film_slug, f'{shot_id}_sheet.png')
    sheet.save(out_path, optimize=True)
    print('wrote', os.path.relpath(out_path, ROOT), sheet.size)


def main():
    make_shot_sheet(
        's010_breeze', '2026-snowman-breeze',
        'SNOWMAN IN THE SNOWY BREEZE',
        's010_breeze  ·  snowy_breeze look  ·  4.0 s @ 24 fps on twos  ·  red Santa hat + coral plaid scarf + scarf_wind + snowfall',
        [
            (1, 'START · SNOW FALLS, BREEZE BUILDS'),
            (13, 'GUST LIFTS BOTH PLAID SCARVES'),
            (25, 'TAIL RIPPLES'),
            (37, 'LULL · DRAPE HANGS'),
            (49, 'SECOND GUST BUILDS'),
            (61, 'PROP_SCARF LIFTED BY WIND'),
            (73, 'TAIL LASHES SIDEWAYS'),
            (85, 'SETTLING'),
        ],
        'Snowman  ·  char_snowman (red hat + coral tartan-wool scarf) + prop_scarf + set_snow_scene  ·  '
        'Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')
    make_shot_sheet(
        's010_twins', '2026-snowman-twins',
        'SNOWMAN & SHADOW',
        's010_twins  ·  4.0 s @ 24 fps on twos  ·  snowman_breeze (hat + plaid) + snowman_shadow_fume + snowfall',
        [
            (1, 'BOTH TWINS TOGETHER · RED HAT + PLAID SCARF'),
            (13, 'BREEZE TUGS HAT + BOTH SCARVES'),
            (25, 'SHADOW STOMPS · SNOWMAN SWAYS'),
            (37, 'LULL · SCARVES HANG DOWN'),
            (49, 'SECOND GUST BUILDS'),
            (61, 'BLACK SCARF SNAPS UP'),
            (73, 'SHADOW GLARES · FROWN CLEAR'),
            (85, 'SETTLING'),
        ],
        'Snowman & Shadow  ·  char_snowman + char_snowman_dark + set_snow_scene  ·  '
        'Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')


if __name__ == '__main__':
    main()
