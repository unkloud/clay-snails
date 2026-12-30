"""Build Wobble -- the silly clay penguin -- as a standalone model and asset.

Wobble is an original claymation comedy character inspired by the author's
penguin-onesie reference photos:

  * pear-shaped charcoal-black clay body with a big belly, short white legs
    and absurdly oversized lime-green cotton-slipper-like shoes (plump clay
    upper, rolled ankle collar, moss-green sole; no vents and no heel straps)
  * two puffy white shirt panels meeting behind a sculpted black satin tie
    (twill texture, real thickness, padded knot, pointed tip); the tie is merged
    straight into the Wobble_Body mesh as a second material slot, not a separate
    object
  * heart-shaped white face mask and mismatched googly eyes (one big dreamy
    eye, one small sceptical half-lidded eye) sitting directly on the white
    clay, mismatched eyebrows and a cheeky three-curl cowlick
  * a separate pair of thick black clay sunglasses (`prop_sunglasses`), worn
    on a dedicated `glasses` bone -- no black patches painted onto the face
  * a real penguin bill, not a pelican pouch: a short, tapered, slightly
    hooked bright orange-yellow upper mandible over a brighter yellow-orange
    lower mandible; the mouth is posed half-open in a crooked smirk (lower jaw
    dropped 8.5 deg and rolled 4 deg) with a dark maroon mouth lining and a
    coral tongue lolling out past the hook -- the `jaw` bone lets him chatter
    like a glib, smooth-talking huckster
  * both black flippers planted akimbo on the hips, tapering into soft paddle
    tips like real penguin flippers (no hands, no mittens, no fingers); the
    flippers and soft shoulder fillets are voxel-fused into the body mesh so
    the shoulder junction is one continuous seamless clay skin
  * a tiny teal fish clamped in the raised corner of the smirk (optional prop
    baked into the asset; the fish bone can flap it)
  * a little three-feather tail fan

Usage (inside Blender, from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_wobble.py -- --render all
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_wobble.py -- --render none
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_wobble.py -- --render hero --test

Options after `--`:
  --render none|hero|all   (default: hero)   --test (quick low-res previews)
  --no-save                (do not write Wobble.blend)
  --out PATH               (override .blend path; relative to clay-snails/)

Outputs:
  Wobble.blend (git-ignored, regenerate any time)
  renders/wobble_hero.png, wobble_front.png, wobble_threequarter.png,
  wobble_side.png, wobble_top.png, wobble_back.png, wobble_no_shades.png
  (plus _test_* for --test).  The `--render all` pass also renders a bonus
  `wobble_no_shades.png` hero with the separate sunglasses hidden, showing the
  clean white face mask and mismatched eyeballs.
"""
import bpy
import bmesh
import os
import sys
import math
import time
from mathutils import Vector, Euler, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import copyright_notice as cn
import sunglasses_studio as ssg


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def _make_tie_material(name='Clay_Tie_Wobble_Satin'):
    """Black satin necktie: deep ink colour, soft sheen, raised diagonal twill ribs."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (860, 60)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (520, 60)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    tex = nodes.new('ShaderNodeTexCoord')
    tex.location = (-1180, 80)

    # broad ink mottling (keeps it in the hand-made clay family)
    noise_a = nodes.new('ShaderNodeTexNoise')
    noise_a.location = (-940, 360)
    noise_a.inputs['Scale'].default_value = 3.4
    noise_a.inputs['Detail'].default_value = 4.0
    noise_a.inputs['Roughness'].default_value = 0.56
    noise_a.inputs['Distortion'].default_value = 0.32
    links.new(tex.outputs['Object'], noise_a.inputs['Vector'])

    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.location = (-650, 380)
    el = ramp.color_ramp.elements
    el[0].position = 0.33
    el[0].color = cs.hex_lin('#040507')
    el[1].position = 0.68
    el[1].color = cs.hex_lin('#232830')
    mid = el.new(0.50)
    mid.color = cs.hex_lin('#0E1116')
    links.new(noise_a.outputs['Fac'], ramp.inputs['Fac'])

    # diagonal satin twill ribs: sin((x + z) * freq + gentle noise warp)
    sep = nodes.new('ShaderNodeSeparateXYZ')
    sep.location = (-940, 20)
    links.new(tex.outputs['Object'], sep.inputs['Vector'])
    add_xz = nodes.new('ShaderNodeMath')
    add_xz.operation = 'ADD'
    add_xz.location = (-730, 20)
    links.new(sep.outputs['X'], add_xz.inputs[0])
    links.new(sep.outputs['Z'], add_xz.inputs[1])
    warp_mul = nodes.new('ShaderNodeMath')
    warp_mul.operation = 'MULTIPLY'
    warp_mul.location = (-730, -130)
    warp_mul.inputs[1].default_value = 0.16
    links.new(noise_a.outputs['Fac'], warp_mul.inputs[0])
    add_warp = nodes.new('ShaderNodeMath')
    add_warp.operation = 'ADD'
    add_warp.location = (-540, -40)
    links.new(add_xz.outputs[0], add_warp.inputs[0])
    links.new(warp_mul.outputs[0], add_warp.inputs[1])
    rib_freq = nodes.new('ShaderNodeMath')
    rib_freq.operation = 'MULTIPLY'
    rib_freq.location = (-360, -40)
    rib_freq.inputs[1].default_value = 168.0
    links.new(add_warp.outputs[0], rib_freq.inputs[0])
    rib_sin = nodes.new('ShaderNodeMath')
    rib_sin.operation = 'SINE'
    rib_sin.location = (-180, -40)
    links.new(rib_freq.outputs[0], rib_sin.inputs[0])

    # weave shading: rib crests slightly lighter than the valleys
    rib_ramp = nodes.new('ShaderNodeValToRGB')
    rib_ramp.location = (-360, 200)
    rel = rib_ramp.color_ramp.elements
    rel[0].position = 0.22
    rel[0].color = (0.76, 0.76, 0.78, 1.0)
    rel[1].position = 0.80
    rel[1].color = (1.12, 1.12, 1.14, 1.0)
    rib_to01 = nodes.new('ShaderNodeMath')
    rib_to01.operation = 'MULTIPLY_ADD'
    rib_to01.location = (-540, -210)
    rib_to01.inputs[1].default_value = 0.5
    rib_to01.inputs[2].default_value = 0.5
    links.new(rib_sin.outputs[0], rib_to01.inputs[0])
    links.new(rib_to01.outputs[0], rib_ramp.inputs['Fac'])
    mix_weave = nodes.new('ShaderNodeMixRGB')
    mix_weave.blend_type = 'MULTIPLY'
    mix_weave.location = (-80, 300)
    mix_weave.inputs['Fac'].default_value = 0.72
    links.new(ramp.outputs['Color'], mix_weave.inputs['Color1'])
    links.new(rib_ramp.outputs['Color'], mix_weave.inputs['Color2'])
    links.new(mix_weave.outputs['Color'], bsdf.inputs['Base Color'])

    # satin response
    bsdf.inputs['Roughness'].default_value = 0.33
    bsdf.inputs['Metallic'].default_value = 0.0
    cs._set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.56)
    cs._set_input(bsdf, ['IOR'], 1.50)
    cs._set_input(bsdf, ['Sheen Weight', 'Sheen'], 0.52)
    cs._set_input(bsdf, ['Sheen Roughness'], 0.44)
    cs._set_input(bsdf, ['Coat Weight', 'Clearcoat'], 0.22)
    cs._set_input(bsdf, ['Coat Roughness', 'Clearcoat Roughness'], 0.14)

    # bump chain: diagonal twill ribs, then fine clay grain
    bump_w = nodes.new('ShaderNodeBump')
    bump_w.location = (90, -150)
    bump_w.inputs['Strength'].default_value = 0.27
    bump_w.inputs['Distance'].default_value = 0.009
    links.new(rib_sin.outputs[0], bump_w.inputs['Height'])

    noise_f = nodes.new('ShaderNodeTexNoise')
    noise_f.location = (-360, -460)
    noise_f.inputs['Scale'].default_value = 165.0
    noise_f.inputs['Detail'].default_value = 2.6
    noise_f.inputs['Roughness'].default_value = 0.62
    noise_f.inputs['Distortion'].default_value = 0.15
    links.new(tex.outputs['Object'], noise_f.inputs['Vector'])
    bump_f = nodes.new('ShaderNodeBump')
    bump_f.location = (310, -260)
    bump_f.inputs['Strength'].default_value = 0.20
    bump_f.inputs['Distance'].default_value = 0.004
    links.new(noise_f.outputs['Fac'], bump_f.inputs['Height'])
    links.new(bump_w.outputs['Normal'], bump_f.inputs['Normal'])
    links.new(bump_f.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def make_wobble_materials():
    return {
        'body': cs.make_clay_material(
            'Clay_Body_Wobble_Charcoal', base_hex='#272C33', dark_hex='#13161A',
            light_hex='#3B424B', roughness=0.90, spec=0.28, sheen=0.22,
            coarse_bump=(4.8, 5.5, 0.56, 0.020),
            fine_bump=(125.0, 3.0, 0.46, 0.0065),
            color_noise_scale=3.2, fine_color_scale=26.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=2.3),
        'white': cs.make_clay_material(
            'Clay_Belly_Wobble_Snow', base_hex='#ECE7DC', dark_hex='#C6BEAF',
            light_hex='#FCF8F0', roughness=0.91, spec=0.23, sheen=0.22,
            coarse_bump=(6.4, 5.2, 0.58, 0.020),
            fine_bump=(150.0, 3.0, 0.48, 0.0060),
            color_noise_scale=3.4, fine_color_scale=28.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=6.7),
        'beak': cs.make_clay_material(
            'Clay_Beak_Wobble_Orange', base_hex='#F5A126', dark_hex='#C87616',
            light_hex='#FFC64C', roughness=0.60, spec=0.40, sheen=0.16,
            coarse_bump=(6.0, 5.0, 0.42, 0.014),
            fine_bump=(135.0, 2.8, 0.50, 0.0052),
            color_noise_scale=3.6, fine_color_scale=30.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=10.1),
        'beak_lower': cs.make_clay_material(
            'Clay_Beak_Wobble_Yellow', base_hex='#FFB62E', dark_hex='#DE8A1E',
            light_hex='#FFD35E', roughness=0.57, spec=0.42, sheen=0.18,
            coarse_bump=(6.0, 5.0, 0.38, 0.012),
            fine_bump=(135.0, 2.8, 0.48, 0.0050),
            color_noise_scale=3.6, fine_color_scale=30.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=12.6),
        'mouth': cs.make_clay_material(
            'Clay_Mouth_Wobble_Maroon', base_hex='#3A1519', dark_hex='#1E090C',
            light_hex='#5A2428', roughness=0.64, spec=0.28, sheen=0.10,
            coarse_bump=(8.0, 4.2, 0.34, 0.012),
            fine_bump=(135.0, 3.0, 0.42, 0.0050),
            color_noise_scale=3.8, fine_color_scale=30.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=14.8),
        'tongue': cs.make_clay_material(
            'Clay_Tongue_Wobble_Coral', base_hex='#D9666A', dark_hex='#A8434E',
            light_hex='#EE8C86', roughness=0.68, spec=0.36, sheen=0.18,
            coarse_bump=(7.0, 4.5, 0.40, 0.014),
            fine_bump=(140.0, 3.0, 0.45, 0.0050),
            color_noise_scale=3.6, fine_color_scale=30.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=18.4),
        'eye_white': cs.make_clay_material(
            'Clay_Eyes_Wobble_Eggshell', base_hex='#F1EDE4', dark_hex='#CEC7B9',
            light_hex='#FFFDF7', roughness=0.78, spec=0.32, sheen=0.15,
            coarse_bump=(8.0, 4.5, 0.30, 0.009),
            fine_bump=(150.0, 2.8, 0.40, 0.0050),
            color_noise_scale=5.0, fine_color_scale=44.0,
            ramp_positions=(0.36, 0.50, 0.64), seed_offset=20.2),
        'pupil': cs.make_clay_material(
            'Clay_Pupils_Wobble_Espresso', base_hex='#241C18', dark_hex='#130E0C',
            light_hex='#3D2E25', roughness=0.72, spec=0.34, sheen=0.08,
            coarse_bump=(9.0, 4.0, 0.28, 0.008),
            fine_bump=(130.0, 2.8, 0.38, 0.0040),
            color_noise_scale=6.0, fine_color_scale=52.0,
            ramp_positions=(0.36, 0.50, 0.64), seed_offset=22.6),
        'glint': cs.make_clay_material(
            'Clay_Glints_Wobble_White', base_hex='#FFFFFF', dark_hex='#E8E5DE',
            light_hex='#FFFFFF', roughness=0.55, spec=0.50, sheen=0.05,
            coarse_bump=(10.0, 3.0, 0.10, 0.004),
            fine_bump=(150.0, 2.0, 0.12, 0.0020),
            color_noise_scale=6.0, fine_color_scale=60.0,
            ramp_positions=(0.38, 0.50, 0.62), seed_offset=24.0),
        'clog': cs.make_clay_material(
            'Clay_Clogs_Wobble_Lime', base_hex='#7FA33E', dark_hex='#56722A',
            light_hex='#A4C25B', roughness=0.82, spec=0.32, sheen=0.12,
            coarse_bump=(6.8, 5.0, 0.42, 0.014),
            fine_bump=(130.0, 3.0, 0.50, 0.0050),
            color_noise_scale=3.2, fine_color_scale=26.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=26.5),
        'clog_dark': cs.make_clay_material(
            'Clay_Clogs_Wobble_Moss', base_hex='#3F5424', dark_hex='#293917',
            light_hex='#587230', roughness=0.86, spec=0.26, sheen=0.08,
            coarse_bump=(7.0, 5.0, 0.42, 0.012),
            fine_bump=(130.0, 3.0, 0.50, 0.0050),
            color_noise_scale=3.4, fine_color_scale=28.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=28.9),
        'fish': cs.make_clay_material(
            'Clay_Fish_Wobble_Teal', base_hex='#4B9DA4', dark_hex='#2E6B74',
            light_hex='#7BC2C2', roughness=0.86, spec=0.26, sheen=0.14,
            coarse_bump=(7.0, 5.0, 0.46, 0.014),
            fine_bump=(140.0, 3.0, 0.52, 0.0050),
            color_noise_scale=3.4, fine_color_scale=30.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=31.2),
        'fish_fin': cs.make_clay_material(
            'Clay_Fish_Wobble_Coral', base_hex='#E0784A', dark_hex='#B4532C',
            light_hex='#F09A67', roughness=0.86, spec=0.26, sheen=0.12,
            coarse_bump=(7.0, 5.0, 0.46, 0.014),
            fine_bump=(140.0, 3.0, 0.52, 0.0050),
            color_noise_scale=3.4, fine_color_scale=30.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=33.8),
        'tie': _make_tie_material(),
    }


# ---------------------------------------------------------------------------
# Character spec
# ---------------------------------------------------------------------------

WOBBLE = {
    'name': 'Wobble',
    # (z, half-width X, half-depth Y, centre Y) -- pear-shaped body + big head
    'body_keys': [
        (0.50, 0.16, 0.16, 0.02),
        (0.56, 0.42, 0.38, 0.01),
        (0.70, 0.60, 0.53, 0.00),
        (0.95, 0.72, 0.64, -0.01),
        (1.25, 0.79, 0.70, -0.02),
        (1.60, 0.77, 0.68, -0.02),
        (1.90, 0.68, 0.61, -0.01),
        (2.12, 0.58, 0.54, 0.00),
        (2.30, 0.55, 0.52, 0.00),
        (2.50, 0.63, 0.57, 0.00),
        (2.70, 0.66, 0.59, 0.00),
        (2.88, 0.62, 0.56, 0.00),
        (3.02, 0.53, 0.48, 0.00),
        (3.12, 0.38, 0.36, 0.00),
        (3.17, 0.12, 0.12, 0.00),
    ],
    'body_exp': 2.18,
    'body_res': (172, 96),
    'body_noise': (0.020, 1.45, 0.0062),
    'body_seed': 3.7,
    # white face mask (heart-shaped slab pressed on the head)
    'face_mask': {'cx': 0.0, 'cz': 2.68, 'half_w': 0.52, 'half_h': 0.455,
                  'thickness': 0.085, 'base_offset': 0.012, 'edge_frac': 0.32,
                  'seed': 12.0},
    # two white belly/shirt panels that meet behind the tie (the tie hides the seam)
    'belly': {'cx': 0.290, 'cz': 1.44, 'half_w': 0.300, 'half_h': 0.930,
              'p': 4.2, 'bottom_taper': 0.060, 'top_taper': 0.040},
    # sculpted necktie relief: (z, half_width, centre thickness, x_shift)
    # Built straight into Wobble_Body as a second material slot -- not a separate object.
    'tie': {
        'edge_off': 0.068, 'back_inset': 0.035, 'ridge': 0.006, 'ridge_w': 0.24,
        'n_per_seg': 6, 'n_u': 24, 'seed': 161.0,
        'keys': [
            (2.360, 0.050, 0.078, 0.000),   # top band, hidden behind the face plate
            (2.260, 0.098, 0.128, 0.000),
            (2.190, 0.112, 0.146, 0.000),   # chunky knot, hidden behind the bill
            (2.110, 0.080, 0.120, 0.000),
            (2.030, 0.062, 0.098, 0.000),   # cinch under the knot
            (1.860, 0.068, 0.102, 0.004),
            (1.640, 0.080, 0.110, 0.010),
            (1.380, 0.098, 0.118, 0.018),
            (1.120, 0.120, 0.124, 0.025),
            (0.940, 0.142, 0.128, 0.031),
            (0.840, 0.154, 0.126, 0.034),   # widest part of the blade
            (0.780, 0.136, 0.122, 0.036),
            (0.730, 0.100, 0.115, 0.037),
            (0.685, 0.056, 0.100, 0.038),
            (0.645, 0.018, 0.078, 0.038),   # pointed tip
        ],
    },
    # mismatched googly eyes: L = +X (character's left, viewer's right)
    'eyes': {
        'L': {'center': (0.255, None, 2.705), 'radii': (0.165, 0.152, 0.172),
              'front_drop': 0.178, 'pupil_off': (0.032, 0.040),
              'pupil_radii': (0.072, 0.040, 0.080),
              'glint_off': (-0.024, -0.030, 0.034), 'glint_radii': (0.022, 0.012, 0.024),
              'seed': 51.0},
        'R': {'center': (-0.255, None, 2.665), 'radii': (0.132, 0.125, 0.138),
              'front_drop': 0.172, 'pupil_off': (-0.018, -0.010),
              'pupil_radii': (0.060, 0.034, 0.066),
              'glint_off': (-0.016, -0.024, 0.028), 'glint_radii': (0.017, 0.010, 0.018),
              'seed': 53.0},
    },
    # clay eyelid caps: (tilt toward front deg, coverage half-angle deg)
    'eyelids': {
        'L': {'tilt_deg': 40.0, 'coverage_deg': 17.0, 'yaw_deg': 8.0, 'seed': 55.0},
        'R': {'tilt_deg': 28.0, 'coverage_deg': 55.0, 'yaw_deg': -10.0, 'seed': 57.0},
    },
    # thick clay eyebrows (x, z, radius in plane, radius thickness) on the mask
    'brows': {
        'L': [(0.115, 2.955, 0.030, 0.028), (0.225, 3.010, 0.052, 0.045),
              (0.355, 3.025, 0.055, 0.048), (0.475, 2.985, 0.036, 0.032)],
        'R': [(-0.475, 2.965, 0.032, 0.030), (-0.355, 2.930, 0.050, 0.044),
              (-0.225, 2.915, 0.050, 0.044), (-0.105, 2.930, 0.032, 0.028)],
    },
    'tufts': [
        [(0.010, 0.03, 3.05, 0.065, 0.065), (0.035, 0.01, 3.20, 0.070, 0.070),
         (0.115, -0.01, 3.31, 0.048, 0.046), (0.215, -0.02, 3.335, 0.018, 0.018)],
        [(0.105, 0.08, 3.04, 0.060, 0.060), (0.135, 0.06, 3.18, 0.058, 0.058),
         (0.110, 0.045, 3.30, 0.040, 0.040), (0.035, 0.035, 3.385, 0.016, 0.016)],
        [(-0.075, 0.075, 3.045, 0.055, 0.055), (-0.105, 0.055, 3.165, 0.052, 0.052),
         (-0.175, 0.04, 3.235, 0.036, 0.036), (-0.255, 0.03, 3.255, 0.015, 0.015)],
    ],
    # Real penguin bill, not a pelican pouch: a short, tapered, slightly hooked
    # wedge.  Upper mandible: (x, y, z, half-width X, half-height Z) -- dark horn.
    'beak_keys': [
        (0.000, -0.560, 2.562, 0.188, 0.116),
        (0.000, -0.690, 2.576, 0.212, 0.124),
        (0.006, -0.870, 2.564, 0.192, 0.108),
        (0.014, -1.050, 2.526, 0.158, 0.092),
        (0.024, -1.200, 2.458, 0.122, 0.076),
        (0.030, -1.305, 2.380, 0.088, 0.062),
        (0.030, -1.350, 2.300, 0.056, 0.053),
        (0.026, -1.322, 2.234, 0.024, 0.032),
    ],
    # Lower mandible (bright ochre) + dark mouth lining + coral tongue, authored
    # in the closed frame and rotated open / crooked by the smirk matrix below.
    'beak_lower_keys': [
        (0.000, -0.560, 2.446, 0.172, 0.070),
        (0.002, -0.710, 2.449, 0.198, 0.078),
        (0.008, -0.890, 2.438, 0.178, 0.070),
        (0.016, -1.058, 2.408, 0.146, 0.060),
        (0.024, -1.200, 2.358, 0.110, 0.051),
        (0.028, -1.295, 2.298, 0.076, 0.043),
        (0.028, -1.330, 2.246, 0.046, 0.030),
        (0.024, -1.308, 2.214, 0.017, 0.017),
    ],
    # Mouth lining and tongue are authored directly in the open smirk pose
    # (world coords, so they fill the gap / curl out in front of the hook).
    'mouth_keys': [
        (0.000, -0.560, 2.495, 0.158, 0.086),
        (0.004, -0.760, 2.470, 0.158, 0.086),
        (0.012, -0.960, 2.448, 0.135, 0.084),
        (0.020, -1.100, 2.408, 0.105, 0.084),
        (0.024, -1.200, 2.352, 0.075, 0.080),
        (0.028, -1.285, 2.300, 0.048, 0.072),
        (0.028, -1.350, 2.235, 0.016, 0.040),
    ],
    'tongue_keys': [
        (0.000, -0.640, 2.512, 0.072, 0.027),
        (0.005, -0.800, 2.492, 0.082, 0.028),
        (0.012, -0.960, 2.462, 0.078, 0.028),
        (0.020, -1.100, 2.405, 0.070, 0.027),
        (0.026, -1.200, 2.362, 0.066, 0.027),
        (0.030, -1.290, 2.305, 0.062, 0.026),
        (0.034, -1.390, 2.305, 0.055, 0.025),
        (0.038, -1.465, 2.348, 0.046, 0.023),
        (0.040, -1.505, 2.415, 0.030, 0.017),
        (0.040, -1.495, 2.462, 0.014, 0.010),
    ],
    # Default mouth pose: jaw dropped 8.5 deg, rolled 4 deg into a crooked smirk
    # (the -X corner near the fish lifts up).
    'jaw_hinge': (0.0, -0.560, 2.452),
    'jaw_open_deg': 8.5,
    'jaw_roll_deg': 4.0,
    'jaw_tail_closed': (0.024, -1.300, 2.238),
    # akimbo flippers: (x, y, z, thickness along Y, width in the arm plane)
    # Akimbo flippers: real penguin paddles, no hands / mittens / fingers.
    # (x, y, z, thickness along Y, width in the arm plane) from shoulder to tip.
    'flippers': {
        'L': [(0.550, -0.010, 1.980, 0.150, 0.210),
              (0.820, -0.040, 1.880, 0.160, 0.235),
              (1.070, -0.070, 1.680, 0.160, 0.240),
              (1.040, -0.190, 1.540, 0.150, 0.230),
              (0.860, -0.350, 1.460, 0.135, 0.200),
              (0.690, -0.500, 1.390, 0.115, 0.165),
              (0.565, -0.595, 1.320, 0.085, 0.115),
              (0.480, -0.642, 1.275, 0.045, 0.055)],
        'R': [(-0.550, -0.010, 1.960, 0.150, 0.210),
              (-0.820, -0.060, 1.840, 0.160, 0.235),
              (-1.060, -0.100, 1.610, 0.160, 0.240),
              (-1.030, -0.220, 1.480, 0.150, 0.230),
              (-0.855, -0.365, 1.400, 0.135, 0.200),
              (-0.690, -0.500, 1.330, 0.115, 0.165),
              (-0.565, -0.595, 1.255, 0.085, 0.115),
              (-0.480, -0.642, 1.210, 0.045, 0.055)],
    },
    # feet: clog local forward axis is -Y, local origin at the sole centre
    'feet': {
        'L': {'x': 0.300, 'y': 0.030, 'yaw_deg': 13.0, 'scale': 1.00},
        'R': {'x': -0.300, 'y': 0.030, 'yaw_deg': -17.0, 'scale': 0.94},
    },
    'legs': {
        'L': {'x': 0.300, 'seed': 71.0},
        'R': {'x': -0.300, 'seed': 73.0},
    },
    'tail': [
        [(0.000, 0.360, 0.660, 0.095, 0.070), (0.000, 0.560, 0.725, 0.105, 0.072),
         (0.000, 0.735, 0.805, 0.070, 0.050), (0.000, 0.825, 0.870, 0.022, 0.020)],
        [(0.085, 0.360, 0.645, 0.080, 0.058), (0.155, 0.540, 0.705, 0.080, 0.056),
         (0.205, 0.695, 0.785, 0.050, 0.040), (0.235, 0.765, 0.845, 0.017, 0.017)],
        [(-0.085, 0.360, 0.645, 0.080, 0.058), (-0.155, 0.540, 0.705, 0.080, 0.056),
         (-0.205, 0.695, 0.785, 0.050, 0.040), (-0.235, 0.765, 0.845, 0.017, 0.017)],
    ],
    # little teal fish poking out of the right side of the beak
    'fish': {
        'body_center': (-0.335, -0.905, 2.452), 'body_radii': (0.225, 0.072, 0.090),
        'body_rot': (0.05, 0.16, 0.06),
        'tail_upper': [(-0.547, -0.905, 2.484, 0.022, 0.046),
                       (-0.635, -0.910, 2.552, 0.020, 0.070),
                       (-0.735, -0.915, 2.632, 0.008, 0.022)],
        'tail_lower': [(-0.550, -0.905, 2.460, 0.022, 0.046),
                       (-0.650, -0.910, 2.434, 0.020, 0.066),
                       (-0.770, -0.915, 2.388, 0.008, 0.020)],
        'eye_center': (-0.198, -0.982, 2.428), 'eye_radii': (0.030, 0.020, 0.032),
        'pupil_center': (-0.208, -0.999, 2.432), 'pupil_radii': (0.014, 0.009, 0.015),
    },
    'materials': make_wobble_materials,
}


# ---------------------------------------------------------------------------
# Smooth body profile + surface queries
# ---------------------------------------------------------------------------

class BodyProfile:
    """Smoothed (z -> half-width, half-depth, y-centre) profile and front-surface query."""

    def __init__(self, keys, n=241, exp=2.18):
        self.zmin = keys[0][0]
        self.zmax = keys[-1][0]
        self.n = n
        self.exp = exp
        self.zs = [self.zmin + (self.zmax - self.zmin) * i / (n - 1) for i in range(n)]
        cols = [[], [], []]
        for z in self.zs:
            k = 0
            while k < len(keys) - 2 and z > keys[k + 1][0]:
                k += 1
            z0, z1 = keys[k][0], keys[k + 1][0]
            t = 0.0 if z1 == z0 else cs.clamp((z - z0) / (z1 - z0))
            for c in range(3):
                cols[c].append(cs.lerp(keys[k][c + 1], keys[k + 1][c + 1], t))
        sigma = 4.5
        rad = int(sigma * 3)

        def smooth(vals):
            out = []
            for i in range(len(vals)):
                s = 0.0
                ws = 0.0
                for off in range(-rad, rad + 1):
                    w = math.exp(-0.5 * (off / sigma) ** 2)
                    j = min(max(i + off, 0), len(vals) - 1)
                    s += vals[j] * w
                    ws += w
                out.append(s / ws)
            return out

        self.ws = [max(0.03, v) for v in smooth(cols[0])]
        self.ds = [max(0.03, v) for v in smooth(cols[1])]
        self.ycs = smooth(cols[2])

    def eval(self, z):
        u = cs.clamp((z - self.zmin) / (self.zmax - self.zmin)) * (self.n - 1)
        i = min(int(u), self.n - 2)
        t = u - i
        return (cs.lerp(self.ws[i], self.ws[i + 1], t),
                cs.lerp(self.ds[i], self.ds[i + 1], t),
                cs.lerp(self.ycs[i], self.ycs[i + 1], t))

    def front_y(self, x, z):
        w, d, yc = self.eval(z)
        q = cs.clamp(abs(x) / max(1e-6, w), 0.0, 0.995)
        return yc - d * (1.0 - q ** self.exp) ** (1.0 / self.exp)


# ---------------------------------------------------------------------------
# Generic mesh helpers
# ---------------------------------------------------------------------------

def _spline(keys, n_per_seg):
    """Catmull-Rom interpolation for equal-length tuples."""
    out = []
    pts = [tuple(k) for k in keys]
    dim = len(pts[0])
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        for s in range(n_per_seg):
            t = s / n_per_seg
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2.0 * p1[k]) + (-p0[k] + p2[k]) * t +
                       (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2 +
                       (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3)
                for k in range(dim)))
    out.append(pts[-1])
    return out


def _spline5(keys, n_per_seg):
    return _spline(keys, n_per_seg)


def build_sweep_ellipse(name, keys, collection, material, n_ref=(0.0, 1.0, 0.0),
                        n_per_seg=12, n_sides=20, wobble=0.035, seed=0.0,
                        noise_low=0.007, noise_fine=0.003, freq=2.4,
                        bulge_top=0.0, bottom_squash=1.0, attr_name=None):
    """Loft elliptical sections (rN along n_ref, rB = T x N) along a 5-tuple spline.

    keys: [(x, y, z, radius_N, radius_B), ...].  Optionally writes a POINT
    float attribute `attr_name` with the normalised arc-length (0..1).
    """
    chain = _spline5(keys, n_per_seg)
    centers = [Vector(p[:3]) for p in chain]
    rNs = [max(0.008, p[3]) for p in chain]
    rBs = [max(0.008, p[4]) for p in chain]
    n = len(centers)
    dist = [0.0]
    for i in range(1, n):
        dist.append(dist[-1] + (centers[i] - centers[i - 1]).length)
    total = max(1e-9, dist[-1])
    svals = [d / total for d in dist]

    verts = []
    prev_T, N = None, None
    for i in range(n):
        if i == 0:
            T = (centers[1] - centers[0]).normalized()
        elif i == n - 1:
            T = (centers[-1] - centers[-2]).normalized()
        else:
            T = (centers[i + 1] - centers[i - 1]).normalized()
        if N is None:
            ref = Vector(n_ref)
            N = ref - T * ref.dot(T)
            if N.length < 1e-4:
                N = T.cross(Vector((1.0, 0.0, 0.0)))
            N.normalize()
        else:
            q = prev_T.rotation_difference(T)
            N = q @ N
            N = (N - T * N.dot(T)).normalized()
        B = T.cross(N).normalized()
        prev_T = T
        for j in range(n_sides):
            a = 2.0 * math.pi * j / n_sides
            mod_n = 1.0 + wobble * math.sin(3.0 * a + 0.7 + i * 0.05) + \
                0.5 * wobble * math.sin(2.0 * a - 0.9 + i * 0.032)
            mod_b = 1.0 + wobble * math.sin(3.0 * a + 1.9 + i * 0.043) - \
                0.4 * wobble * math.sin(2.0 * a + 0.3 + i * 0.029)
            sa = math.sin(a)
            b_extra = 0.0
            if bulge_top and sa > 0.0:
                b_extra = bulge_top * (sa ** 3) * rBs[i]
            if bottom_squash != 1.0 and sa < 0.0:
                sa *= bottom_squash
            p = centers[i] + N * (math.cos(a) * rNs[i] * mod_n) + \
                B * (sa * rBs[i] * mod_b + b_extra)
            verts.append(tuple(p))
    faces = []
    for i in range(n - 1):
        for j in range(n_sides):
            a = i * n_sides + j
            b = i * n_sides + (j + 1) % n_sides
            c = (i + 1) * n_sides + (j + 1) % n_sides
            d = (i + 1) * n_sides + j
            faces.append((a, b, c, d))
    c0 = len(verts)
    verts.append(tuple(centers[0]))
    for j in range(n_sides):
        faces.append((c0, (j + 1) % n_sides, j))
    c1 = len(verts)
    base = (n - 1) * n_sides
    verts.append(tuple(centers[-1]))
    for j in range(n_sides):
        faces.append((c1, base + j, base + (j + 1) % n_sides))

    obj = cs.mesh_object(name, verts, faces, collection, material)
    if attr_name:
        attr = obj.data.attributes.new(attr_name, 'FLOAT', 'POINT')
        all_s = []
        for s in svals:
            all_s.extend([s] * n_sides)
        all_s.extend([0.0, 1.0])
        for i, s in enumerate(all_s):
            attr.data[i].value = s
    cs.add_surface_noise(obj, amp_low=noise_low, freq_low=freq,
                         amp_fine=noise_fine, freq_fine=freq * 2.8, seed=seed)
    return obj


def superellipse_shape(p, wobble_terms=()):
    def fn(th):
        c, s = math.cos(th), math.sin(th)
        base = (abs(c) ** p + abs(s) ** p) ** (-1.0 / p)
        wob = 1.0 + sum(a * math.sin(k * th + ph) for k, a, ph in wobble_terms)
        return base * wob
    return fn


def heart_face_shape(th):
    notch = 0.15 * math.exp(-(cs.wrap_pi(th - math.pi / 2.0) / 0.30) ** 2)
    chin = 0.05 * math.exp(-(cs.wrap_pi(th + math.pi / 2.0) / 0.45) ** 2)
    wob = 0.012 * math.sin(3.0 * th + 0.4) + 0.008 * math.sin(5.0 * th + 1.2)
    return 1.0 - notch + chin + wob


def build_body(name, profile, collection, material, n_z, n_phi, exp,
               noise=(0.020, 1.45, 0.006), seed=0.0):
    zs = [profile.zmin + (profile.zmax - profile.zmin) * i / (n_z - 1) for i in range(n_z)]
    verts = []
    for z in zs:
        w, d, yc = profile.eval(z)
        for j in range(n_phi):
            a = 2.0 * math.pi * j / n_phi
            ca, sa = math.cos(a), math.sin(a)
            e = 2.0 / exp
            x = w * math.copysign(abs(ca) ** e, ca)
            y = yc + d * math.copysign(abs(sa) ** e, sa)
            verts.append((x, y, z))
    faces = []
    for i in range(n_z - 1):
        for j in range(n_phi):
            a = i * n_phi + j
            b = i * n_phi + (j + 1) % n_phi
            c = (i + 1) * n_phi + (j + 1) % n_phi
            d = (i + 1) * n_phi + j
            faces.append((a, b, c, d))
    c0 = len(verts)
    verts.append((0.0, 0.0, profile.zmin - 0.022))
    for j in range(n_phi):
        faces.append((c0, (j + 1) % n_phi, j))
    c1 = len(verts)
    base = (n_z - 1) * n_phi
    verts.append((0.0, 0.0, profile.zmax + 0.018))
    for j in range(n_phi):
        faces.append((c1, base + j, base + (j + 1) % n_phi))
    obj = cs.mesh_object(name, verts, faces, collection, material)
    cs.add_surface_noise(obj, amp_low=noise[0], freq_low=noise[1],
                         amp_fine=noise[2], freq_fine=5.2, seed=seed)
    return obj


def build_body_patch(name, profile, cx, cz, half_w, half_h, thickness, base_offset,
                     shape_fn, collection, material, n_r=18, n_theta=96,
                     edge_frac=0.32, rot_deg=0.0, deform=None, back_inset=0.035,
                     seed=0.0, noise_low=0.006, noise_fine=0.0026):
    """A closed, puffy clay slab whose back conforms to the front of the body."""
    rot = math.radians(rot_deg)
    cr, sr = math.cos(rot), math.sin(rot)

    def make_xy(u, v):
        if rot_deg:
            u, v = u * cr - v * sr, u * sr + v * cr
        if deform is not None:
            u, v = deform(u, v)
        x = cx + half_w * u
        z = cz + half_h * v
        w, _, _ = profile.eval(z)
        xmax = 0.972 * w
        if abs(x) > xmax:
            x = math.copysign(xmax, x)
        yb = profile.front_y(x, z)
        return x, z, yb

    verts, faces = [], []
    front_rings, back_rings = [], []

    x, z, yb = make_xy(0.0, 0.0)
    fc = len(verts)
    verts.append((x, yb - base_offset - thickness, z))
    for i in range(1, n_r + 1):
        r = i / n_r
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            R = shape_fn(th)
            u, v = r * R * math.cos(th), r * R * math.sin(th)
            x, z, yb = make_xy(u, v)
            te = edge_frac * thickness + (1.0 - edge_frac) * thickness * (1.0 - r * r) ** 0.62
            ring.append(len(verts))
            verts.append((x, yb - base_offset - te, z))
        front_rings.append(ring)

    x, z, yb = make_xy(0.0, 0.0)
    bc = len(verts)
    verts.append((x, yb + back_inset, z))
    for i in range(1, n_r + 1):
        r = i / n_r
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            R = shape_fn(th)
            u, v = r * R * math.cos(th), r * R * math.sin(th)
            x, z, yb = make_xy(u, v)
            ring.append(len(verts))
            verts.append((x, yb + back_inset, z))
        back_rings.append(ring)

    def fan(center, ring, flip):
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            faces.append((center, ring[jn], ring[j]) if flip else (center, ring[j], ring[jn]))

    def connect(ra, rb, flip):
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            f = (ra[j], ra[jn], rb[jn], rb[j])
            faces.append(f[::-1] if flip else f)

    fan(fc, front_rings[0], False)
    fan(bc, back_rings[0], True)
    for k in range(n_r - 1):
        connect(front_rings[k], front_rings[k + 1], False)
        connect(back_rings[k], back_rings[k + 1], True)
    connect(front_rings[-1], back_rings[-1], False)

    obj = cs.mesh_object(name, verts, faces, collection, material)
    cs.add_surface_noise(obj, amp_low=noise_low, freq_low=2.6,
                         amp_fine=noise_fine, freq_fine=7.2, seed=seed)
    return obj


def build_eyelid_cap(name, center, radii, tilt_deg, coverage_deg, yaw_deg,
                     collection, material, lip=1.10, thick=1.065, rings=16,
                     segs=56, seed=0.0):
    """A rolled clay eyelid shell hugging the upper part of an eyeball."""
    cx, cy, cz = center
    rx, ry, rz = radii
    tilt, yaw = math.radians(tilt_deg), math.radians(yaw_deg)
    axis = Vector((math.sin(yaw) * math.sin(tilt), -math.sin(tilt) * math.cos(yaw),
                   math.cos(tilt))).normalized()
    e1 = Vector((0.0, 1.0, 0.0)).cross(axis)
    if e1.length < 1e-4:
        e1 = Vector((1.0, 0.0, 0.0))
    e1.normalize()
    e2 = axis.cross(e1).normalized()
    theta_c = math.radians(coverage_deg)

    def dir_at(theta, phi):
        return axis * math.cos(theta) + (e1 * math.cos(phi) + e2 * math.sin(phi)) * math.sin(theta)

    def scaled(d, k):
        return (cx + rx * d.x * k, cy + ry * d.y * k, cz + rz * d.z * k)

    verts, faces = [], []
    verts.append(scaled(axis, thick))
    ring_ids = []
    for k in range(1, rings + 1):
        th = theta_c * k / rings
        ring = []
        for j in range(segs):
            ph = 2.0 * math.pi * j / segs
            # gentle hand-rolled thickness variation
            kk = thick * (1.0 + 0.018 * math.sin(3.0 * ph + 0.4))
            ring.append(len(verts))
            verts.append(scaled(dir_at(th, ph), kk))
        ring_ids.append(ring)
    # rolled lip: bulge out, then tuck back into the eyeball
    for th_extra, kk in ((0.045, lip), (0.070, 1.005), (0.085, 0.975)):
        ring = []
        th = theta_c + th_extra
        for j in range(segs):
            ph = 2.0 * math.pi * j / segs
            ring.append(len(verts))
            verts.append(scaled(dir_at(th, ph), kk))
        ring_ids.append(ring)

    for j in range(segs):
        jn = (j + 1) % segs
        faces.append((0, ring_ids[0][j], ring_ids[0][jn]))
    for k in range(len(ring_ids) - 1):
        ra, rb = ring_ids[k], ring_ids[k + 1]
        for j in range(segs):
            jn = (j + 1) % segs
            faces.append((ra[j], rb[j], rb[jn], ra[jn]))
    # closed inner cap
    base = ring_ids[-1]
    inner_c = len(verts)
    verts.append(scaled(axis, 0.90))
    for j in range(segs):
        jn = (j + 1) % segs
        faces.append((inner_c, base[jn], base[j]))

    obj = cs.mesh_object(name, verts, faces, collection, material)
    cs.add_surface_noise(obj, amp_low=0.004, freq_low=8.0, amp_fine=0.0018,
                         freq_fine=22.0, seed=seed)
    return obj


def jaw_matrix(spec):
    """Smirk pose for the lower jaw: dropped open + rolled crooked around its hinge."""
    H = Vector(spec['jaw_hinge'])
    return (Matrix.Translation(H) @
            Matrix.Rotation(math.radians(spec['jaw_roll_deg']), 4, 'Y') @
            Matrix.Rotation(math.radians(spec['jaw_open_deg']), 4, 'X') @
            Matrix.Translation(-H))


def build_oval_torus(name, center, major_x, major_y, tube, collection, material,
                     n_major=48, n_minor=14, seed=0.0, noise_low=0.010,
                     noise_fine=0.004):
    cx, cy, cz = center
    verts, faces = [], []
    for i in range(n_major):
        a = 2.0 * math.pi * i / n_major
        lump = 1.0 + 0.035 * math.sin(3.0 * a + 0.5) + 0.022 * math.sin(5.0 * a + 1.4)
        rt = tube * (1.0 + 0.06 * math.sin(4.0 * a + 0.8))
        for j in range(n_minor):
            b = 2.0 * math.pi * j / n_minor
            rr = rt * (1.0 + 0.04 * math.sin(3.0 * b + a * 2.0))
            x = cx + (major_x * lump + rr * math.cos(b)) * math.cos(a)
            y = cy + (major_y * lump + rr * math.cos(b)) * math.sin(a)
            z = cz + rr * 0.92 * math.sin(b)
            verts.append((x, y, z))
    for i in range(n_major):
        inx = i * n_minor
        ipx = ((i + 1) % n_major) * n_minor
        for j in range(n_minor):
            jn = (j + 1) % n_minor
            faces.append((inx + j, ipx + j, ipx + jn, inx + jn))
    obj = cs.mesh_object(name, verts, faces, collection, material)
    cs.add_surface_noise(obj, amp_low=noise_low, freq_low=4.0, amp_fine=noise_fine,
                         freq_fine=11.0, seed=seed)
    return obj


# ---------------------------------------------------------------------------
# Clogs
# ---------------------------------------------------------------------------

CLOG_BODY_KEYS = [  # (y, half-width, height) -- local coordinates, forward is -Y
    (0.255, 0.120, 0.140),
    (0.215, 0.170, 0.215),
    (0.130, 0.200, 0.262),
    (0.030, 0.212, 0.276),
    (-0.100, 0.220, 0.266),
    (-0.250, 0.228, 0.240),
    (-0.410, 0.208, 0.208),
    (-0.520, 0.165, 0.170),
    (-0.585, 0.070, 0.085),
]
CLOG_SOLE_TOP = 0.050
CLOG_SOLE_KEYS = [  # (y, half-width)
    (0.275, 0.115),
    (0.225, 0.180),
    (0.100, 0.218),
    (0.000, 0.232),
    (-0.150, 0.238),
    (-0.300, 0.238),
    (-0.450, 0.215),
    (-0.555, 0.155),
    (-0.605, 0.060),
]


def _clog_chain(keys):
    return _spline5([(y, w, h, 0.0, 0.0) for y, w, h in keys], 6)


def _foot_matrix(foot):
    yaw = math.radians(foot['yaw_deg'])
    s = foot['scale']
    return Matrix.Translation(Vector((foot['x'], foot['y'], 0.0))) @ \
        Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(s, 4)


def _clog_transform(obj, foot):
    obj.data.transform(_foot_matrix(foot))
    # keep the soles exactly on z = 0 after hand-made noise / tilt
    for v in obj.data.vertices:
        if v.co.z < 0.0:
            v.co.z = 0.0
    obj.data.update()


def build_clog_side(side, foot, feet_keys, coll, mats):
    """Build one oversized lime cotton-slipper-like shoe: clay upper + moss sole + rolled collar."""
    seed0 = 81.0 if side == 'L' else 85.0
    # ---- main clog body ------------------------------------------------------
    chain = _clog_chain(feet_keys)
    n_theta = 32
    verts, faces = [], []
    for (y, w, h, _, _) in chain:
        w, h = max(0.02, w), max(0.02, h)
        for j in range(n_theta):
            a = 2.0 * math.pi * j / n_theta
            ca, sa = math.cos(a), math.sin(a)
            x = w * math.copysign(abs(ca) ** (2.0 / 2.5), ca)
            if sa >= 0.0:
                z = CLOG_SOLE_TOP + h * (sa ** (2.0 / 2.1))
            else:
                z = CLOG_SOLE_TOP
            verts.append((x, y, z))
    n = len(chain)
    for i in range(n - 1):
        for j in range(n_theta):
            a = i * n_theta + j
            b = i * n_theta + (j + 1) % n_theta
            c = (i + 1) * n_theta + (j + 1) % n_theta
            d = (i + 1) * n_theta + j
            faces.append((a, b, c, d))
    c0 = len(verts)
    verts.append((0.0, chain[0][0], CLOG_SOLE_TOP + 0.06))
    for j in range(n_theta):
        faces.append((c0, (j + 1) % n_theta, j))
    c1 = len(verts)
    base = (n - 1) * n_theta
    verts.append((0.0, chain[-1][0], CLOG_SOLE_TOP + 0.03))
    for j in range(n_theta):
        faces.append((c1, base + j, base + (j + 1) % n_theta))
    body = cs.mesh_object(f'Wobble_ClogBody_{side}', verts, faces, coll, mats['clog'])
    cs.add_surface_noise(body, amp_low=0.012, freq_low=2.6, amp_fine=0.0045,
                         freq_fine=8.0, seed=seed0)
    _clog_transform(body, foot)

    # ---- darker sole slab ----------------------------------------------------
    chain_s = _clog_chain([(y, w, 0.060) for y, w in CLOG_SOLE_KEYS])
    n_theta_s = 28
    verts, faces = [], []
    zc = 0.030
    for (y, w, _, _, _) in chain_s:
        w = max(0.02, w)
        for j in range(n_theta_s):
            a = 2.0 * math.pi * j / n_theta_s
            ca, sa = math.cos(a), math.sin(a)
            x = w * math.copysign(abs(ca) ** (2.0 / 3.2), ca)
            z = zc + zc * math.copysign(abs(sa) ** (2.0 / 3.2), sa)
            verts.append((x, y, z))
    ns = len(chain_s)
    for i in range(ns - 1):
        for j in range(n_theta_s):
            a = i * n_theta_s + j
            b = i * n_theta_s + (j + 1) % n_theta_s
            c = (i + 1) * n_theta_s + (j + 1) % n_theta_s
            d = (i + 1) * n_theta_s + j
            faces.append((a, b, c, d))
    c0 = len(verts)
    verts.append((0.0, chain_s[0][0], zc))
    for j in range(n_theta_s):
        faces.append((c0, (j + 1) % n_theta_s, j))
    c1 = len(verts)
    base = (ns - 1) * n_theta_s
    verts.append((0.0, chain_s[-1][0], zc))
    for j in range(n_theta_s):
        faces.append((c1, base + j, base + (j + 1) % n_theta_s))
    sole = cs.mesh_object(f'Wobble_ClogSole_{side}', verts, faces, coll, mats['clog_dark'])
    cs.add_surface_noise(sole, amp_low=0.006, freq_low=3.0, amp_fine=0.003,
                         freq_fine=10.0, seed=seed0 + 0.7)
    _clog_transform(sole, foot)

    # ---- rolled opening rim around the leg ----------------------------------
    rim = build_oval_torus(f'Wobble_ClogRim_{side}', (0.0, 0.045, 0.305),
                           0.178, 0.168, 0.045, coll, mats['clog'],
                           seed=seed0 + 1.3)
    _clog_transform(rim, foot)

    # Vents / polka dots and heel straps are intentionally omitted: the green
    # shoes are kept as clean plump cotton-slipper shapes (upper + rolled collar
    # + moss sole, same lime clay material and texture).


# ---------------------------------------------------------------------------
# Necktie relief (merged into Wobble_Body, not a separate object)
# ---------------------------------------------------------------------------

def build_tie_relief(profile, cfg, collection, material):
    """Build a closed, thick clay necktie slab that follows the front of the body.

    The tie is generated as temporary geometry, given hand-made surface noise,
    and then merged straight into Wobble_Body (second material slot) by
    `_append_mesh`.  Its front face carries a padded centre + rounded bevels so
    the tie visibly stands proud of both the body and the white shirt panels.
    """
    chain = _spline(cfg['keys'], cfg.get('n_per_seg', 6))
    n_u = cfg.get('n_u', 24)
    edge = cfg['edge_off']
    ridge = cfg.get('ridge', 0.006)
    ridge_w = cfg.get('ridge_w', 0.24)
    back_inset = cfg.get('back_inset', 0.035)
    n_z = len(chain)
    verts, faces = [], []
    F, B = [], []
    for (z, hw, thick, xs) in chain:
        hw = max(0.012, hw)
        thick = max(edge + 0.006, thick)
        fr, br = [], []
        for j in range(n_u + 1):
            u = -1.0 + 2.0 * j / n_u
            x = xs + hw * u
            yb = profile.front_y(x, z)
            # flat-ish padded front with rounded bevels towards both edges
            face = max(0.0, 1.0 - abs(u) ** 4.0) ** 0.58
            ridge_f = ridge * math.exp(-(u / ridge_w) ** 2)
            y_front = yb - edge - (thick - edge) * face - ridge_f
            fr.append(len(verts)); verts.append((x, y_front, z))
            br.append(len(verts)); verts.append((x, yb + back_inset, z))
        F.append(fr); B.append(br)

    for i in range(n_z - 1):
        for j in range(n_u):
            faces.append((F[i][j], F[i][j + 1], F[i + 1][j + 1], F[i + 1][j]))
            faces.append((B[i][j], B[i + 1][j], B[i + 1][j + 1], B[i][j + 1]))
        for j, flip in ((0, True), (n_u, False)):
            a, b, c, d = F[i][j], F[i + 1][j], B[i + 1][j], B[i][j]
            faces.append((a, b, c, d) if flip else (a, d, c, b))
    for i, flip in ((0, True), (n_z - 1, False)):
        for j in range(n_u):
            a, b, c, d = F[i][j], F[i][j + 1], B[i][j + 1], B[i][j]
            faces.append((a, b, c, d) if flip else (a, d, c, b))

    obj = cs.mesh_object('Wobble_TieTmp', verts, faces, collection, material)
    cs.add_surface_noise(obj, amp_low=0.0045, freq_low=2.8, amp_fine=0.0022,
                         freq_fine=9.0, seed=cfg.get('seed', 161.0))
    return obj


def _append_mesh(dst, src, material_slot):
    """Append all vertices/faces of src mesh into dst mesh, tagging material_index."""
    bm = bmesh.new()
    bm.from_mesh(dst.data)
    sm = src.data
    new_verts = [bm.verts.new(v.co) for v in sm.vertices]
    bm.verts.ensure_lookup_table()
    for p in sm.polygons:
        try:
            f = bm.faces.new([new_verts[i] for i in p.vertices])
        except ValueError:
            continue
        f.material_index = material_slot
        f.smooth = True
    bm.normal_update()
    bm.to_mesh(dst.data)
    bm.free()
    dst.data.update()


def _voxel_fuse(obj, voxel_size=0.019):
    """Fuse overlapping closed shells (body + flippers + shoulder fillets) into one skin."""
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    mod = obj.modifiers.new('Wobble_VoxelFuse', 'REMESH')
    mod.mode = 'VOXEL'
    mod.voxel_size = voxel_size
    mod.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)
    obj.data.update()


# ---------------------------------------------------------------------------
# Character builder
# ---------------------------------------------------------------------------

def _mask_surface_y(profile, x, z, extra=0.0):
    dx = (x - 0.0) / 0.52
    dz = (z - 2.68) / 0.455
    rho = min(0.97, math.hypot(dx, dz))
    return profile.front_y(x, z) - 0.012 - 0.085 * ((1.0 - rho * rho) ** 0.62) - extra


def build_character(spec, scene, coll_name=None, root_name=None):
    name = spec['name']
    prof = BodyProfile(spec['body_keys'], exp=spec['body_exp'])
    coll = cs.new_collection(coll_name or name, scene)
    root = bpy.data.objects.new(root_name or name, None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.4
    coll.objects.link(root)
    mats = spec['materials']()

    def adopt(obj):
        obj.parent = root
        return obj

    # ---- body -----------------------------------------------------------------
    n_z, n_phi = spec['body_res']
    body = build_body(f'{name}_Body', prof, coll, mats['body'], n_z, n_phi,
                      spec['body_exp'], noise=spec['body_noise'],
                      seed=spec['body_seed'])
    adopt(body)

    # ---- seamless shoulders: build flippers + fillet blobs, fuse with the body --
    # The flippers are no longer separate objects: their closed shells are
    # appended to the body, a soft shoulder blob bridges each junction, and a
    # voxel remesh unions everything into one continuous clay skin.  The rig
    # blends weights across the fused shoulder so the joint bends without gaps.
    for side, seed in (('L', 131.0), ('R', 135.0)):
        flip_tmp = build_sweep_ellipse(f'{name}_FlipperTmp_{side}', spec['flippers'][side],
                                       coll, mats['body'], n_ref=(0.0, 1.0, 0.0),
                                       n_per_seg=16, n_sides=28, wobble=0.034,
                                       seed=seed, noise_low=0.009, noise_fine=0.0038,
                                       freq=2.3)
        _append_mesh(body, flip_tmp, 0)
        me = flip_tmp.data
        bpy.data.objects.remove(flip_tmp, do_unlink=True)
        bpy.data.meshes.remove(me)
    # soft "deltoid" ellipsoids that widen the shoulder fillet before fusing
    for side, sgn, seed in (('L', 1.0, 201.0), ('R', -1.0, 203.0)):
        fill_c = (sgn * 0.610, -0.020, 1.955 if side == 'L' else 1.930)
        fill_tmp = cs.build_eye_ball(f'{name}_ShoulderFillTmp_{side}', fill_c,
                                     (0.245, 0.205, 0.245), (0.12, sgn * 0.32, 0.0),
                                     coll, mats['body'], segments=32, rings=16, seed=seed,
                                     noise_low=0.0, noise_fine=0.0, lump=0.0)
        _append_mesh(body, fill_tmp, 0)
        me = fill_tmp.data
        bpy.data.objects.remove(fill_tmp, do_unlink=True)
        bpy.data.meshes.remove(me)
    body.data.update()
    _voxel_fuse(body, voxel_size=0.019)
    cs.add_surface_noise(body, amp_low=0.0035, freq_low=2.1, amp_fine=0.0015,
                         freq_fine=7.0, seed=222.0)

    # The necktie is not a separate object: build its relief, then merge it
    # straight into the fused body mesh as a second material slot.
    tie_tmp = build_tie_relief(prof, spec['tie'], coll, mats['tie'])
    body.data.materials.append(mats['tie'])
    _append_mesh(body, tie_tmp, 1)
    tie_mesh = tie_tmp.data
    bpy.data.objects.remove(tie_tmp, do_unlink=True)
    bpy.data.meshes.remove(tie_mesh)

    # ---- white shirt panels (two puffy halves that meet behind the tie) -------
    bp = spec['belly']

    def belly_shape(phase):
        return superellipse_shape(bp['p'], [(3, 0.014, phase), (5, 0.009, phase + 1.1),
                                            (2, 0.007, phase + 0.4)])

    def belly_deform(u, v):
        bottom = max(0.0, -v)
        top = max(0.0, v)
        scale = 1.0 - bp['bottom_taper'] * (bottom ** 1.6) - bp['top_taper'] * (top ** 2)
        return u * scale, v

    fm = spec['face_mask']
    for side, sign, phase, seed in (('L', 1.0, 0.6, 14.0), ('R', -1.0, 2.3, 15.5)):
        panel = build_body_patch(
            f'{name}_Belly_{side}', prof, cx=sign * bp['cx'], cz=bp['cz'],
            half_w=bp['half_w'], half_h=bp['half_h'], thickness=0.085, base_offset=0.012,
            shape_fn=belly_shape(phase), collection=coll, material=mats['white'],
            n_r=22, n_theta=112, edge_frac=0.30, deform=belly_deform,
            seed=seed, noise_low=0.008, noise_fine=0.0032)
        adopt(panel)

    # ---- white heart-shaped face mask ---------------------------------------
    face = build_body_patch(
        f'{name}_FaceMask', prof, cx=fm['cx'], cz=fm['cz'], half_w=fm['half_w'],
        half_h=fm['half_h'], thickness=fm['thickness'], base_offset=fm['base_offset'],
        shape_fn=heart_face_shape, collection=coll, material=mats['white'],
        n_r=20, n_theta=112, edge_frac=fm['edge_frac'], seed=fm['seed'],
        noise_low=0.007, noise_fine=0.0030)
    adopt(face)

    # ---- eyes, pupils, glints, eyelids --------------------------------------
    eye_centers = {}
    for side in ('L', 'R'):
        e = spec['eyes'][side]
        ex, _, ez = e['center']
        rx, ry, rz = e['radii']
        ey = prof.front_y(ex, ez) - e['front_drop']
        center = (ex, ey, ez)
        eye_centers[side] = center
        eye = cs.build_eye_ball(f'{name}_Eye_{side}', center, (rx, ry, rz),
                                (0.0, 0.0, 0.0), coll, mats['eye_white'],
                                segments=64, rings=32, seed=e['seed'],
                                noise_low=0.006, noise_fine=0.0022, lump=0.035)
        eye['pivot'] = tuple(center)
        adopt(eye)
        dx, dz = e['pupil_off']
        surf = ry * math.sqrt(max(0.08, 1.0 - (dx / rx) ** 2 - (dz / rz) ** 2))
        pc = (ex + dx, ey - surf + 0.012, ez + dz)
        pr = e['pupil_radii']
        pupil = cs.build_eye_ball(f'{name}_Pupil_{side}', pc, pr,
                                  (0.0, 0.0, 0.0), coll, mats['pupil'],
                                  segments=40, rings=20, seed=e['seed'] + 1.0,
                                  noise_low=0.003, noise_fine=0.0016, lump=0.03)
        adopt(pupil)
        gx, gy, gz = e['glint_off']
        gc = (pc[0] + gx, pc[1] + gy, pc[2] + gz)
        glint = cs.build_eye_ball(f'{name}_Glint_{side}', gc, e['glint_radii'],
                                  (0.0, 0.0, 0.0), coll, mats['glint'],
                                  segments=24, rings=12, seed=e['seed'] + 2.0,
                                  noise_low=0.001, noise_fine=0.0006, lump=0.015)
        adopt(glint)
        ld = spec['eyelids'][side]
        lid = build_eyelid_cap(f'{name}_Eyelid_{side}', center, (rx, ry, rz),
                               ld['tilt_deg'], ld['coverage_deg'], ld['yaw_deg'],
                               coll, mats['body'], seed=ld['seed'])
        adopt(lid)

    # ---- eyebrows -------------------------------------------------------------
    for side in ('L', 'R'):
        keys = []
        for (x, z, r_in, r_th) in spec['brows'][side]:
            y = _mask_surface_y(prof, x, z, extra=0.010)
            keys.append((x, y, z, r_th, r_in))
        brow = build_sweep_ellipse(f'{name}_Brow_{side}', keys, coll, mats['body'],
                                   n_ref=(0.0, 1.0, 0.0), n_per_seg=12, n_sides=20,
                                   wobble=0.035, seed=31.0 if side == 'L' else 33.0,
                                   noise_low=0.004, noise_fine=0.002)
        mid = keys[len(keys) // 2]
        brow['pivot'] = (mid[0], mid[1], mid[2])
        adopt(brow)

    # ---- separate clay sunglasses, worn on the `glasses` bone -----------------
    for obj in ssg.add_sunglasses_to_collection(coll, f'{name}_Sunglasses', worn=True):
        adopt(obj)

    # ---- cowlick tufts ---------------------------------------------------------
    for ti, keys in enumerate(spec['tufts']):
        tuft = build_sweep_ellipse(f'{name}_Tuft_{ti + 1}', keys, coll, mats['body'],
                                   n_ref=(1.0, 0.0, 0.0), n_per_seg=12, n_sides=18,
                                   wobble=0.04, seed=91.0 + ti * 2.3,
                                   noise_low=0.006, noise_fine=0.0026)
        adopt(tuft)

    # ---- real penguin bill: dark hooked upper mandible -------------------------
    beak = build_sweep_ellipse(f'{name}_Beak', spec['beak_keys'], coll, mats['beak'],
                               n_ref=(1.0, 0.0, 0.0), n_per_seg=14, n_sides=44,
                               wobble=0.022, seed=101.0, noise_low=0.007,
                               noise_fine=0.0032, freq=2.4, bulge_top=0.085,
                               bottom_squash=0.90)
    adopt(beak)

    # ---- lower mandible + dark mouth lining + coral tongue, posed in a smirk ---
    M_jaw = jaw_matrix(spec)
    beak_lower = build_sweep_ellipse(f'{name}_BeakLower', spec['beak_lower_keys'],
                                     coll, mats['beak_lower'], n_ref=(1.0, 0.0, 0.0),
                                     n_per_seg=14, n_sides=40, wobble=0.024,
                                     seed=103.0, noise_low=0.006, noise_fine=0.0028,
                                     freq=2.5, bulge_top=0.030, bottom_squash=0.94)
    mouth = build_sweep_ellipse(f'{name}_Mouth', spec['mouth_keys'], coll, mats['mouth'],
                                n_ref=(1.0, 0.0, 0.0), n_per_seg=10, n_sides=32,
                                wobble=0.020, seed=111.0, noise_low=0.004,
                                noise_fine=0.0022, freq=3.0)
    tongue = build_sweep_ellipse(f'{name}_Tongue', spec['tongue_keys'], coll,
                                 mats['tongue'], n_ref=(1.0, 0.0, 0.0), n_per_seg=12,
                                 n_sides=22, wobble=0.030, seed=115.0, noise_low=0.0028,
                                 noise_fine=0.0018, freq=3.4)
    beak_lower.data.transform(M_jaw)
    beak_lower.data.update()
    for ob in (beak_lower, mouth, tongue):
        adopt(ob)
    H = Vector(spec['jaw_hinge'])
    beak_lower['jaw_hinge'] = tuple(H)
    beak_lower['jaw_tail'] = tuple(M_jaw @ Vector(spec['jaw_tail_closed']))
    beak['beak_tail'] = tuple(spec['beak_keys'][4][:3])

    # ---- little teal fish clamped in the raised corner of the smirk ------------
    f = spec['fish']
    fish_body = cs.build_eye_ball(f'{name}_Fish_Body', f['body_center'], f['body_radii'],
                                  f['body_rot'], coll, mats['fish'], segments=44, rings=22,
                                  seed=121.0, noise_low=0.006, noise_fine=0.0025, lump=0.045)
    adopt(fish_body)
    for tname, tkeys, tseed in (('TailUpper', f['tail_upper'], 123.0),
                                ('TailLower', f['tail_lower'], 125.0)):
        fin = build_sweep_ellipse(f'{name}_Fish_{tname}', tkeys, coll, mats['fish_fin'],
                                  n_ref=(0.0, 1.0, 0.0), n_per_seg=10, n_sides=18,
                                  wobble=0.03, seed=tseed, noise_low=0.004,
                                  noise_fine=0.002)
        adopt(fin)
    fish_eye = cs.build_eye_ball(f'{name}_Fish_Eye', f['eye_center'], f['eye_radii'],
                                 (0.0, 0.0, 0.0), coll, mats['eye_white'], segments=24,
                                 rings=12, seed=127.0, noise_low=0.0015, noise_fine=0.0008,
                                 lump=0.02)
    adopt(fish_eye)
    fish_pupil = cs.build_eye_ball(f'{name}_Fish_Pupil', f['pupil_center'],
                                   f['pupil_radii'], (0.0, 0.0, 0.0), coll,
                                   mats['pupil'], segments=20, rings=10, seed=129.0,
                                   noise_low=0.001, noise_fine=0.0006, lump=0.02)
    adopt(fish_pupil)

    # ---- white stubby legs + giant lime cotton-slipper shoes -------------------
    for side in ('L', 'R'):
        lx = spec['legs'][side]['x']
        leg = cs.build_stalk(f'{name}_Leg_{side}',
                             [(lx, 0.045, 0.680, 0.160), (lx, 0.040, 0.560, 0.165),
                              (lx, 0.030, 0.420, 0.160), (lx, 0.035, 0.280, 0.150),
                              (lx, 0.040, 0.190, 0.140)],
                             coll, mats['white'], n_per_seg=8, n_sides=24,
                             seed=spec['legs'][side]['seed'], wobble=0.030,
                             noise_low=0.007, noise_fine=0.0028)
        adopt(leg)
        build_clog_side(side, spec['feet'][side], CLOG_BODY_KEYS, coll, mats)
        for obj in coll.objects:
            if obj.name.startswith(f'{name}_Clog') and obj.get('_wobble_parented') is None:
                obj.parent = root
                obj['_wobble_parented'] = True

    # ---- jaunty three-feather tail -------------------------------------------
    for ti, keys in enumerate(spec['tail']):
        feather = build_sweep_ellipse(f'{name}_Tail_{ti}', keys, coll, mats['body'],
                                      n_ref=(1.0, 0.0, 0.0), n_per_seg=10, n_sides=18,
                                      wobble=0.04, seed=141.0 + ti * 2.1,
                                      noise_low=0.008, noise_fine=0.0032)
        adopt(feather)

    # tidy the marker property used only while parenting clog pieces
    for obj in coll.objects:
        if '_wobble_parented' in obj:
            del obj['_wobble_parented']
    return root, coll


# ---------------------------------------------------------------------------
# Studio, cameras, lighting, render
# ---------------------------------------------------------------------------

def build_studio(scene):
    coll = cs.new_collection('Studio', scene)
    stage_mat = cs.make_studio_material()
    cs.build_cyclorama(coll, stage_mat, floor_r=9.2, cove_r=4.4, height=24.0)
    cs.setup_world(scene, color=(0.012, 0.010, 0.009), strength=0.60)

    key = cs.add_area_light('Light_Key', (-4.6, -6.4, 6.2), (0.0, -0.25, 1.80), coll,
                            energy=1140.0, color=(1.0, 0.87, 0.74), size=5.2)
    fill = cs.add_area_light('Light_Fill', (5.8, -4.8, 3.6), (0.15, -0.3, 1.65), coll,
                             energy=330.0, color=(0.72, 0.83, 1.0), size=5.8)
    rim = cs.add_area_light('Light_Rim', (2.0, 5.8, 5.8), (0.0, 0.0, 1.95), coll,
                            energy=1240.0, color=(1.0, 0.80, 0.62), size=4.2)
    rim2 = cs.add_area_light('Light_RimLeft', (-4.8, 3.8, 4.2), (-0.35, 0.0, 1.70), coll,
                             energy=500.0, color=(0.78, 0.86, 1.0), size=3.6)
    top = cs.add_area_light('Light_TopSoft', (-0.4, -1.4, 8.2), (0.0, -0.25, 1.80), coll,
                            energy=230.0, color=(1.0, 0.94, 0.86), size=5.6)
    lights = {'key': key, 'fill': fill, 'rim': rim, 'rim2': rim2, 'top': top}

    cams = {}
    cams['hero'] = cs.make_camera('Cam_Hero', (4.65, -8.35, 3.30), (0.05, -0.34, 1.74),
                                  coll, lens=62.0, dof_target=(0.06, -0.82, 2.22), fstop=7.1)
    cams['front'] = cs.make_camera('Cam_Front', (0.0, -9.0, 1.74), (0.0, -0.2, 1.74), coll,
                                   ortho=True, ortho_scale=5.10)
    cams['threequarter'] = cs.make_camera('Cam_ThreeQuarter', (5.4, -7.3, 3.35),
                                          (0.05, -0.22, 1.74), coll, ortho=True,
                                          ortho_scale=5.10)
    cams['side'] = cs.make_camera('Cam_Side', (9.0, -0.30, 1.74), (0.0, -0.30, 1.74), coll,
                                  ortho=True, ortho_scale=5.10)
    cams['top'] = cs.make_camera('Cam_Top', (0.0, -0.30, 10.5), (0.0, -0.30, 1.74), coll,
                                 ortho=True, ortho_scale=5.10)
    cams['back'] = cs.make_camera('Cam_Back', (0.0, 9.0, 1.74), (0.0, 0.0, 1.74), coll,
                                  ortho=True, ortho_scale=5.10)
    scene.camera = cams['hero']
    return cams, lights


def build_wobble_scene(scene, coll_name=None, root_name=None):
    """Build Wobble (with rig) in an existing scene and stamp the copyright metadata."""
    import rig_wobble
    root, coll = build_character(WOBBLE, scene, coll_name=coll_name, root_name=root_name)
    arm = rig_wobble.build_wobble_rig(WOBBLE, coll, root, 'Wobble')
    cn.stamp_root(root, asset_id='Wobble')
    cn.stamp_collection(coll, 'Wobble')
    return root, coll, arm


def parse_args(argv):
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    opts = {'render': 'hero', 'test': False, 'save': True, 'out': None}
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--render':
            opts['render'] = args[i + 1].lower(); i += 2
        elif a == '--test':
            opts['test'] = True; i += 1
        elif a == '--no-save':
            opts['save'] = False; i += 1
        elif a == '--out':
            opts['out'] = args[i + 1]; i += 2
        else:
            raise SystemExit(f'Unknown argument: {a}')
    if opts['render'] not in ('none', 'hero', 'all'):
        raise SystemExit(f'Unknown --render value: {opts["render"]}')
    if opts['out'] and not os.path.isabs(opts['out']):
        opts['out'] = os.path.join(ROOT, opts['out'])
    return opts


def main():
    opts = parse_args(sys.argv)
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Wobble_Studio'

    root, coll, arm = build_wobble_scene(scene)
    cams, lights = build_studio(scene)
    cs.setup_render(scene, samples=128, res=(1500, 1200), exposure=0.18)

    cn.stamp_scene(scene, asset_id='Wobble')
    scene['character'] = 'Wobble'
    scene['project'] = 'clay-snails'
    scene['license_notice'] = 'See COPYRIGHT.md; commercial use requires prior written permission.'

    bpy.context.view_layer.update()
    meshes = [o for o in coll.all_objects if o.type == 'MESH']
    print(f'[wobble] built in {time.time() - t0:.1f}s; root={root.name}, '
          f'objects={len(coll.all_objects)}, meshes={len(meshes)}, '
          f'verts={sum(len(o.data.vertices) for o in meshes)}')

    if opts['save']:
        out_blend = opts['out'] or os.path.join(ROOT, 'Wobble.blend')
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)
        print(f'[wobble] saved {out_blend}')

    render_mode = opts['render']
    if render_mode == 'none':
        return

    renders = os.path.join(ROOT, 'renders')
    os.makedirs(renders, exist_ok=True)
    is_test = opts['test']
    prefix = '_test_' if is_test else ''

    def hero_res():
        return (750, 600) if is_test else (1500, 1200)

    def ortho_res():
        return (750, 600) if is_test else (1200, 960)

    if render_mode == 'hero':
        cs.render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}wobble_hero.png'),
                       res=hero_res(), samples=24 if is_test else 160)
    elif render_mode == 'all':
        cs.render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}wobble_hero.png'),
                       res=hero_res(), samples=24 if is_test else 160)
        for key in ('front', 'threequarter', 'side', 'top', 'back'):
            cs.render_view(scene, cams[key], os.path.join(renders, f'{prefix}wobble_{key}.png'),
                           res=ortho_res(), samples=24 if is_test else 110)
        # bonus: same hero camera with the independent sunglasses hidden
        shades = [o for o in coll.all_objects if o.name.startswith(f'{root.name.split("_Root")[0]}_Sunglasses')]
        for o in shades:
            o.hide_render = True
        cs.render_view(scene, cams['hero'],
                       os.path.join(renders, f'{prefix}wobble_no_shades.png'),
                       res=hero_res(), samples=24 if is_test else 160)
        for o in shades:
            o.hide_render = False
    scene.camera = cams['hero']
    print(f'[wobble] done in {time.time() - t0:.1f}s')


if __name__ == '__main__':
    main()
