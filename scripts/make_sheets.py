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
        footer = 'Hand-sculpted clay study  ·  Blender 4.5 LTS  ·  Cycles  ·  render 1500 × 1200'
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


if __name__ == '__main__':
    main()
