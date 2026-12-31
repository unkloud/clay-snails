"""Build "Pip's Late-Night Level" -- a hand-sculpted clay diorama.

Pip sits on a braided rug in a dim little game room, gripping a chunky clay
gamepad and staring at a glowing old CRT television.  The camera perches just
behind the top of the TV, so the set fills the lower-left foreground while the
phosphor glow washes over Pip's face.  An old cartridge console sits beside him
with a hand-rolled cable looping back to the pad.

Usage (from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_pip_arcade.py
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_pip_arcade.py -- --mode preview
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_pip_arcade.py -- --mode final

Outputs:
  Pip_Arcade.blend                              scene (saved in every mode)
  build/pip_arcade/preview.png                  quick 960x540 / 32 spp look
  renders/pip_arcade.png                        final 1920x1080 poster
"""
import argparse
import math
import os
import random
import sys
import time

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix, noise as mnoise
from mathutils import geometry as mgeo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import copyright_notice as cn
import rig_pip

BLEND_PATH = os.path.join(ROOT, 'Pip_Arcade.blend')
BUILD_DIR = os.path.join(ROOT, 'build', 'pip_arcade')
FINAL_PATH = os.path.join(ROOT, 'renders', 'pip_arcade.png')
PIP_ASSET = os.path.join(ROOT, 'build', 'assets', 'char_pip.blend')

# ---------------------------------------------------------------------------
# Scene layout (world space; camera sits at +Y looking toward -Y)
# ---------------------------------------------------------------------------
CAM_LOC = (4.40, 9.60, 5.90)
CAM_TARGET = (-0.10, -1.80, 1.95)
CAM_LENS = 40.0

PIP_POS = (-1.55, -2.08, 0.085)
PIP_YAW = math.radians(127.0)

# TV faces Pip (yaw -53 deg) and sits screen-left in the foreground.  The
# camera sits just behind the TV's top-right shoulder looking over it.
TV_POS = (2.80, 1.20, 0.12)
TV_YAW = math.radians(-53.0)
TV_SCALE = 0.80

CONSOLE_POS = (-3.95, -0.85, 0.085)
CONSOLE_YAW = math.radians(-30.0)

RUG_CENTER = (-1.25, -1.90, 0.0)
RUG_RX, RUG_RY = 3.25, 2.35

WIN_CX = -1.38
WIN_R = 0.88
WIN_BOTTOM = 2.10
WIN_SPRING = 2.96
SHELF_CX = -5.12

FONT_BOLD = None
FONT_REG = None


# ---------------------------------------------------------------------------
# Material helpers
# ---------------------------------------------------------------------------

def clay(name, base, dark, light, rough=0.88, spec=0.24, sheen=0.14,
         coarse=(5.5, 5.0, 0.30, 0.014), fine=(140.0, 3.0, 0.32, 0.005),
         cscale=3.0, fscale=24.0, seed=0.0):
    return cs.make_clay_material(
        name, base_hex=base, dark_hex=dark, light_hex=light,
        roughness=rough, spec=spec, sheen=sheen,
        coarse_bump=coarse, fine_bump=fine,
        color_noise_scale=cscale, fine_color_scale=fscale,
        ramp_positions=(0.33, 0.50, 0.67), seed_offset=seed)


def set_bsdf(mat, **kwargs):
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            for k, v in kwargs.items():
                if k in n.inputs:
                    n.inputs[k].default_value = v
            return n
    return None


def emit_mat(name, hex_color, strength=8.0):
    """Flat glowing clay (LEDs, bulbs, moon, distant sockets)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = cs.hex_lin(hex_color)
    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return mat


def glow_clay_mat(name, base_hex, glow_hex, strength, rough=0.55):
    """Slightly self-lit clay (lava lamp glass, window)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = cs.hex_lin(base_hex)
    bsdf.inputs['Roughness'].default_value = rough
    if 'Emission Color' in bsdf.inputs:
        bsdf.inputs['Emission Color'].default_value = cs.hex_lin(glow_hex)
        bsdf.inputs['Emission Strength'].default_value = strength
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def make_wood_material(name, base, dark, light, band_scale=1.7, distortion=5.0,
                       direction='X', rough=0.72, seed=0.0, bump=0.35):
    """Hand-pressed clay 'wood': wavy grain bands + soft mottling + bump."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (760, 0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled'); bsdf.location = (430, 0)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Roughness'].default_value = rough
    cs._set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.25)

    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-1000, 80)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.location = (-800, 80)
    mp.inputs['Location'].default_value = (seed * 3.1, seed * 1.7, seed * 0.9)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    wave = nt.nodes.new('ShaderNodeTexWave'); wave.location = (-560, 240)
    wave.wave_type = 'BANDS'
    wave.bands_direction = direction
    wave.wave_profile = 'SIN'
    wave.inputs['Scale'].default_value = band_scale
    wave.inputs['Distortion'].default_value = distortion
    wave.inputs['Detail'].default_value = 2.5
    wave.inputs['Detail Scale'].default_value = 1.1
    wave.inputs['Detail Roughness'].default_value = 0.62
    nt.links.new(mp.outputs['Vector'], wave.inputs['Vector'])

    noise_n = nt.nodes.new('ShaderNodeTexNoise'); noise_n.location = (-560, -30)
    noise_n.inputs['Scale'].default_value = 2.4
    noise_n.inputs['Detail'].default_value = 4.0
    noise_n.inputs['Roughness'].default_value = 0.6
    noise_n.inputs['Distortion'].default_value = 0.4
    nt.links.new(mp.outputs['Vector'], noise_n.inputs['Vector'])

    mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'ADD'; mix.location = (-330, 140)
    wm = nt.nodes.new('ShaderNodeMath'); wm.operation = 'MULTIPLY'; wm.location = (-500, 420)
    wm.inputs[1].default_value = 0.32
    nm = nt.nodes.new('ShaderNodeMath'); nm.operation = 'MULTIPLY'; nm.location = (-500, 80)
    nm.inputs[1].default_value = 0.68
    nt.links.new(wave.outputs['Fac'], wm.inputs[0])
    nt.links.new(noise_n.outputs['Fac'], nm.inputs[0])
    nt.links.new(wm.outputs[0], mix.inputs[0])
    nt.links.new(nm.outputs[0], mix.inputs[1])

    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-130, 220)
    el = ramp.color_ramp.elements
    el[0].position = 0.24; el[0].color = cs.hex_lin(dark)
    el[1].position = 0.80; el[1].color = cs.hex_lin(light)
    mid = el.new(0.52); mid.color = cs.hex_lin(base)
    nt.links.new(mix.outputs[0], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])

    fine = nt.nodes.new('ShaderNodeTexNoise'); fine.location = (-560, -330)
    fine.inputs['Scale'].default_value = 110.0
    fine.inputs['Detail'].default_value = 3.0
    fine.inputs['Roughness'].default_value = 0.7
    nt.links.new(mp.outputs['Vector'], fine.inputs['Vector'])

    b1 = nt.nodes.new('ShaderNodeBump'); b1.location = (-60, -240)
    b1.inputs['Strength'].default_value = bump
    b1.inputs['Distance'].default_value = 0.03
    nt.links.new(wave.outputs['Fac'], b1.inputs['Height'])
    b2 = nt.nodes.new('ShaderNodeBump'); b2.location = (170, -260)
    b2.inputs['Strength'].default_value = 0.28
    b2.inputs['Distance'].default_value = 0.008
    nt.links.new(fine.outputs['Fac'], b2.inputs['Height'])
    nt.links.new(b1.outputs['Normal'], b2.inputs['Normal'])
    nt.links.new(b2.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def make_night_sky_material():
    """Deep indigo-to-blue night sky for the arched window pane."""
    name = 'Window_NightSky'
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (700, 0)
    em = nt.nodes.new('ShaderNodeEmission'); em.location = (440, 0)
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    em.inputs['Strength'].default_value = 1.55

    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-820, 40)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-620, 120)
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.location = (-420, 120)
    mr.inputs['From Min'].default_value = 2.0
    mr.inputs['From Max'].default_value = 4.1
    mr.inputs['To Min'].default_value = 0.0
    mr.inputs['To Max'].default_value = 1.0
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])

    noise_n = nt.nodes.new('ShaderNodeTexNoise'); noise_n.location = (-620, -160)
    noise_n.inputs['Scale'].default_value = 1.6
    noise_n.inputs['Detail'].default_value = 3.0
    noise_n.inputs['Roughness'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], noise_n.inputs['Vector'])

    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; add.location = (-220, 40)
    add.inputs[1].default_value = 0.0
    nm = nt.nodes.new('ShaderNodeMath'); nm.operation = 'MULTIPLY'; nm.location = (-420, -140)
    nm.inputs[1].default_value = 0.16
    nt.links.new(noise_n.outputs['Fac'], nm.inputs[0])
    nt.links.new(mr.outputs['Result'], add.inputs[0])
    nt.links.new(nm.outputs[0], add.inputs[1])

    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-20, 60)
    el = ramp.color_ramp.elements
    el[0].position = 0.28; el[0].color = cs.hex_lin('#081430')
    el[1].position = 0.86; el[1].color = cs.hex_lin('#355A9C')
    mid = el.new(0.58); mid.color = cs.hex_lin('#162C5C')
    nt.links.new(add.outputs[0], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
    return mat


def make_screen_material():
    """Bright phosphor 'game' pattern -- mostly off-camera, drives reflections."""
    name = 'Screen_Phosphor'
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (600, 0)
    em = nt.nodes.new('ShaderNodeEmission'); em.location = (360, 0)
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    em.inputs['Strength'].default_value = 5.0

    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-620, 0)
    noise_n = nt.nodes.new('ShaderNodeTexNoise'); noise_n.location = (-420, 40)
    noise_n.inputs['Scale'].default_value = 2.6
    noise_n.inputs['Detail'].default_value = 1.5
    noise_n.inputs['Distortion'].default_value = 0.8
    nt.links.new(tc.outputs['Object'], noise_n.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-180, 40)
    el = ramp.color_ramp.elements
    el[0].position = 0.30; el[0].color = cs.hex_lin('#1D8FCE')
    el[1].position = 0.74; el[1].color = cs.hex_lin('#B7F4FF')
    mid = el.new(0.50); mid.color = cs.hex_lin('#53D7F0')
    nt.links.new(noise_n.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
    return mat


def make_volume_material(density=0.012, color=(0.62, 0.76, 0.95), aniso=0.45):
    mat = bpy.data.materials.new('FX_Haze')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (300, 0)
    vol = nt.nodes.new('ShaderNodeVolumeScatter'); vol.location = (0, 0)
    vol.inputs['Color'].default_value = (color[0], color[1], color[2], 1.0)
    vol.inputs['Density'].default_value = density
    vol.inputs['Anisotropy'].default_value = aniso
    nt.links.new(vol.outputs['Volume'], out.inputs['Volume'])
    return mat


def make_materials():
    m = {}
    # --- room ----------------------------------------------------------------
    m['floor'] = [
        make_wood_material('Floor_ClayWood_A', '#5C3B29', '#3B261B', '#7A5139',
                           band_scale=1.25, distortion=6.5, direction='Y', rough=0.72, seed=1.0, bump=0.30),
        make_wood_material('Floor_ClayWood_B', '#523424', '#332016', '#6E4833',
                           band_scale=1.45, distortion=7.0, direction='Y', rough=0.74, seed=2.0, bump=0.30),
        make_wood_material('Floor_ClayWood_C', '#65432F', '#422B1E', '#835940',
                           band_scale=1.10, distortion=6.0, direction='Y', rough=0.70, seed=3.0, bump=0.28),
    ]
    m['wall'] = clay('Wall_Wallpaper_Teal', '#1D3F4A', '#0E242E', '#2C5964',
                     rough=0.93, spec=0.18, sheen=0.18,
                     coarse=(2.8, 5.0, 0.45, 0.030), fine=(120.0, 3.0, 0.40, 0.007),
                     cscale=1.6, fscale=22.0, seed=11.0)
    m['wainscot'] = clay('Wall_Wainscot', '#173640', '#0B2029', '#27525E',
                         rough=0.90, spec=0.22, sheen=0.12,
                         coarse=(3.2, 5.0, 0.40, 0.022), fine=(120.0, 2.8, 0.35, 0.006),
                         cscale=2.0, fscale=24.0, seed=12.0)
    m['trim'] = clay('Trim_CreamClay', '#D2C2A2', '#9D8D70', '#ECE0C8',
                     rough=0.88, spec=0.22, sheen=0.16,
                     coarse=(5.0, 5.0, 0.40, 0.016), fine=(130.0, 3.0, 0.36, 0.005),
                     cscale=3.2, fscale=26.0, seed=13.0)
    m['stamp_gold'] = clay('Wall_Stamp_Gold', '#C8A25E', '#8F6F39', '#E4C481',
                           rough=0.90, spec=0.2, sheen=0.1, cscale=4.5, fscale=30.0, seed=14.0)
    m['stamp_teal'] = clay('Wall_Stamp_Teal', '#3C7580', '#224A54', '#5C9AA3',
                           rough=0.90, spec=0.2, sheen=0.1, cscale=4.5, fscale=30.0, seed=15.0)
    # --- rug -----------------------------------------------------------------
    m['rug_teal'] = clay('Rug_Teal', '#23636A', '#143F47', '#3B858A', rough=0.94, sheen=0.28,
                         coarse=(7.0, 5.5, 0.62, 0.018), fine=(150.0, 3.0, 0.55, 0.006),
                         cscale=3.6, seed=21.0)
    m['rug_cream'] = clay('Rug_Cream', '#DCCDAE', '#A8997C', '#F2E7D2', rough=0.94, sheen=0.28,
                          coarse=(7.0, 5.5, 0.62, 0.018), fine=(150.0, 3.0, 0.55, 0.006),
                          cscale=3.6, seed=22.0)
    m['rug_mustard'] = clay('Rug_Mustard', '#D29E3B', '#9A6B20', '#ECC06B', rough=0.94, sheen=0.26,
                            coarse=(7.0, 5.5, 0.62, 0.018), fine=(150.0, 3.0, 0.55, 0.006),
                            cscale=3.6, seed=23.0)
    m['rug_rust'] = clay('Rug_Rust', '#BF5B36', '#85371F', '#DE7A52', rough=0.94, sheen=0.26,
                         coarse=(7.0, 5.5, 0.62, 0.018), fine=(150.0, 3.0, 0.55, 0.006),
                         cscale=3.6, seed=24.0)
    m['rug_plum'] = clay('Rug_Plum', '#5E344B', '#3A1E30', '#824C65', rough=0.94, sheen=0.28,
                         coarse=(7.0, 5.5, 0.62, 0.018), fine=(150.0, 3.0, 0.55, 0.006),
                         cscale=3.6, seed=25.0)
    m['rug_indigo'] = clay('Rug_Indigo', '#243A5E', '#13233F', '#3C587F', rough=0.94, sheen=0.28,
                           coarse=(7.0, 5.5, 0.62, 0.018), fine=(150.0, 3.0, 0.55, 0.006),
                           cscale=3.6, seed=26.0)
    # --- TV ------------------------------------------------------------------
    m['tv_wood'] = make_wood_material('TV_WalnutClay', '#6B442B', '#4A2E1E', '#855A3B',
                                      band_scale=1.9, distortion=7.5, direction='X',
                                      rough=0.68, seed=31.0, bump=0.32)
    m['tv_wood_dark'] = make_wood_material('TV_WalnutClay_Dark', '#523220', '#352014', '#6B4630',
                                           band_scale=2.1, distortion=6.5, direction='X',
                                           rough=0.72, seed=32.0, bump=0.28)
    m['tv_shell'] = clay('TV_RearShell_Umber', '#6B564A', '#3C2F29', '#8E7564',
                         rough=0.78, spec=0.24, sheen=0.12,
                         coarse=(4.6, 5.0, 0.52, 0.022), fine=(130.0, 3.0, 0.42, 0.006),
                         cscale=2.6, fscale=25.0, seed=33.0)
    m['tv_vent'] = clay('TV_Vent_Charcoal', '#151214', '#090708', '#2A2527',
                        rough=0.86, spec=0.2, sheen=0.06, cscale=4.0, fscale=30.0, seed=34.0)
    m['tv_label'] = clay('TV_Label_Cream', '#D8C8A6', '#A79572', '#EEE1C7',
                         rough=0.86, spec=0.22, sheen=0.12, cscale=4.0, fscale=30.0, seed=35.0)
    m['ink'] = clay('Ink_DeepTeal', '#213840', '#101D22', '#315058',
                    rough=0.84, spec=0.22, sheen=0.08, cscale=4.0, fscale=30.0, seed=36.0)
    m['ink_red'] = clay('Ink_Coral', '#C64F36', '#8D2F1F', '#E06A4C',
                        rough=0.84, spec=0.22, sheen=0.08, cscale=4.0, fscale=30.0, seed=37.0)
    m['brass'] = clay('Brass_Dull', '#A8833F', '#6F5525', '#CFA85D',
                      rough=0.50, spec=0.45, sheen=0.10, cscale=4.0, fscale=28.0, seed=38.0)
    set_bsdf(m['brass'], Metallic=0.35)
    m['antenna'] = clay('Antenna_GunmetalClay', '#6E6C6E', '#444245', '#939194',
                        rough=0.46, spec=0.40, sheen=0.08, cscale=4.0, fscale=28.0, seed=39.0)
    set_bsdf(m['antenna'], Metallic=0.35)
    m['rubber'] = clay('Cable_Rubber', '#1E1C20', '#0D0C0F', '#343138',
                       rough=0.72, spec=0.30, sheen=0.08, cscale=4.0, fscale=28.0, seed=40.0)
    m['screen'] = make_screen_material()
    m['tv_front'] = clay('TV_Front_Bezel', '#2C2422', '#15100F', '#443834', rough=0.82, seed=41.0)
    # --- console / controller ------------------------------------------------
    m['shell_cream'] = clay('Console_Shell_Bone', '#E3D4B5', '#B4A17F', '#F4EAD3',
                            rough=0.86, spec=0.24, sheen=0.16,
                            coarse=(5.2, 5.0, 0.42, 0.016), fine=(140.0, 3.0, 0.36, 0.005),
                            cscale=3.0, fscale=26.0, seed=51.0)
    m['console_deck'] = clay('Console_Deck_Teal', '#21414B', '#10262D', '#34606C',
                             rough=0.84, spec=0.25, sheen=0.10, cscale=3.2, fscale=26.0, seed=52.0)
    m['pad_shell'] = clay('Pad_Shell_WarmBone', '#D0BFA1', '#9E8C6E', '#E4D6BC',
                          rough=0.86, spec=0.24, sheen=0.16,
                          coarse=(5.2, 5.0, 0.42, 0.016), fine=(140.0, 3.0, 0.36, 0.005),
                          cscale=3.0, fscale=26.0, seed=58.0)
    m['console_base'] = make_wood_material('Console_Base_Walnut', '#4A2F21', '#312016', '#5F4030',
                                           band_scale=2.2, distortion=7.0, direction='X',
                                           rough=0.74, seed=53.0, bump=0.28)
    m['btn_coral'] = clay('Button_Coral', '#DA5A3C', '#9E3420', '#F27D5D',
                          rough=0.82, spec=0.26, sheen=0.12, cscale=3.5, fscale=28.0, seed=54.0)
    m['btn_mustard'] = clay('Button_Mustard', '#E2AA45', '#A57324', '#F5C76B',
                            rough=0.82, spec=0.26, sheen=0.12, cscale=3.5, fscale=28.0, seed=55.0)
    m['cart_body'] = clay('Cartridge_Charcoal', '#343033', '#1B181A', '#4F484C',
                          rough=0.80, spec=0.26, sheen=0.10, cscale=3.2, fscale=26.0, seed=56.0)
    m['cart_label'] = clay('Cartridge_Label_Cream', '#E8D9B8', '#B6A480', '#F6EDD7',
                           rough=0.88, spec=0.2, sheen=0.14, cscale=4.0, fscale=30.0, seed=57.0)
    m['led_green'] = emit_mat('LED_Green', '#7DFF9B', 6.0)
    # --- window / shelf / decor ----------------------------------------------
    m['sky'] = make_night_sky_material()
    m['moon'] = emit_mat('Window_Moon', '#FFE3A2', 3.6)
    m['star'] = emit_mat('Window_Star', '#FFF1CB', 5.0)
    m['curtain'] = clay('Curtain_DustyRose', '#7E383F', '#4D2027', '#A5555A',
                        rough=0.93, sheen=0.28,
                        coarse=(4.5, 5.0, 0.58, 0.030), fine=(120.0, 3.0, 0.48, 0.008),
                        cscale=2.6, fscale=24.0, seed=61.0)
    m['terracotta'] = clay('Decor_Terracotta', '#B85E3B', '#7D3A24', '#D77D57',
                           rough=0.88, spec=0.22, sheen=0.12, seed=62.0)
    m['cactus'] = clay('Decor_Cactus_Green', '#3E7752', '#234B34', '#5B9B6C',
                       rough=0.88, spec=0.24, sheen=0.16, seed=63.0)
    m['flower'] = clay('Decor_Flower_Pink', '#E58B9A', '#B05A6C', '#F5B0BC',
                       rough=0.86, spec=0.24, sheen=0.16, seed=64.0)
    m['book_teal'] = clay('Book_Teal', '#2B5B63', '#173940', '#417A82', rough=0.88, seed=65.0)
    m['book_mustard'] = clay('Book_Mustard', '#C9973E', '#8E6320', '#E3B55F', rough=0.88, seed=66.0)
    m['book_rust'] = clay('Book_Rust', '#A34E35', '#6F2E1D', '#C5684C', rough=0.88, seed=67.0)
    m['paper'] = clay('Book_Pages', '#E1D6BE', '#B0A288', '#F1E8D6', rough=0.92, seed=68.0)
    m['lava_base'] = clay('LavaLamp_Brass', '#B1873E', '#765622', '#D6AC61',
                          rough=0.56, spec=0.38, sheen=0.10, seed=69.0)
    set_bsdf(m['lava_base'], Metallic=0.25)
    m['lava_cap'] = clay('LavaLamp_Cap', '#3A2B2B', '#1E1516', '#564242', rough=0.72, seed=70.0)
    m['lava_liquid'] = glow_clay_mat('LavaLamp_VioletLiquid', '#2A1670', '#5A2BE0', 0.95, rough=0.35)
    m['lava_wax'] = glow_clay_mat('LavaLamp_CoralWax', '#F0521F', '#FF5A22', 3.4, rough=0.55)
    m['bulb_warm'] = emit_mat('FairyBulb_Warm', '#FFB35C', 16.0)
    m['bulb_cream'] = emit_mat('FairyBulb_Cream', '#FFE3AE', 15.0)
    m['bulb_coral'] = emit_mat('FairyBulb_Coral', '#FF8666', 14.0)
    return m


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def link_obj(ob, coll, parent=None):
    coll.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def finish_mesh(me, name, coll, mat, parent=None, smooth=True):
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    if mat is not None:
        me.materials.append(mat)
    link_obj(ob, coll, parent)
    return ob


def clay_box(name, size, loc, coll, mat, bevel=0.06, segs=3, cuts=2,
             wobble=0.008, freq=1.2, seed=0.0, rot=(0.0, 0.0, 0.0),
             parent=None, smooth=True):
    """Soft hand-pressed rounded box with gentle vertex wobble."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    b = min(bevel, min(size) * 0.48)
    if b > 1e-5:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, offset_type='OFFSET',
                        segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
    if cuts > 0:
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=cuts, use_grid_fill=True)
    if wobble > 0:
        for v in bm.verts:
            p = v.co
            n = mnoise.noise_vector(Vector((p.x * freq + seed * 7.3,
                                            p.y * freq + seed * 3.1,
                                            p.z * freq + seed * 5.7)))
            v.co += n * wobble
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + '_mesh')
    bm.to_mesh(me); bm.free(); me.update()
    ob = finish_mesh(me, name, coll, mat, parent=parent, smooth=smooth)
    ob.location = loc
    ob.rotation_euler = (rot[0], rot[1], rot[2])
    return ob


def _sgnpow(x, e):
    return math.copysign(abs(x) ** e, x) if x != 0.0 else 0.0


def clay_blob(name, radii, loc, coll, mat, e1=0.6, e2=0.6, nu=40, nv=22,
              wobble=0.015, freq=1.2, seed=0.0, rot=(0.0, 0.0, 0.0),
              parent=None, taper=None):
    """Superellipsoid clay lump (pillow / puck / pebble)."""
    a, b, c = radii
    verts = []
    faces = []
    # rings j = 1 .. nv-1, bottom pole, top pole
    for j in range(1, nv):
        v = -math.pi / 2.0 + math.pi * j / nv
        cv, sv = math.cos(v), math.sin(v)
        for i in range(nu):
            u = 2.0 * math.pi * i / nu
            cu, su = math.cos(u), math.sin(u)
            x = a * _sgnpow(cv, e1) * _sgnpow(cu, e2)
            y = b * _sgnpow(cv, e1) * _sgnpow(su, e2)
            z = c * _sgnpow(sv, e1)
            verts.append((x, y, z))
    bot = len(verts); verts.append((0.0, 0.0, -c))
    top = len(verts); verts.append((0.0, 0.0, c))
    nring = nv - 1
    for j in range(nring - 1):
        for i in range(nu):
            i2 = (i + 1) % nu
            a0 = j * nu + i; b0 = j * nu + i2
            c0 = (j + 1) * nu + i2; d0 = (j + 1) * nu + i
            faces.append((a0, b0, c0, d0))
    for i in range(nu):
        i2 = (i + 1) % nu
        faces.append((bot, i2, i))
        faces.append((top, (nring - 1) * nu + i, (nring - 1) * nu + i2))
    if wobble > 0:
        out = []
        for (x, y, z) in verts:
            n = mnoise.noise_vector(Vector((x * freq + seed * 4.3,
                                            y * freq + seed * 2.1,
                                            z * freq + seed * 6.7)))
            out.append((x + n.x * wobble, y + n.y * wobble, z + n.z * wobble))
        verts = out
    if taper is not None:
        verts = [taper(x, y, z) for (x, y, z) in verts]
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.update()
    ob = finish_mesh(me, name, coll, mat, parent=parent, smooth=True)
    ob.location = loc
    ob.rotation_euler = (rot[0], rot[1], rot[2])
    return ob


def clay_tube(name, pts, radius, coll, mat, res=10, bevel_res=3, radii=None,
              cyclic=False, caps=True, parent=None, order=4):
    cu = bpy.data.curves.new(name + '_curve', 'CURVE')
    cu.dimensions = '3D'
    cu.resolution_u = res
    cu.bevel_depth = radius
    cu.bevel_resolution = bevel_res
    cu.use_fill_caps = caps
    sp = cu.splines.new('NURBS')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
        if radii is not None:
            sp.points[i].radius = radii[i]
    sp.order_u = min(order, len(pts))
    sp.use_endpoint_u = not cyclic
    sp.use_cyclic_u = cyclic
    sp.resolution_u = res
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    link_obj(ob, coll, parent)
    return ob


def make_fonts():
    global FONT_BOLD, FONT_REG
    candidates_b = ['/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf',
                    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
    candidates_r = ['/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf',
                    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']
    for p in candidates_b:
        if os.path.exists(p):
            FONT_BOLD = bpy.data.fonts.load(p); break
    for p in candidates_r:
        if os.path.exists(p):
            FONT_REG = bpy.data.fonts.load(p); break
    for f in (FONT_BOLD, FONT_REG):
        if f is not None:
            try:
                f.pack()
            except Exception:
                pass


def add_text(name, body, size, loc, rot, coll, mat, parent=None,
             extrude=0.008, bevel=0.002, bold=True, align_x='CENTER',
             align_y='CENTER', spacing=1.0, flat_upright=False):
    cu = bpy.data.curves.new(name + '_font', 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = 1
    cu.resolution_u = 4
    cu.align_x = align_x
    cu.align_y = align_y
    cu.space_character = spacing
    font = FONT_BOLD if bold else FONT_REG
    if font is not None:
        cu.font = font
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    link_obj(ob, coll, parent)
    ob.location = loc
    ob.rotation_euler = rot
    if flat_upright:
        ob['flat_upright'] = 1
    return ob


def orient_flat_texts(scene, cam):
    """Turn flat labels on horizontal surfaces to read upright from the hero camera."""
    bpy.context.view_layer.update()
    cam_m = cam.matrix_world.to_3x3()
    r_w = (cam_m @ Vector((1.0, 0.0, 0.0))).normalized()
    u_w = (cam_m @ Vector((0.0, 1.0, 0.0))).normalized()
    for ob in scene.objects:
        if ob.type != 'FONT' or not ob.get('flat_upright'):
            continue
        M = ob.matrix_world.copy()
        n = (M.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
        rp = r_w - n * r_w.dot(n)
        if rp.length < 1e-4:
            continue
        rp.normalize()
        up = n.cross(rp).normalized()
        if up.dot(u_w) < 0.0:
            rp = -rp
            up = -up
        R = Matrix(((rp.x, up.x, n.x), (rp.y, up.y, n.y), (rp.z, up.z, n.z)))
        ob.matrix_world = Matrix.Translation(M.translation) @ R.to_4x4()
    bpy.context.view_layer.update()


ROT_FACE_PLUS_Y = (math.pi / 2.0, 0.0, math.pi)


def build_rig_pose(arm):
    """Sitting, leaning in, brows knit, flippers wrapped around the pad."""
    rig_pip.apply_pose(arm, 'sit')

    def rot(bn, rx, ry, rz):
        arm.pose.bones[bn].rotation_quaternion = rig_pip._char_q(arm, bn, rx, ry, rz)

    for bn, (rx, ry, rz) in {
        'spine': (6.0, 0.0, 0.0),
        'chest': (4.0, 0.0, 0.0),
        'neck': (1.0, 0.0, 0.0),
        'head': (4.0, -2.0, -4.0),
        'jaw': (4.0, 0.0, 0.0),
        'flipper_L_upper': (-58.0, 25.0, 0.0),
        'flipper_L_lower': (-8.0, 5.0, 0.0),
        'flipper_R_upper': (-58.0, -25.0, 0.0),
        'flipper_R_lower': (-8.0, -5.0, 0.0),
        'brow_L': (20.0, 0.0, 0.0),
        'brow_R': (-14.0, 0.0, 0.0),
        'lid_L': (15.0, 0.0, 0.0),
        'lid_R': (15.0, 0.0, 0.0),
        'iris_L': (1.0, 0.0, 0.0),
        'iris_R': (1.0, 0.0, 0.0),
    }.items():
        if bn in arm.pose.bones:
            rot(bn, rx, ry, rz)
    # asymmetric brows: one pressed low, the other a touch higher
    rig_pip.set_brow_offsets(arm, -0.030, -0.022, key=False)
    bpy.context.view_layer.update()


def append_pip(scene):
    with bpy.data.libraries.load(PIP_ASSET, link=False) as (df, dt):
        dt.collections = [c for c in df.collections if c == 'char_pip']
        dt.objects = [o for o in df.objects if o in df.objects]
    coll = None
    for c in dt.collections:
        if c.name == 'char_pip':
            coll = c
            scene.collection.children.link(c)
    if coll is None:
        raise RuntimeError('char_pip collection missing from asset')
    for ob in dt.objects:
        if ob.name not in coll.objects and ob.name not in scene.collection.objects:
            try:
                coll.objects.link(ob)
            except Exception:
                pass
    root = bpy.data.objects['char_pip_Root']
    arm = bpy.data.objects['char_pip_rig']
    root.location = PIP_POS
    root.rotation_euler = (0.0, 0.0, PIP_YAW)
    build_rig_pose(arm)
    return root, arm, coll


# ---------------------------------------------------------------------------
# Room
# ---------------------------------------------------------------------------

def build_room(scene, mats):
    coll = cs.new_collection('Room', scene)
    rng = random.Random(20261231)
    # --- floor: chunky clay planks running toward the back wall ---------------
    x = -9.6
    row = 0
    while x < 9.6:
        w = 0.96 + rng.uniform(-0.035, 0.035)
        y = -8.4
        seg = 0
        while y < 11.5:
            L = rng.uniform(2.7, 4.6)
            mat = mats['floor'][rng.randrange(3)]
            clay_box(f'Floor_Plank_{row:02d}_{seg}', (w * 0.985, L * 0.988, 0.16),
                     (x + w / 2, y + L / 2, -0.079 + rng.uniform(-0.004, 0.004)),
                     coll, mat, bevel=0.028, segs=2, cuts=1,
                     wobble=0.006, freq=1.6, seed=row * 3.1 + seg * 1.7)
            y += L
            seg += 1
        x += w
        row += 1

    # --- back wall + wainscot -------------------------------------------------
    clay_box('Wall_Back', (24.0, 0.45, 12.0), (0.0, -5.97, 5.75), coll, mats['wall'],
             bevel=0.10, segs=3, cuts=5, wobble=0.018, freq=0.55, seed=71.0)
    clay_box('Wall_Wainscot', (24.0, 0.20, 1.52), (0.0, -5.72, 0.76), coll, mats['wainscot'],
             bevel=0.05, segs=3, cuts=4, wobble=0.012, freq=0.9, seed=72.0)
    # vertical stiles
    for i, sx in enumerate([-8.6 + 0.86 * k for k in range(21)]):
        clay_box(f'Wall_Stile_{i:02d}', (0.115, 0.085, 1.30), (sx, -5.575, 0.76), coll,
                 mats['wainscot'], bevel=0.03, segs=2, cuts=2, wobble=0.006, seed=80 + i)
    clay_box('Wall_ChairRail', (24.0, 0.22, 0.17), (0.0, -5.57, 1.58), coll, mats['trim'],
             bevel=0.055, segs=3, cuts=5, wobble=0.012, freq=0.8, seed=73.0)
    clay_box('Wall_Baseboard', (24.0, 0.26, 0.24), (0.0, -5.54, 0.12), coll, mats['trim'],
             bevel=0.055, segs=3, cuts=5, wobble=0.010, freq=0.8, seed=74.0)

    # --- wall stamps: hand-pressed clay stars and dots ------------------------
    win_x, win_r = WIN_CX, WIN_R
    win_bottom, win_spring = WIN_BOTTOM, WIN_SPRING
    star_i = 0
    dot_i = 0
    for iz, z in enumerate([2.04 + 0.50 * k for k in range(5)]):
        for ix, xb in enumerate([-9.2 + 0.78 * k for k in range(25)]):
            x = xb + rng.uniform(-0.18, 0.18)
            zz = z + rng.uniform(-0.12, 0.12)
            if zz < 1.82:
                continue
            # keep clear of window, curtain rod, shelf/decor
            if abs(x - win_x) < win_r + 0.55 and 1.85 < zz < win_spring + win_r + 0.55:
                continue
            if SHELF_CX - 1.55 < x < SHELF_CX + 1.55 and 1.55 < zz < 3.55:
                continue
            # keep the area right behind Pip's head calmer
            if PIP_POS[0] - 0.75 < x < PIP_POS[0] + 0.75 and 2.0 < zz < 3.3 and (ix + iz) % 2 == 0:
                continue
            if rng.random() < 0.62:
                outer = rng.uniform(0.070, 0.105)
                mat = mats['stamp_gold'] if rng.random() < 0.62 else mats['stamp_teal']
                build_wall_star(f'Wall_Star_{star_i:02d}', outer, 0.030,
                                (x, -5.742 + rng.uniform(-0.004, 0.004), zz), coll, mat,
                                rot_y=rng.uniform(-0.35, 0.35), seed=star_i * 1.3)
                star_i += 1
            elif rng.random() < 0.55:
                mat = mats['stamp_gold'] if rng.random() < 0.5 else mats['stamp_teal']
                clay_blob(f'Wall_Dot_{dot_i:02d}', (0.040, 0.022, 0.040),
                          (x + 0.28, -5.745, zz + 0.16), coll, mat, e1=0.9, e2=0.9,
                          nu=14, nv=8, wobble=0.004, seed=dot_i)
                dot_i += 1

    build_window(coll, mats, win_x, win_r, win_bottom, win_spring)
    build_shelf(coll, mats)
    return coll


def build_wall_star(name, outer, depth, loc, coll, mat, rot_y=0.0, seed=0.0):
    """Puffy 5-point star pressed onto the wall (front faces +Y)."""
    inner = outer * 0.46
    pts2 = []
    for k in range(10):
        ang = math.pi / 2.0 + k * math.pi / 5.0
        rad = outer if k % 2 == 0 else inner
        # local plane: x across, y up; compensate the -90 deg X rotation
        px = rad * math.cos(ang)
        py = -rad * math.sin(ang)
        pts2.append((px, py))
    verts = [(px * 0.93, py * 0.93, depth) for (px, py) in pts2] + \
            [(px, py, 0.0) for (px, py) in pts2] + [(0.0, 0.0, depth * 1.30)]
    faces = []
    n = 10
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((k, k2, n + k2, n + k))
        faces.append((20, k2, k))
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.update()
    ob = finish_mesh(me, name, coll, mat, smooth=True)
    ob.location = loc
    ob.rotation_euler = (-math.pi / 2.0, rot_y, 0.0)
    return ob


def build_window(coll, mats, cx, r, bottom, spring):
    yp = -5.705
    # pane: rectangle + semicircular arch, flat n-gon, night sky material
    poly = [(cx - r, bottom), (cx + r, bottom)]
    nseg = 28
    for k in range(nseg + 1):
        t = math.pi * k / nseg
        poly.append((cx + r * math.cos(t), spring + r * math.sin(t)))
    verts = [(x, yp, z) for (x, z) in poly]
    me = bpy.data.meshes.new('Window_Pane_mesh')
    me.from_pydata(verts, [], [tuple(range(len(verts)))])
    me.update()
    # make sure the normal faces +Y (towards camera)
    if me.polygons and me.polygons[0].normal.y < 0:
        me.flip_normals()
    finish_mesh(me, 'Window_Pane', coll, mats['sky'], smooth=False)

    # inner muntins: cream clay bars
    for k, z in enumerate([spring - 0.02]):
        clay_box('Window_Muntin_H', (2.0 * r + 0.10, 0.075, 0.070), (cx, -5.625, z), coll,
                 mats['trim'], bevel=0.028, segs=2, cuts=2, wobble=0.006, seed=91.0)
    clay_box('Window_Muntin_V', (0.070, 0.075, spring - bottom + 0.05),
             (cx, -5.625, (spring + bottom) / 2.0), coll, mats['trim'],
             bevel=0.028, segs=2, cuts=2, wobble=0.006, seed=92.0)
    # arch muntin (上 half-circle)
    pts = [(cx + r * math.cos(math.pi * k / 24), -5.625, spring + r * math.sin(math.pi * k / 24))
           for k in range(25)]
    clay_tube('Window_Muntin_Arch', pts, 0.034, coll, mats['trim'], res=6, bevel_res=3,
              caps=True)

    # outer frame: side posts, sill, arch
    post_h = spring - bottom + 0.04
    for side, sgn in (('L', -1.0), ('R', 1.0)):
        clay_box(f'Window_Frame_{side}', (0.16, 0.20, post_h),
                 (cx + sgn * (r + 0.075), -5.615, bottom + post_h / 2.0 - 0.02), coll,
                 mats['trim'], bevel=0.06, segs=3, cuts=2, wobble=0.010, seed=93 + sgn)
    clay_box('Window_Sill', (2.0 * r + 0.52, 0.30, 0.15), (cx, -5.55, bottom - 0.07), coll,
             mats['trim'], bevel=0.06, segs=3, cuts=3, wobble=0.012, seed=95.0)
    arch_pts = [(cx + (r + 0.075) * math.cos(math.pi * k / 36), -5.615,
                 spring + (r + 0.075) * math.sin(math.pi * k / 36)) for k in range(37)]
    clay_tube('Window_Frame_Arch', arch_pts, 0.090, coll, mats['trim'], res=6, bevel_res=4,
              caps=True)
    # key stone
    clay_blob('Window_Keystone', (0.17, 0.13, 0.16), (cx, -5.59, spring + r + 0.10), coll,
              mats['trim'], e1=0.55, e2=0.55, nu=24, nv=14, wobble=0.012, seed=96.0)

    # crescent moon (crescent polygon) + little stars
    moon_c = (cx + 0.36, 3.40)
    build_crescent('Window_Moon', moon_c, 0.255, 0.225, 0.115, yp + 0.025, coll, mats['moon'])
    star_specs = [(-0.52, 3.22, 0.050), (-0.20, 3.60, 0.040), (0.16, 3.14, 0.034),
                  (0.56, 3.14, 0.036), (-0.30, 2.86, 0.030), (0.44, 3.72, 0.032),
                  (-0.62, 3.67, 0.034), (0.66, 3.46, 0.028)]
    for i, (dx, z, rad) in enumerate(star_specs):
        clay_blob(f'Window_Star_{i}', (rad * 1.7, 0.018, rad), (cx + dx, yp + 0.030, z),
                  coll, mats['star'], e1=0.85, e2=0.55, nu=16, nv=8, wobble=0.0,
                  rot=(0.0, math.radians(35.0 * i), 0.0))

    # fairy-light wire + bulbs wrapped over the arch
    ra = r + 0.22
    wire_pts = [(cx + ra * math.cos(math.pi * k / 36), -5.49,
                 spring + ra * math.sin(math.pi * k / 36)) for k in range(37)]
    clay_tube('Window_FairyWire', wire_pts, 0.024, coll, mats['rubber'], res=6, bevel_res=2,
              caps=True)
    bulb_mats = [mats['bulb_warm'], mats['bulb_cream'], mats['bulb_warm'], mats['bulb_coral']]
    for k in range(11):
        t = math.pi * (0.05 + 0.90 * k / 10.0)
        bx = cx + ra * math.cos(t)
        bz = spring + ra * math.sin(t)
        # tiny clay socket + hanging glowing bulb
        clay_blob(f'Fairy_Socket_{k}', (0.036, 0.040, 0.050), (bx, -5.475, bz - 0.055),
                  coll, mats['rubber'], e1=0.7, e2=0.7, nu=12, nv=8, wobble=0.003, seed=k)
        clay_blob(f'Fairy_Bulb_{k}', (0.062, 0.062, 0.082), (bx, -5.43, bz - 0.14),
                  coll, bulb_mats[k % 4], e1=0.95, e2=0.95, nu=18, nv=12,
                  wobble=0.006, seed=k * 2.0)
    # brass curtain rod with round finials
    rod_z = spring + r + 0.33
    clay_tube('Curtain_Rod', [(cx - r - 0.48, -5.50, rod_z), (cx, -5.50, rod_z),
                              (cx + r + 0.48, -5.50, rod_z)], 0.042, coll, mats['brass'],
              res=4, bevel_res=3, caps=True)
    for sgn in (-1.0, 1.0):
        clay_blob(f'Curtain_Finial_{"L" if sgn < 0 else "R"}', (0.095, 0.095, 0.095),
                  (cx + sgn * (r + 0.54), -5.50, rod_z), coll, mats['brass'],
                  e1=1.0, e2=1.0, nu=18, nv=12, wobble=0.006, seed=100 + sgn)
    # dusty-rose clay curtains gathered to either side
    for side, sgn in (('L', -1.0), ('R', 1.0)):
        build_curtain(f'Curtain_{side}', coll, mats['curtain'],
                      x_edge=cx + sgn * (r + 0.13), side=sgn,
                      top=rod_z - 0.025, bottom=bottom - 0.20, y0=-5.525, width=0.36)


def build_crescent(name, center, R, r_in, d, y, coll, mat):
    """2D crescent in the XZ plane (facing +Y)."""
    cx, cz = center
    # intersections of outer circle (0,0,R) and inner circle (d,0,r_in)
    xi = (R * R - r_in * r_in + d * d) / (2.0 * d)
    alpha = math.acos(max(-1.0, min(1.0, xi / R)))
    beta = math.atan2(xi / R * 0.0 + math.sqrt(max(0.0, 1.0 - (xi / R) ** 2)) * 0.0, 1.0)
    # outer arc: from +alpha around the far (left) side to 2*pi - alpha
    pts = []
    n1 = 26
    for k in range(n1 + 1):
        t = alpha + (2.0 * math.pi - 2.0 * alpha) * k / n1
        pts.append((cx + R * math.cos(t), cz + R * math.sin(t)))
    # inner arc: back from lower intersection to upper intersection, going around the left side of inner circle
    # intersection points relative to inner center (d,0): x = xi - d (negative), z = +/- sqrt(...)
    a_in = math.atan2(math.sqrt(max(0.0, 1.0 - ((xi - d) / r_in) ** 2)), (xi - d) / r_in)
    # lower intersection angle = -a_in (or pi + ...), we need arc that bulges to the left, away from outer crescent
    # The visible inner boundary is the short arc on the left side: from angle 2*pi - a_in down to a_in.
    start = (2.0 * math.pi - a_in) if a_in > 0 else (-a_in)
    # ensure we travel through pi (leftmost point of inner circle)
    ang0 = math.atan2(-math.sqrt(max(0.0, 1.0 - ((xi - d) / r_in) ** 2)), (xi - d) / r_in)
    if ang0 < 0:
        ang0 += 2.0 * math.pi
    ang1 = math.atan2(math.sqrt(max(0.0, 1.0 - ((xi - d) / r_in) ** 2)), (xi - d) / r_in)
    # go from ang0 to ang1 passing through pi
    while ang1 < ang0:
        ang1 += 2.0 * math.pi
    if not (ang0 < math.pi < ang1):
        ang1 -= 2.0 * math.pi
        if not (ang1 < math.pi < ang0):
            ang0, ang1 = ang1, ang0
            if not (ang0 < math.pi < ang1):
                ang1 += 2.0 * math.pi
    n2 = 20
    for k in range(1, n2 + 1):
        t = ang0 + (ang1 - ang0) * k / n2
        pts.append((cx + d + r_in * math.cos(t), cz + r_in * math.sin(t)))
    pc = mgeo.tessellate_polygon([[Vector((px - cx, pz - cz, 0.0)) for (px, pz) in pts]])
    verts = [(px, y, pz) for (px, pz) in pts]
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], [tuple(t) for t in pc])
    me.update()
    ob = finish_mesh(me, name, coll, mat, smooth=False)
    return ob


def build_curtain(name, coll, mat, x_edge, side, top, bottom, y0, width=0.36):
    """Wavy clay drape hanging from the curtain rod."""
    nz = 14
    nu = 26
    verts = []
    for iz in range(nz + 1):
        v = iz / nz
        z = top + (bottom - top) * v
        # fabric opens slightly wider toward the bottom and leans a bit outward
        w = width * (0.86 + 0.20 * v)
        xc = x_edge + side * (0.11 * v)
        fold_amp = 0.050 + 0.022 * v
        for iu in range(nu + 1):
            u = iu / nu - 0.5
            x = xc + u * w
            y = y0 + fold_amp * math.sin(u * 2.0 * math.pi * 3.0 + 0.5 * v) \
                + 0.020 * math.sin(u * 2.0 * math.pi * 5.0 + 1.7)
            # pinch gathers near the rod
            if iz == 0:
                x = xc + u * w * 0.80
            verts.append((x, y, z))
    faces = []
    row = nu + 1
    for iz in range(nz):
        for iu in range(nu):
            a = iz * row + iu
            faces.append((a, a + 1, a + row + 1, a + row))
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.update()
    ob = finish_mesh(me, name, coll, mat, smooth=True)
    sol = ob.modifiers.new('Solidify', 'SOLIDIFY'); sol.thickness = 0.050; sol.offset = 0.0
    sub = ob.modifiers.new('Subsurf', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    return ob


def build_shelf(coll, mats):
    zs = 2.36
    cxs = SHELF_CX
    sx0, sx1 = cxs - 1.20, cxs + 1.20
    ys = -5.38
    clay_box('Shelf_Board', (sx1 - sx0, 0.46, 0.14), (cxs, ys, zs - 0.07), coll, mats['tv_wood'],
             bevel=0.055, segs=3, cuts=3, wobble=0.007, freq=0.35, seed=111.0)
    for i, bx in enumerate([sx0 + 0.28, sx1 - 0.28]):
        clay_box(f'Shelf_Bracket_{i}', (0.11, 0.34, 0.36), (bx, -5.54, zs - 0.30), coll,
                 mats['tv_wood_dark'], bevel=0.04, segs=2, cuts=2, wobble=0.008, seed=112 + i)
        clay_box(f'Shelf_BracketFoot_{i}', (0.14, 0.40, 0.10), (bx, -5.47, zs - 0.14), coll,
                 mats['tv_wood_dark'], bevel=0.035, segs=2, cuts=2, wobble=0.006, seed=114 + i)
    top = zs
    # books: three stacked, slightly askew
    bx, by = cxs - 0.70, -5.36
    specs = [('Book_Teal', mats['book_teal'], 0.82, 0.42, 0.12, -0.07),
             ('Book_Mustard', mats['book_mustard'], 0.76, 0.39, 0.10, 0.05),
             ('Book_Rust', mats['book_rust'], 0.70, 0.36, 0.11, -0.03)]
    z = top
    for i, (nm, mat, bw, bd, bh, yaw) in enumerate(specs):
        clay_box(f'Shelf_{nm}', (bw, bd, bh), (bx + i * 0.015, by, z + bh / 2.0), coll, mat,
                 bevel=0.035, segs=2, cuts=2, wobble=0.008, seed=120 + i,
                 rot=(0.0, 0.0, yaw))
        clay_box(f'Shelf_{nm}_Pages', (bw * 0.90, bd * 0.94, bh * 0.56), (bx + i * 0.015, by - 0.015, z + bh / 2.0),
                 coll, mats['paper'], bevel=0.02, segs=2, cuts=1, wobble=0.004, seed=124 + i,
                 rot=(0.0, 0.0, yaw))
        z += bh + 0.006
    # tiny cactus in a terracotta pot
    cx, cy = cxs + 0.86, -5.35
    clay_blob('Shelf_Pot', (0.215, 0.215, 0.215), (cx, cy, top + 0.20), coll, mats['terracotta'],
              e1=0.60, e2=0.78, nu=28, nv=14, wobble=0.012, seed=131.0)
    clay_blob('Shelf_PotRim', (0.235, 0.235, 0.060), (cx, cy, top + 0.405), coll, mats['terracotta'],
              e1=0.55, e2=0.80, nu=28, nv=12, wobble=0.009, seed=132.0)
    clay_blob('Shelf_Cactus', (0.135, 0.125, 0.255), (cx, cy, top + 0.69), coll, mats['cactus'],
              e1=0.90, e2=0.92, nu=26, nv=16, wobble=0.012, seed=133.0)
    clay_blob('Shelf_CactusArmA', (0.070, 0.068, 0.150), (cx + 0.185, cy, top + 0.70), coll,
              mats['cactus'], e1=0.92, e2=0.92, nu=18, nv=12, wobble=0.009, seed=134.0,
              rot=(0.0, math.radians(38.0), 0.0))
    clay_blob('Shelf_CactusArmB', (0.060, 0.060, 0.125), (cx - 0.155, cy, top + 0.61), coll,
              mats['cactus'], e1=0.92, e2=0.92, nu=18, nv=12, wobble=0.009, seed=135.0,
              rot=(0.0, math.radians(-42.0), 0.0))
    clay_blob('Shelf_CactusArmA2', (0.052, 0.052, 0.105), (cx + 0.255, cy, top + 0.825), coll,
              mats['cactus'], e1=0.95, e2=0.95, nu=18, nv=12, wobble=0.008, seed=136.0,
              rot=(0.0, math.radians(8.0), 0.0))
    clay_blob('Shelf_Flower', (0.068, 0.068, 0.052), (cx - 0.01, cy, top + 0.955), coll,
              mats['flower'], e1=0.8, e2=0.8, nu=18, nv=10, wobble=0.010, seed=137.0)
    clay_blob('Shelf_FlowerCentre', (0.032, 0.032, 0.030), (cx - 0.01, cy, top + 0.995), coll,
              mats['rug_mustard'], e1=0.9, e2=0.9, nu=14, nv=8, wobble=0.004, seed=138.0)
    build_lava_lamp(coll, mats, (cxs - 0.03, -5.32, top))


def build_lava_lamp(coll, mats, origin):
    ox, oy, oz = origin
    clay_blob('LavaLamp_Base', (0.270, 0.270, 0.185), (ox, oy, oz + 0.15), coll, mats['lava_base'],
              e1=0.62, e2=0.85, nu=30, nv=14, wobble=0.012, seed=141.0,
              taper=lambda x, y, z: (x * (1.0 - 0.10 * (z / 0.185)), y * (1.0 - 0.10 * (z / 0.185)), z))
    clay_blob('LavaLamp_BaseCollar', (0.235, 0.235, 0.045), (ox, oy, oz + 0.30), coll, mats['lava_base'],
              e1=0.55, e2=0.85, nu=26, nv=10, wobble=0.008, seed=142.0)
    clay_blob('LavaLamp_Liquid', (0.205, 0.205, 0.500), (ox, oy, oz + 0.79), coll, mats['lava_liquid'],
              e1=0.82, e2=1.0, nu=34, nv=20, wobble=0.014, seed=143.0)
    # glowing wax blobs, layered just proud of the glass front so they read clearly
    blobs = [(0.020, 0.190, 0.25, 0.105, 0.045, 0.155),
             (-0.070, 0.188, 0.44, 0.085, 0.040, 0.115),
             (0.055, 0.186, 0.70, 0.095, 0.042, 0.135),
             (-0.030, 0.184, 0.94, 0.070, 0.038, 0.090),
             (0.045, 0.178, 1.10, 0.050, 0.032, 0.065)]
    for i, (dx, dy, dz, rx, ry, rz) in enumerate(blobs):
        clay_blob(f'LavaLamp_Wax_{i}', (rx, ry, rz), (ox + dx, oy + dy, oz + 0.25 + dz * 0.86),
                  coll, mats['lava_wax'], e1=0.95, e2=0.90, nu=24, nv=14,
                  wobble=0.014, seed=150.0 + i, rot=(0.0, 0.15 * (i - 2), 0.0))
    clay_blob('LavaLamp_Cap', (0.165, 0.165, 0.085), (ox, oy, oz + 1.30), coll, mats['lava_cap'],
              e1=0.60, e2=0.85, nu=26, nv=12, wobble=0.008, seed=144.0)
    clay_blob('LavaLamp_CapTip', (0.070, 0.070, 0.060), (ox, oy, oz + 1.375), coll, mats['lava_base'],
              e1=0.8, e2=0.8, nu=18, nv=10, wobble=0.006, seed=145.0)


# ---------------------------------------------------------------------------
# Braided rug
# ---------------------------------------------------------------------------

def build_rug(scene, mats):
    coll = cs.new_collection('Rug', scene)
    cx, cy, _ = RUG_CENTER
    colors = ['rug_indigo', 'rug_cream', 'rug_rust', 'rug_mustard', 'rug_teal',
              'rug_cream', 'rug_plum', 'rug_rust', 'rug_teal', 'rug_cream',
              'rug_mustard', 'rug_teal', 'rug_cream', 'rug_rust']
    n = len(colors)
    r_outer = 1.0
    dr = 1.0 / (n - 0.15)
    tube_rad = dr * 0.535
    tube_h = 0.050
    for i, key in enumerate(colors):
        f = 1.0 - i / (n - 0.15)
        if f < 0.16:
            break
        ring_x = RUG_RX * f
        ring_y = RUG_RY * f
        blob_ring(f'Rug_Coil_{i:02d}', cx, cy, ring_x, ring_y, tube_rad * 1.35,
                  tube_h, 0.058, coll, mats[key], n_theta=200, n_phi=12,
                  wobble=0.035 + 0.008 * (i % 3), phase=0.63 * i, seed=i * 2.7)
    # center pad
    clay_blob('Rug_CentrePad', (0.40, 0.34, 0.065), (cx, cy, 0.052), coll, mats['rug_cream'],
              e1=0.30, e2=0.96, nu=60, nv=12, wobble=0.008, seed=171.0, rot=(0, 0, 0.3))
    return coll


def blob_ring(name, cx, cy, rx, ry, tube_rad, tube_h, z0, coll, mat,
              n_theta=180, n_phi=12, wobble=0.03, phase=0.0, seed=0.0):
    verts = []
    for i in range(n_theta):
        th = 2.0 * math.pi * i / n_theta
        wr = 1.0 + (wobble / max(rx, 0.1)) * (0.52 * math.sin(3.0 * th + phase + seed) +
                                              0.30 * math.sin(5.0 * th + 1.7 * phase + 0.4) +
                                              0.18 * math.sin(2.0 * th + 0.7 * seed))
        xc = cx + rx * wr * math.cos(th)
        yc = cy + ry * wr * math.sin(th)
        zc = z0 + 0.010 * math.sin(2.0 * th + phase * 1.3) + 0.006 * math.sin(4.0 * th + seed)
        # radial direction of the ellipse
        nx = math.cos(th) * ry
        ny = math.sin(th) * rx
        nl = math.hypot(nx, ny) or 1.0
        nx /= nl; ny /= nl
        for k in range(n_phi):
            ph = 2.0 * math.pi * k / n_phi
            cr = tube_rad * (1.0 + 0.05 * math.sin(3.0 * th + 2.0 * ph + phase)) * math.cos(ph)
            cz = tube_h * (1.0 + 0.05 * math.sin(2.0 * th + ph + seed)) * math.sin(ph)
            verts.append((xc + nx * cr, yc + ny * cr, zc + cz))
    faces = []
    for i in range(n_theta):
        i2 = (i + 1) % n_theta
        for k in range(n_phi):
            k2 = (k + 1) % n_phi
            faces.append((i * n_phi + k, i2 * n_phi + k, i2 * n_phi + k2, i * n_phi + k2))
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.update()
    return finish_mesh(me, name, coll, mat, smooth=True)


# ---------------------------------------------------------------------------
# Television (built in local space; local +Y = back/camera side, -Y = screen)
# ---------------------------------------------------------------------------

def build_tv(scene, mats):
    coll = cs.new_collection('TV_Set', scene)
    root = bpy.data.objects.new('TV_Root', None)
    coll.objects.link(root)
    root.empty_display_size = 0.5

    W, H, D = 4.50, 3.35, 1.25
    base_h = 0.14
    zc = base_h + H / 2.0
    top_z = base_h + H
    # wood cabinet
    clay_box('TV_Cabinet', (W, D, H), (0.0, 0.0, zc), coll, mats['tv_wood'],
             bevel=0.22, segs=4, cuts=2, wobble=0.006, freq=0.25, seed=201.0, parent=root)
    # little tapered feet, two visible from behind
    for i, (fx, fy) in enumerate([(-1.65, 0.42), (1.65, 0.42), (-1.65, -0.42), (1.65, -0.42)]):
        clay_blob(f'TV_Foot_{i}', (0.19, 0.19, 0.10), (fx, fy, 0.07), coll, mats['tv_wood_dark'],
                  e1=0.55, e2=0.8, nu=22, nv=10, wobble=0.010, seed=202 + i, parent=root,
                  taper=lambda x, y, z: (x * (1.0 - 0.24 * (z + 0.10) / 0.20),
                                         y * (1.0 - 0.24 * (z + 0.10) / 0.20), z))
    # top moulding lip
    clay_box('TV_TopLip', (W - 0.14, D - 0.10, 0.12), (0.0, 0.0, top_z + 0.025), coll, mats['tv_wood'],
             bevel=0.055, segs=3, cuts=2, wobble=0.004, freq=0.30, seed=203.0, parent=root)

    # CRT rear housing: tapered rounded shell
    hw, hh, hd = 3.62, 2.98, 1.96
    housing = clay_box('TV_RearHousing', (hw, hd, hh), (0.0, 0.33 + hd / 2.0 - 0.02, 0.22 + hh / 2.0),
                       coll, mats['tv_shell'], bevel=0.30, segs=5, cuts=2,
                       wobble=0.0, freq=0.30, seed=204.0, parent=root)

    # taper the housing toward the back (local +Y)
    y_min = 0.33 - 0.02
    y_max = y_min + hd
    z_mid = 0.22 + hh / 2.0
    for v in housing.data.vertices:
        t = max(0.0, min(1.0, (v.co.y - y_min) / hd))
        # smooth taper from full width at the cabinet to ~0.78 at the back
        f = 1.0 - 0.22 * (t * t * (3.0 - 2.0 * t)) - 0.03 * t
        v.co.x *= f
        v.co.z = z_mid + (v.co.z - z_mid) * f
    housing.data.update()

    back_y = y_max + 0.015
    z_back = z_mid
    # raised perimeter rim on the back panel
    rim_w, rim_top, rim_bot = 2.74, 2.93, 0.93
    rim_zc = (rim_top + rim_bot) / 2.0
    rim_h = rim_top - rim_bot
    clay_box('TV_BackRim_Top', (rim_w, 0.075, 0.085), (0.0, back_y, rim_top), coll, mats['tv_shell'],
             bevel=0.035, segs=2, cuts=2, wobble=0.007, seed=211.0, parent=root)
    clay_box('TV_BackRim_Bottom', (rim_w, 0.075, 0.085), (0.0, back_y, rim_bot), coll, mats['tv_shell'],
             bevel=0.035, segs=2, cuts=2, wobble=0.007, seed=212.0, parent=root)
    for sgn in (-1.0, 1.0):
        clay_box(f'TV_BackRim_Side_{"R" if sgn > 0 else "L"}', (0.085, 0.075, rim_h),
                 (sgn * rim_w / 2.0, back_y, rim_zc), coll, mats['tv_shell'],
                 bevel=0.035, segs=2, cuts=2, wobble=0.007, seed=213.0 + sgn, parent=root)

    # ventilation slots: two columns of dark pressed grooves near upper back
    vent_z0 = 2.18
    for col, vx in enumerate((0.40, 0.86)):
        rows = 5 if col == 0 else 4
        for r in range(rows):
            clay_box(f'TV_Vent_{col}_{r}', (0.42, 0.055, 0.072),
                     (vx, back_y + 0.020, vent_z0 + r * 0.145), coll, mats['tv_vent'],
                     bevel=0.032, segs=2, cuts=1, wobble=0.004, freq=2.0, seed=220 + r + col * 7,
                     parent=root)

    # brand label + text
    lx, lz = -0.58, 2.46
    clay_box('TV_LabelPlate', (1.06, 0.060, 0.46), (lx, back_y + 0.030, lz), coll, mats['tv_label'],
             bevel=0.055, segs=3, cuts=2, wobble=0.006, seed=230.0, parent=root,
             rot=(0.0, math.radians(-2.5), 0.0))
    add_text('TV_LabelBrand', 'LUMO', 0.255, (lx + 0.13, back_y + 0.066, lz + 0.070),
             ROT_FACE_PLUS_Y, coll, mats['ink'], parent=root, extrude=0.007, bevel=0.002, spacing=1.06)
    add_text('TV_LabelSub', 'COLOR 12  ·  SOLID STATE', 0.058, (lx + 0.10, back_y + 0.062, lz - 0.110),
             ROT_FACE_PLUS_Y, coll, mats['ink'], parent=root, extrude=0.004, bevel=0.001, bold=False,
             spacing=1.04)
    # little coral accent dot on the label
    clay_blob('TV_LabelDot', (0.050, 0.030, 0.050), (lx - 0.385, back_y + 0.064, lz + 0.065), coll,
              mats['ink_red'], e1=0.9, e2=0.9, nu=16, nv=10, wobble=0.004, seed=231.0, parent=root)
    # screws
    for i, (sx, sz) in enumerate([(-1.22, 2.78), (1.22, 2.80), (-1.22, 1.10), (1.22, 1.08)]):
        clay_blob(f'TV_Screw_{i}', (0.055, 0.030, 0.055), (sx, back_y + 0.035, sz), coll,
                  mats['tv_vent'], e1=0.55, e2=0.85, nu=18, nv=8, wobble=0.003, seed=232 + i,
                  parent=root)
        clay_box(f'TV_ScrewSlot_{i}', (0.075, 0.020, 0.018), (sx, back_y + 0.062, sz), coll,
                 mats['brass'], bevel=0.008, segs=1, cuts=0, wobble=0.0, parent=root,
                 rot=(0.0, 0.6 * i, 0.0))

    # power socket + plug at lower right of back panel
    clay_blob('TV_PowerSocket', (0.15, 0.045, 0.15), (0.88, back_y + 0.03, 1.46), coll,
              mats['tv_vent'], e1=0.5, e2=0.85, nu=22, nv=10, wobble=0.004, seed=240.0,
              parent=root)
    clay_blob('TV_PowerPlug', (0.115, 0.095, 0.095), (0.88, back_y + 0.085, 1.46), coll,
              mats['rubber'], e1=0.6, e2=0.7, nu=20, nv=10, wobble=0.006, seed=241.0, parent=root)

    # --- front face (for completeness; hidden from the hero camera) -----------
    clay_box('TV_FrontBezel', (3.86, 0.10, 2.72), (0.0, -D / 2.0 - 0.02, 1.92), coll,
             mats['tv_front'], bevel=0.16, segs=3, cuts=2, wobble=0.012, seed=250.0, parent=root)
    clay_blob('TV_Screen', (1.68, 0.065, 1.10), (0.0, -D / 2.0 - 0.075, 1.96), coll,
              mats['screen'], e1=0.34, e2=0.44, nu=44, nv=18, wobble=0.006, seed=251.0, parent=root)
    for i, (kx, kz) in enumerate([(1.72, 2.42), (1.72, 2.05), (1.72, 1.68)]):
        clay_blob(f'TV_Knob_{i}', (0.105, 0.075, 0.105), (kx, -D / 2.0 - 0.065, kz), coll,
                  mats['brass'], e1=0.55, e2=0.9, nu=18, nv=10, wobble=0.004, seed=252 + i,
                  parent=root)
    for r in range(4):
        clay_box(f'TV_SpeakerSlot_{r}', (0.36, 0.045, 0.045), (1.72, -D / 2.0 - 0.070, 1.36 - r * 0.095),
                 coll, mats['tv_vent'], bevel=0.02, segs=1, cuts=1, wobble=0.003, seed=256 + r, parent=root)

    # --- rabbit-ear antenna ----------------------------------------------------
    clay_blob('TV_AntennaBase', (0.25, 0.20, 0.105), (0.0, 0.28, top_z + 0.085), coll,
              mats['tv_vent'], e1=0.55, e2=0.80, nu=26, nv=12, wobble=0.012, seed=260.0, parent=root)
    clay_blob('TV_AntennaKnuckle', (0.12, 0.11, 0.10), (0.0, 0.28, top_z + 0.17), coll,
              mats['antenna'], e1=0.8, e2=0.8, nu=20, nv=10, wobble=0.008, seed=261.0, parent=root)
    left_pts = [(0.0, 0.28, top_z + 0.16), (-0.34, 0.34, top_z + 0.92),
                (-0.92, 0.44, top_z + 1.66), (-1.48, 0.48, top_z + 2.26)]
    right_pts = [(0.0, 0.28, top_z + 0.16), (0.30, 0.20, top_z + 0.86),
                 (0.80, 0.10, top_z + 1.50), (1.24, 0.02, top_z + 2.02)]
    clay_tube('TV_Antenna_L', left_pts, 0.036, coll, mats['antenna'], res=12, bevel_res=3,
              radii=[1.0, 0.92, 0.82, 0.74], parent=root)
    clay_tube('TV_Antenna_R', right_pts, 0.036, coll, mats['antenna'], res=12, bevel_res=3,
              radii=[1.0, 0.92, 0.82, 0.74], parent=root)
    for nm, tip in (('L', left_pts[-1]), ('R', right_pts[-1])):
        clay_blob(f'TV_AntennaTip_{nm}', (0.105, 0.105, 0.105), tip, coll, mats['btn_coral'],
                  e1=1.0, e2=1.0, nu=22, nv=14, wobble=0.010, seed=262.0 + (1 if nm == 'R' else 0),
                  parent=root)

    # --- TV remote resting on top (seen from behind) ---------------------------
    remote = bpy.data.objects.new('TV_RemoteRoot', None)
    coll.objects.link(remote)
    remote.parent = root
    remote.location = (-1.02, -0.10, top_z + 0.175)
    remote.rotation_euler = (0.0, 0.0, math.radians(29.0))
    clay_box('TV_Remote', (0.40, 1.04, 0.125), (0.0, 0.0, 0.0), coll, mats['cart_body'],
             bevel=0.052, segs=3, cuts=2, wobble=0.007, freq=0.5, seed=270.0, parent=remote)
    clay_blob('TV_RemotePower', (0.070, 0.070, 0.040), (0.0, -0.355, 0.078), coll, mats['btn_coral'],
              e1=0.55, e2=0.88, nu=18, nv=10, wobble=0.004, seed=271.0, parent=remote)
    cols = [mats['btn_mustard'], mats['trim'], mats['console_deck'], mats['btn_mustard']]
    for r in range(4):
        for cidx, xb in enumerate((-0.085, 0.085)):
            clay_blob(f'TV_RemoteBtn_{r}_{cidx}', (0.050, 0.050, 0.032),
                      (xb, -0.18 + r * 0.145, 0.074), coll, cols[(r + cidx) % 4],
                      e1=0.58, e2=0.88, nu=16, nv=8, wobble=0.003,
                      seed=272 + r * 2 + cidx, parent=remote)

    root.location = TV_POS
    root.rotation_euler = (0.0, 0.0, TV_YAW)
    root.scale = (TV_SCALE, TV_SCALE, TV_SCALE)
    bpy.context.view_layer.update()
    return coll, root


# ---------------------------------------------------------------------------
# Console + cartridge + controller
# ---------------------------------------------------------------------------

def build_console(scene, mats):
    coll = cs.new_collection('Console', scene)
    root = bpy.data.objects.new('Console_Root', None)
    coll.objects.link(root)
    root.empty_display_size = 0.4

    W, D, H = 2.05, 1.10, 0.42
    zc = 0.22
    # dark wood plinth + cream shell
    clay_box('Console_Plinth', (W + 0.07, D + 0.06, 0.13), (0.0, 0.0, 0.065), coll,
             mats['console_base'], bevel=0.05, segs=3, cuts=3, wobble=0.010, seed=301.0, parent=root)
    clay_box('Console_Shell', (W, D, H), (0.0, 0.0, 0.11 + H / 2.0), coll, mats['shell_cream'],
             bevel=0.13, segs=4, cuts=3, wobble=0.008, freq=0.30, seed=302.0, parent=root)
    top = 0.11 + H  # 0.53
    # inset teal deck
    clay_box('Console_Deck', (W - 0.22, D - 0.24, 0.070), (0.0, 0.015, top - 0.005), coll,
             mats['console_deck'], bevel=0.055, segs=3, cuts=3, wobble=0.005, freq=0.4, seed=303.0, parent=root)
    deck_z = top + 0.030
    # front walnut strip with controller ports + switches
    clay_box('Console_FrontStrip', (W - 0.26, 0.085, 0.215), (0.0, D / 2.0 + 0.005, 0.33), coll,
             mats['console_base'], bevel=0.045, segs=3, cuts=2, wobble=0.006, seed=304.0, parent=root)
    for i, px in enumerate((-0.36, 0.30)):
        clay_blob(f'Console_PortRing_{i}', (0.125, 0.045, 0.125), (px, D / 2.0 + 0.050, 0.33), coll,
                  mats['brass'], e1=0.55, e2=0.9, nu=22, nv=10, wobble=0.004, seed=310 + i,
                  parent=root)
        clay_blob(f'Console_Port_{i}', (0.080, 0.035, 0.080), (px, D / 2.0 + 0.075, 0.33), coll,
                  mats['tv_vent'], e1=0.55, e2=0.9, nu=20, nv=10, wobble=0.003, seed=312 + i,
                  parent=root)
    clay_blob('Console_FrontPowerLed', (0.040, 0.026, 0.040), (0.86, D / 2.0 + 0.050, 0.365), coll,
              mats['led_green'], e1=0.8, e2=0.9, nu=16, nv=8, wobble=0.003, seed=314.0,
              parent=root)
    add_text('Console_FrontLabel', 'ORBIT', 0.055, (0.62, D / 2.0 + 0.050, 0.270),
             ROT_FACE_PLUS_Y, coll, mats['trim'], parent=root, extrude=0.004, bevel=0.001, spacing=1.15)

    # deck: cartridge slot + lip
    slot_x, slot_y = 0.28, -0.10
    clay_box('Console_CartSlot', (0.94, 0.21, 0.050), (slot_x, slot_y, deck_z + 0.010), coll,
             mats['tv_vent'], bevel=0.035, segs=2, cuts=2, wobble=0.004, seed=320.0, parent=root)
    clay_box('Console_CartLip', (0.94, 0.065, 0.085), (slot_x, slot_y - 0.115, deck_z + 0.030), coll,
             mats['shell_cream'], bevel=0.030, segs=2, cuts=2, wobble=0.005, seed=321.0, parent=root)
    for sgn in (-1.0, 1.0):
        clay_box(f'Console_CartLip_{"R" if sgn > 0 else "L"}', (0.070, 0.20, 0.075),
                 (slot_x + sgn * 0.455, slot_y, deck_z + 0.026), coll, mats['shell_cream'],
                 bevel=0.028, segs=2, cuts=1, wobble=0.004, seed=322 + sgn, parent=root)

    # chunky power + reset buttons and lamp on the left half of the deck
    clay_blob('Console_BtnPower', (0.155, 0.155, 0.085), (-0.63, 0.19, deck_z + 0.040), coll,
              mats['btn_coral'], e1=0.50, e2=0.86, nu=28, nv=12, wobble=0.008, seed=330.0, parent=root,
              rot=(math.radians(5.0), 0.0, 0.0))
    clay_blob('Console_BtnReset', (0.108, 0.108, 0.070), (-0.27, 0.19, deck_z + 0.034), coll,
              mats['btn_mustard'], e1=0.50, e2=0.86, nu=26, nv=12, wobble=0.007, seed=331.0, parent=root)
    # power LED and little speaker grooves
    clay_blob('Console_PowerLed', (0.040, 0.040, 0.030), (-0.63, -0.10, deck_z + 0.030), coll,
              mats['led_green'], e1=0.8, e2=0.9, nu=16, nv=8, wobble=0.003, seed=332.0, parent=root)
    for i in range(4):
        clay_box(f'Console_DeckGroove_{i}', (0.26, 0.032, 0.030),
                 (-0.31, -0.11 - i * 0.070, deck_z + 0.022), coll, mats['console_base'],
                 bevel=0.014, segs=1, cuts=1, wobble=0.003, seed=335 + i, parent=root)

    # tilting game cartridge (child empty so it can lean back)
    cart = bpy.data.objects.new('Cartridge_Root', None)
    coll.objects.link(cart); cart.parent = root
    cart.location = (slot_x, slot_y - 0.005, deck_z + 0.02)
    cart.rotation_euler = (math.radians(10.0), 0.0, 0.0)
    clay_box('Cartridge_Body', (0.80, 0.17, 0.86), (0.0, 0.0, 0.41), coll, mats['cart_body'],
             bevel=0.060, segs=3, cuts=3, wobble=0.010, seed=340.0, parent=cart)
    # grip ribs on top
    for i in range(3):
        clay_box(f'Cartridge_Rib_{i}', (0.42, 0.030, 0.030), (0.0, 0.085, 0.745 + i * 0.0 - 0.0 + 0.0),
                 coll, mats['cart_body'], bevel=0.012, segs=1, cuts=0, wobble=0.0, parent=cart)
        break
    clay_box('Cartridge_Label', (0.690, 0.045, 0.640), (0.0, 0.085, 0.42), coll, mats['cart_label'],
             bevel=0.045, segs=3, cuts=3, wobble=0.006, seed=341.0, parent=cart)
    # label art: sunset disc + stripes + title
    clay_blob('Cartridge_LabelSun', (0.088, 0.022, 0.088), (0.225, 0.112, 0.508), coll,
              mats['btn_mustard'], e1=0.9, e2=0.92, nu=22, nv=10, wobble=0.004, seed=342.0, parent=cart)
    clay_blob('Cartridge_LabelSunCut', (0.084, 0.022, 0.025), (0.225, 0.120, 0.502), coll,
              mats['btn_coral'], e1=0.6, e2=0.9, nu=18, nv=8, wobble=0.002, seed=343.0, parent=cart)
    for i in range(2):
        clay_box(f'Cartridge_LabelStripe_{i}', (0.14, 0.024, 0.030),
                 (0.225, 0.116, 0.468 - i * 0.046), coll, mats['btn_coral'],
                 bevel=0.013, segs=1, cuts=1, wobble=0.002, seed=344 + i, parent=cart)
    add_text('Cartridge_TitleA', 'MOON', 0.112, (-0.100, 0.118, 0.558), ROT_FACE_PLUS_Y,
             coll, mats['ink'], parent=cart, extrude=0.006, bevel=0.001, spacing=1.03)
    add_text('Cartridge_TitleB', 'HOPPER', 0.076, (-0.100, 0.118, 0.438), ROT_FACE_PLUS_Y,
             coll, mats['ink'], parent=cart, extrude=0.005, bevel=0.001, spacing=1.03)
    add_text('Cartridge_Tiny', '8-BIT SPACE JUMP', 0.036, (-0.095, 0.118, 0.290), ROT_FACE_PLUS_Y,
             coll, mats['ink_red'], parent=cart, extrude=0.003, bevel=0.0008, bold=False, spacing=1.05)
    clay_box('Cartridge_BottomBand', (0.70, 0.035, 0.085), (0.0, 0.092, 0.115), coll, mats['btn_coral'],
             bevel=0.025, segs=2, cuts=2, wobble=0.004, seed=345.0, parent=cart)

    root.location = CONSOLE_POS
    root.rotation_euler = (0.0, 0.0, CONSOLE_YAW)
    bpy.context.view_layer.update()
    return coll, root, cart


def build_controller(scene, mats, pip_root):
    coll = cs.new_collection('Controller', scene)
    root = bpy.data.objects.new('Controller_Root', None)
    coll.objects.link(root)
    root.empty_display_size = 0.25
    # held in front of Pip's belly, buttons tilted up toward his face
    root.parent = pip_root
    root.location = (0.0, -1.04, 1.19)
    root.rotation_euler = (math.radians(24.0), 0.0, math.radians(0.0))

    # chunky pad body + soft grips
    clay_blob('Pad_Body', (0.625, 0.315, 0.135), (0.0, 0.0, 0.0), coll, mats['pad_shell'],
              e1=0.45, e2=0.46, nu=52, nv=22, wobble=0.010, freq=1.6, seed=401.0, parent=root)
    for sgn, side in ((1.0, 'L'), (-1.0, 'R')):
        clay_blob(f'Pad_Grip_{side}', (0.155, 0.195, 0.125),
                  (sgn * 0.435, 0.190, -0.035), coll, mats['pad_shell'],
                  e1=0.80, e2=0.82, nu=26, nv=14, wobble=0.008, seed=402 + sgn, parent=root,
                  rot=(0.0, 0.0, math.radians(-sgn * 14.0)))
    # D-pad (left)
    for nm, sz in (('H', (0.300, 0.105, 0.062)), ('V', (0.105, 0.300, 0.062))):
        clay_box(f'Pad_DPad_{nm}', sz, (-0.275, -0.015, 0.132), coll, mats['tv_vent'],
                 bevel=0.035, segs=3, cuts=2, wobble=0.004, seed=405.0, parent=root)
    # A / B buttons (right)
    clay_blob('Pad_BtnA', (0.082, 0.082, 0.050), (0.385, 0.055, 0.138), coll, mats['btn_coral'],
              e1=0.55, e2=0.88, nu=24, nv=12, wobble=0.005, seed=410.0, parent=root)
    clay_blob('Pad_BtnB', (0.082, 0.082, 0.050), (0.225, -0.060, 0.138), coll, mats['btn_mustard'],
              e1=0.55, e2=0.88, nu=24, nv=12, wobble=0.005, seed=411.0, parent=root)
    add_text('Pad_BtnALetter', 'A', 0.070, (0.382, 0.052, 0.186), (0.0, 0.0, 0.0),
             coll, mats['cart_label'], parent=root, extrude=0.003, bevel=0.0008,
             flat_upright=True)
    add_text('Pad_BtnBLetter', 'B', 0.070, (0.222, -0.063, 0.186), (0.0, 0.0, 0.0),
             coll, mats['ink'], parent=root, extrude=0.003, bevel=0.0008,
             flat_upright=True)
    # start / select pills
    for i, px in enumerate((-0.075, 0.075)):
        clay_box(f'Pad_Pill_{i}', (0.115, 0.050, 0.040), (px, 0.185, 0.128), coll, mats['tv_vent'],
                 bevel=0.022, segs=2, cuts=2, wobble=0.003, seed=415 + i, parent=root,
                 rot=(0.0, 0.0, math.radians(20.0 if i else -20.0)))
    # centre power LED + tiny brand emboss
    clay_blob('Pad_Led', (0.026, 0.026, 0.022), (0.0, -0.135, 0.134), coll, mats['led_green'],
              e1=0.8, e2=0.9, nu=14, nv=8, wobble=0.002, seed=418.0, parent=root)
    # cable strain relief at the top edge (local -Y is the cable side)
    clay_blob('Pad_CableBoot', (0.060, 0.110, 0.055), (0.0, -0.320, 0.010), coll, mats['rubber'],
              e1=0.7, e2=0.7, nu=18, nv=10, wobble=0.004, seed=419.0, parent=root)
    bpy.context.view_layer.update()
    return coll, root


# ---------------------------------------------------------------------------
# Cables, lights, camera, FX
# ---------------------------------------------------------------------------

def build_cables(scene, mats, pip_root, controller_root, console_root, tv_root):
    coll = cs.new_collection('Cables', scene)
    bpy.context.view_layer.update()
    M_pad = controller_root.matrix_world.copy()
    M_con = console_root.matrix_world.copy()
    M_tv = tv_root.matrix_world.copy()

    p0 = M_pad @ Vector((0.0, -0.41, 0.0))
    port = M_con @ Vector((-0.36, 0.68, 0.33))
    # hand-laid path: off the top of the pad, down to the rug, a lazy run across
    # to the console and one loose coil before climbing into player-1's port
    pts = [
        p0,
        p0 + Vector((-0.16, 0.02, -0.16)),
        p0 + Vector((-0.42, -0.02, -0.58)),
        Vector((-1.38, -1.34, 0.155)),
        Vector((-1.86, -1.44, 0.150)),
        Vector((-2.38, -1.52, 0.148)),
        Vector((-2.82, -1.40, 0.148)),
        Vector((-3.04, -1.10, 0.150)),
        Vector((-2.98, -0.74, 0.150)),
        Vector((-2.78, -0.48, 0.150)),
        Vector((-2.54, -0.44, 0.150)),
        Vector((-2.40, -0.66, 0.150)),
        Vector((-2.52, -0.88, 0.150)),
        Vector((-2.74, -0.84, 0.150)),
        Vector((-2.80, -0.58, 0.150)),
        Vector((-3.08, -0.28, 0.155)),
        port + Vector((0.30, 0.52, -0.10)),
        port + Vector((0.16, 0.28, -0.03)),
        port,
    ]
    clay_tube('Cable_Controller', pts, 0.032, coll, mats['rubber'], res=10, bevel_res=3,
              caps=True, order=4)

    # TV power cord: back socket down to the floor, then toward the skirting board
    t0 = M_tv @ Vector((0.88, 2.36, 1.46))
    tv_pts = [
        t0,
        t0 + Vector((0.10, 0.10, -0.24)),
        t0 + Vector((0.14, 0.20, -0.62)),
        M_tv @ Vector((0.95, 2.52, 0.10)),
        M_tv @ Vector((1.30, 2.90, 0.075)),
        Vector((5.10, 3.10, 0.08)),
        Vector((5.65, 1.20, 0.08)),
        Vector((5.70, -1.60, 0.075)),
        Vector((5.55, -4.40, 0.075)),
        Vector((5.20, -5.35, 0.11)),
    ]
    clay_tube('Cable_TVPower', tv_pts, 0.028, coll, mats['rubber'], res=10, bevel_res=3,
              caps=True, order=4)
    return coll


def add_area_light(name, location, target, coll, energy, color, size=2.0,
                   size_y=None, shape='RECTANGLE', spread=None):
    ld = bpy.data.lights.new(name + '_data', type='AREA')
    ld.shape = shape
    ld.size = size
    if size_y is not None:
        ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    if spread is not None:
        ld.spread = spread
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = Vector(location)
    cs.look_at(ob, target)
    return ob


def add_point_light(name, location, coll, energy, color, radius=0.4):
    ld = bpy.data.lights.new(name + '_data', type='POINT')
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = Vector(location)
    return ob


def add_spot_light(name, location, target, coll, energy, color, angle=55.0, blend=0.5, radius=0.4):
    ld = bpy.data.lights.new(name + '_data', type='SPOT')
    ld.energy = energy
    ld.color = color
    ld.spot_size = math.radians(angle)
    ld.spot_blend = blend
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = Vector(location)
    cs.look_at(ob, target)
    return ob


def build_lights_and_camera(scene, mats, tv_root, pip_root, controller_root):
    coll = cs.new_collection('Lighting', scene)
    cam_coll = cs.new_collection('Camera', scene)
    bpy.context.view_layer.update()
    M_tv = tv_root.matrix_world.copy()
    M_pip = pip_root.matrix_world.copy()
    face = M_pip @ Vector((0.0, -0.62, 2.02))

    # main CRT phosphor key: cool-aqua panel right in front of the hidden screen
    key_pos = M_tv @ Vector((0.10, -1.55, 2.35))
    add_area_light('Light_TVGlow_Key', key_pos, face, coll,
                   energy=1050.0, color=(0.06, 0.82, 1.0), size=2.00, size_y=1.25)

    # violet secondary spill from the upper-right of the screen
    add_area_light('Light_TVGlow_Violet', M_tv @ Vector((1.30, -1.25, 3.05)),
                   face + Vector((0.15, 0.0, -0.10)), coll, energy=430.0,
                   color=(0.50, 0.22, 1.0), size=1.05, size_y=0.80)
    # warm arcade highlight from the lower-left of the screen onto pad & belly
    add_area_light('Light_TVGlow_Warm', M_tv @ Vector((-1.15, -1.25, 1.30)),
                   M_pip @ Vector((0.0, -1.0, 1.15)), coll, energy=210.0,
                   color=(1.0, 0.58, 0.28), size=0.95, size_y=0.75)
    # faint electric-blue bounce on the camera side so the TV shell stays readable
    add_point_light('Light_TVSpill_Bounce', M_tv @ Vector((1.25, 3.25, 1.65)), coll,
                    energy=65.0, color=(0.34, 0.74, 1.0), radius=0.9)

    # warm back/rim light on Pip's shoulder and the wallpaper behind him
    add_area_light('Light_WarmRim', (-2.55, -4.65, 4.45), (-1.52, -2.06, 2.05), coll,
                   energy=650.0, color=(1.0, 0.48, 0.22), size=1.6, size_y=1.4)
    # cool moon backlight through the arched window
    add_area_light('Light_MoonWindow', (WIN_CX + 0.10, -5.22, 3.22), (-1.42, -2.0, 1.55), coll,
                   energy=180.0, color=(0.32, 0.50, 1.0), size=1.40, size_y=1.30)
    # very soft camera-side fill so shadows keep a little detail
    add_area_light('Light_RoomFill', (2.2, 4.6, 5.2), (-0.7, -1.8, 1.45), coll,
                   energy=14.0, color=(0.34, 0.48, 0.85), size=5.0, shape='DISK')
    # warm accent from the lava lamp
    add_point_light('Light_LavaGlow', (SHELF_CX - 0.03, -4.92, 3.16), coll, energy=26.0,
                    color=(1.0, 0.42, 0.22), radius=0.55)

    cam = cs.make_camera('Cam_PipArcade', CAM_LOC, CAM_TARGET, cam_coll, lens=CAM_LENS,
                         dof_target=(-1.35, -1.95, 1.90), fstop=5.6)
    scene.camera = cam
    return coll, cam


def build_haze(scene):
    coll = cs.new_collection('FX', scene)
    mat = make_volume_material(density=0.011, color=(0.58, 0.72, 0.95), aniso=0.50)
    ob = clay_box('FX_HazeVolume', (23.0, 23.0, 14.0), (0.0, 1.5, 6.5), coll, mat,
                  bevel=0.0, segs=1, cuts=0, wobble=0.0, smooth=False)
    ob.display_type = 'WIRE'
    return ob


# ---------------------------------------------------------------------------
# Compositor: a gentle bloom for bulbs, lava lamp and phosphor spill
# ---------------------------------------------------------------------------

def build_compositor(scene):
    """Add a subtle photographic bloom pass (Blender 5.x compositor node group)."""
    try:
        ng = bpy.data.node_groups.new('PipArcade_Comp', 'CompositorNodeTree')
        ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = ng.nodes.new('CompositorNodeRLayers'); rl.location = (-380, 0)
        gl = ng.nodes.new('CompositorNodeGlare'); gl.location = (-80, 0)
        out = ng.nodes.new('NodeGroupOutput'); out.location = (280, 0)
        gl.inputs['Type'].default_value = 'Bloom'
        gl.inputs['Quality'].default_value = 'High'
        gl.inputs['Threshold'].default_value = 0.85
        gl.inputs['Smoothness'].default_value = 0.35
        gl.inputs['Strength'].default_value = 0.26
        gl.inputs['Size'].default_value = 0.58
        gl.inputs['Saturation'].default_value = 1.0
        gl.inputs['Tint'].default_value = (1.0, 0.96, 0.92, 1.0)
        ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
        ng.links.new(gl.outputs['Image'], out.inputs['Image'])
        scene.compositing_node_group = ng
        scene.render.use_compositing = True
        return ng
    except Exception as exc:  # pragma: no cover
        print('[pip-arcade] compositor bloom skipped:', exc)
        scene.render.use_compositing = False
        return None


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def build_scene(opts):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Pip_Arcade'
    make_fonts()
    mats = make_materials()

    room_coll = build_room(scene, mats)
    rug_coll = build_rug(scene, mats)
    pip_root, pip_arm, pip_coll = append_pip(scene)
    tv_coll, tv_root = build_tv(scene, mats)
    con_coll, con_root, cart = build_console(scene, mats)
    ctl_coll, ctl_root = build_controller(scene, mats, pip_root)
    build_cables(scene, mats, pip_root, ctl_root, con_root, tv_root)
    light_coll, cam = build_lights_and_camera(scene, mats, tv_root, pip_root, ctl_root)
    orient_flat_texts(scene, cam)
    build_haze(scene)

    cs.setup_world(scene, color=(0.006, 0.010, 0.022), strength=0.12)
    cs.setup_render(scene, samples=224, res=(1920, 1080), exposure=0.10,
                    look='AgX - Medium High Contrast')
    # volume needs a little more scattering room
    scene.cycles.volume_bounces = 1
    scene.cycles.max_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.use_light_tree = True

    scene['project'] = 'clay-snails'
    scene['scene_title'] = "Pip's Late-Night Level"
    scene['character'] = 'Pip'
    scene['description'] = ('Pip sits on a braided rug in a dim clay game room, gripping a chunky '
                            'gamepad and staring at an old CRT television; camera perched behind the TV top.')
    build_compositor(scene)
    cn.stamp_scene(scene, asset_id='Pip_Arcade')
    cn.stamp_root(pip_root, asset_id='char_pip')
    for coll in scene.collection.children:
        cn.stamp_collection(coll, asset_id='Pip_Arcade')

    bpy.context.view_layer.update()
    print(f'[pip-arcade] built in {time.time() - t0:.1f}s; objects={len(bpy.data.objects)}')
    return scene, cam


def main():
    argv = sys.argv
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='save', choices=['save', 'preview', 'final'])
    ap.add_argument('--no-save', action='store_true')
    ap.add_argument('--samples', type=int, default=None)
    opts = ap.parse_args(args)

    scene, cam = build_scene(opts)
    if not opts.no_save:
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        print(f'[pip-arcade] saved {BLEND_PATH}')
    if opts.mode == 'preview':
        os.makedirs(BUILD_DIR, exist_ok=True)
        out = os.path.join(BUILD_DIR, 'preview.png')
        cs.render_view(scene, cam, out, res=(960, 540), samples=opts.samples or 32)
        print(f'[pip-arcade] preview -> {out}')
    elif opts.mode == 'final':
        os.makedirs(os.path.dirname(FINAL_PATH), exist_ok=True)
        cs.render_view(scene, cam, FINAL_PATH, res=(1920, 1080), samples=opts.samples or 224)
        print(f'[pip-arcade] final -> {FINAL_PATH}')


if __name__ == '__main__':
    main()
