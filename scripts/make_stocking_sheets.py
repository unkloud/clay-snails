#!/usr/bin/env python3
"""Compose the labelled 2x2 turnaround sheets for the hollow clay stockings."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from make_sheets import make_sheet

FOOTER = ('Hollow clay stocking  ·  Blender 4.5 LTS  ·  Cycles  ·  '
          'open mouth, real inner cavity  ·  renders 1200 × 960')


def main():
    make_sheet(
        'stockings_plaid', "TERRY'S STOCKING",
        'lime / blue tartan clay  ·  ribbed cuff  ·  smiley, star, butterfly  ·  rhinestones',
        [
            ('stockings_plaid_front.png', 'FRONT'),
            ('stockings_plaid_threequarter.png', 'THREE-QUARTER'),
            ('stockings_plaid_top.png', 'TOP  ·  LOOK-IN TO HOLLOW MOUTH'),
            ('stockings_plaid_side.png', 'SIDE  ·  TOE-ON'),
        ],
        'stockings_plaid_sheet.png', footer=FOOTER)
    make_sheet(
        'stockings_pink', "PEDRO'S STOCKING",
        'dusty pink clay  ·  grumpy green gift-bringers  ·  scallop shell  ·  gem trail',
        [
            ('stockings_pink_front.png', 'FRONT'),
            ('stockings_pink_threequarter.png', 'THREE-QUARTER'),
            ('stockings_pink_top.png', 'TOP  ·  LOOK-IN TO HOLLOW MOUTH'),
            ('stockings_pink_side.png', 'SIDE  ·  TOE-ON'),
        ],
        'stockings_pink_sheet.png', footer=FOOTER)


if __name__ == '__main__':
    main()
