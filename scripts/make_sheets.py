#!/usr/bin/env python3
"""Compose the Blender turnaround renders into labelled 2x2 sheets."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDERS = os.path.join(ROOT, 'renders')

FONT_SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
FONT_SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_SANS_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def make_sheet(name, title, subtitle, cells, out_name, footer=None):
    cell_w, cell_h = 1000, 800
    margin = 28
    gap = 18
    header = 118
    footer_h = 46
    W = margin * 2 + cell_w * 2 + gap
    H = header + cell_h * 2 + gap + footer_h + margin
    bg = (18, 16, 15)
    sheet = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(sheet)
    f_title = ImageFont.truetype(FONT_SERIF, 54)
    f_sub = ImageFont.truetype(FONT_SANS, 22)
    f_cap = ImageFont.truetype(FONT_SANS_BOLD, 22)
    f_cap_s = ImageFont.truetype(FONT_SANS, 18)

    # title block
    d.text((margin, 26), title, font=f_title, fill=(238, 214, 186))
    tw = d.textlength(title, font=f_title)
    d.text((margin + tw + 26, 52), subtitle, font=f_sub, fill=(160, 144, 128))
    d.line([(margin, header - 18), (W - margin, header - 18)], fill=(64, 54, 46), width=2)

    for i, (fname, label) in enumerate(cells):
        col, row = i % 2, i // 2
        x0 = margin + col * (cell_w + gap)
        y0 = header + row * (cell_h + gap)
        im = Image.open(os.path.join(RENDERS, fname)).convert('RGB')
        im = im.resize((cell_w, cell_h), Image.LANCZOS)
        sheet.paste(im, (x0, y0))
        d.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], outline=(58, 49, 42), width=2)
        # caption pill
        pad = 12
        cw = d.textlength(label, font=f_cap)
        d.rounded_rectangle([x0 + 22, y0 + 22, x0 + 22 + cw + pad * 2, y0 + 60],
                            radius=12, fill=(18, 16, 15))
        d.text((x0 + 22 + pad, y0 + 29), label, font=f_cap, fill=(232, 208, 180))

    if footer is None:
        footer = ('Hand-sculpted clay study  ·  Blender 5.2 LTS  ·  Cycles  ·  '
                  '© 2026 ew (Longmarch)  ·  non-commercial use only')
    d.text((margin, H - footer_h + 2), footer, font=f_cap_s, fill=(126, 112, 100))
    sheet.save(os.path.join(RENDERS, out_name), optimize=True)
    print('wrote', out_name, sheet.size)


def main():
    make_sheet('terry', 'TERRY', 'clay snail  ·  terracotta spiral shell  ·  cream body', [
        ('terry_front.png', 'FRONT'),
        ('terry_threequarter.png', 'THREE-QUARTER'),
        ('terry_side.png', 'HEAD-ON'),
        ('terry_top.png', 'TOP'),
    ], 'terry_sheet.png')
    make_sheet('pedro', 'PEDRO', 'clay snail  ·  caramel coil shell  ·  deep centre  ·  wide-set eyes', [
        ('pedro_front.png', 'FRONT'),
        ('pedro_threequarter.png', 'THREE-QUARTER'),
        ('pedro_side.png', 'HEAD-ON'),
        ('pedro_top.png', 'TOP'),
    ], 'pedro_sheet.png')
    make_sheet('snanta', 'SNANTA', 'clay snail in a Santa hat  ·  cinnamon coil shell  ·  floppy pom-pom', [
        ('snanta_front.png', 'FRONT'),
        ('snanta_threequarter.png', 'THREE-QUARTER'),
        ('snanta_side.png', 'HEAD-ON'),
        ('snanta_top.png', 'TOP'),
    ], 'snanta_sheet.png',
        footer='Snanta  ·  clay snail in a Santa hat  ·  Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')
    make_sheet('wobble', 'WOBBLE', 'silly clay penguin  ·  real penguin bill  ·  lolling tongue  ·  slick shades  ·  akimbo flippers  ·  lime cotton slippers', [
        ('wobble_front.png', 'FRONT'),
        ('wobble_threequarter.png', 'THREE-QUARTER'),
        ('wobble_side.png', 'SIDE (BEAK PROFILE)'),
        ('wobble_back.png', 'BACK'),
    ], 'wobble_sheet.png',
        footer='Wobble  ·  silly clay penguin  ·  Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')
    make_sheet('pip', 'PIP', 'round little clay penguin  ·  white sclera + dark espresso iris  ·  short orange beak  ·  separate three-toe orange feet', [
        ('pip_front.png', 'FRONT (SITTING)'),
        ('pip_threequarter.png', 'THREE-QUARTER'),
        ('pip_side.png', 'SIDE'),
        ('pip_back.png', 'BACK'),
    ], 'pip_sheet.png',
        footer='Pip  ·  round clay penguin  ·  Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')
    make_sheet('pip_poses', 'PIP · POSES', 'independent rigged orange feet  ·  sit / stand / wobbly walk  ·  lively animated brows', [
        ('pip_pose_stand.png', 'STANDING'),
        ('pip_pose_waddle.png', 'WADDLY WALK (MID-STEP)'),
        ('pip_pose_happy.png', 'HAPPY CHIRP'),
        ('pip_pose_shy.png', 'SHY'),
    ], 'pip_poses_sheet.png',
        footer='Pip  ·  pose presets from rig_pip.apply_pose  ·  Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')
    make_sheet('pip_expressions', 'PIP · EXPRESSIONS', 'brows lift, tilt and squash with every expression  ·  eye contact, blinks and chirps', [
        ('pip_pose_curious.png', 'CURIOUS (ONE BROW UP)'),
        ('pip_pose_surprised.png', 'SURPRISED (BROWS HIGH)'),
        ('pip_pose_sleepy.png', 'SLEEPY (BROWS DOWN)'),
        ('pip_pose_determined.png', 'DETERMINED (BROWS FURROWED)'),
    ], 'pip_expressions_sheet.png',
        footer='Pip  ·  brow animation via brow_L / brow_R bones  ·  Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')
    make_sheet('snowman', 'SNOWMAN', 'hand-rolled clay snowman  ·  scarlet Santa hat  ·  obsidian marble eyes  ·  carrot nose  ·  coral tartan-wool scarf', [
        ('snowman_front.png', 'FRONT'),
        ('snowman_threequarter.png', 'THREE-QUARTER'),
        ('snowman_side.png', 'SIDE (CARROT PROFILE)'),
        ('snowman_back.png', 'BACK'),
    ], 'snowman_sheet.png',
        footer='Snowman  ·  red Santa hat + coral plaid scarf + obsidian marble eyes  ·  Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')
    make_sheet('snowman_dark', 'SHADOW · DARK TWIN', 'ashen grey snow  ·  black draped scarf  ·  black sewing-button eyes + bone X-stitch  ·  angry downturned mouth', [
        ('snowman_dark_front.png', 'FRONT (ANGRY FROWN)'),
        ('snowman_dark_threequarter.png', 'THREE-QUARTER'),
        ('snowman_dark_side.png', 'SIDE (EMBER CARROT)'),
        ('snowman_dark_back.png', 'BACK (BLACK SCARF)'),
    ], 'snowman_dark_sheet.png',
        footer='Shadow  ·  char_snowman_dark  ·  Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')
    make_sheet('scarf', 'SCARF', 'independent coral tartan-wool scarf prop  ·  wind rig: scarf + scarf_tail_01–05 + scarf_end_01–04', [
        ('scarf_threequarter.png', 'THREE-QUARTER'),
        ('scarf_top.png', 'TOP (LOOP + TAILS)'),
        ('scarf_threequarter2.png', 'THREE-QUARTER (OTHER SIDE)'),
        ('scarf_side.png', 'SIDE (LOOP HEIGHT)'),
    ], 'scarf_sheet.png',
        footer='Scarf  ·  prop_scarf  ·  wind clip scarf_wind  ·  Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')
    make_sheet('snowman_wind', 'SNOWMAN · WIND', 'coral plaid scarf on scarf_tail_01–05 / scarf_end_01–04  ·  hat + pom on hat / hat_pom  ·  snowman_breeze clip', [
        ('snowman_wind_a.png', 'LIGHT BREEZE'),
        ('snowman_wind_b.png', 'GUST LIFTS THE TAIL'),
        ('snowman_wind_c.png', 'TAIL RIPPLES SIDEWAYS'),
        ('snowman_wind_d.png', 'GUST DIES DOWN'),
    ], 'snowman_wind_sheet.png',
        footer='Snowman  ·  scarf driven by separate chain bones  ·  Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')
    make_sheet('snowman_scarf', 'SNOWMAN · HAT + SCARF', 'separate Snowman_Hat* / Snowman_Scarf_* meshes  ·  prop_scarf standalone', [
        ('snowman_no_hat.png', 'HAT HIDDEN (PLAID SCARF ONLY)'),
        ('snowman_no_scarf.png', 'SCARF HIDDEN (RED HAT ONLY)'),
        ('scarf_hero.png', 'prop_scarf (SCARF.blend)'),
        ('snowman_hero.png', 'HAT + SCARF WORN (char_snowman)'),
    ], 'snowman_scarf_sheet.png',
        footer='Snowman  ·  separate hat + scarf on char_snowman, plus prop_scarf  ·  Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')
    make_sheet('sunglasses', 'SUNGLASSES', 'independent clay prop  ·  thick black wayfarer frame  ·  glossy ink-blue lenses  ·  worn by Wobble', [
        ('sunglasses_front.png', 'FRONT'),
        ('sunglasses_threequarter.png', 'THREE-QUARTER'),
        ('sunglasses_side.png', 'SIDE (TEMPLES)'),
        ('sunglasses_top.png', 'TOP'),
    ], 'sunglasses_sheet.png',
        footer='Sunglasses  ·  prop_sunglasses  ·  Blender 5.2 LTS  ·  Cycles  ·  © 2026 ew (Longmarch)  ·  non-commercial use only')


if __name__ == '__main__':
    main()
