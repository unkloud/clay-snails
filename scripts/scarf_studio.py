"""Drapy coral tartan wool scarf for the Snowman -- independent wearable prop.

The scarf is deliberately built as **separate meshes** from the snowman body:

  * Wrap + WrapDrape  : soft twin-layer loop around the neck (rigid to `scarf`)
  * TailLong          : long, thin front tail that slides down the belly and
                        hangs to the lower third -- 5-bone chain (scarf_tail_01..05)
  * TailBack          : free-hanging side/back tail -- 4-bone chain (scarf_end_01..04)

The fabric is thin and flat (half-thickness 0.04-0.06 BU, superellipse band
cross-section) and wears a procedural **plaid / tartan wool** material in the
warm coral / persimmon family of the reference photos: persimmon coral ground,
broad rust setts, amber bands, twin cream pin-stripes, a dark chocolate line
and a diagonal twill weave with a soft fuzzy sheen.  The plaid is driven by
per-vertex `plaid_u` / `plaid_v` attributes written by both mesh builders, so
the pattern follows the loop and the tapered tails instead of swimming in
object space.

`placement='worn'` authors the pieces in Snowman character space (around the neck
at z ~ 1.61) so they drop straight into `char_snowman`.  `placement='display'`
lays the same scarf flat on a tabletop for the standalone `prop_scarf` asset
(root at origin, resting on z = 0) with its own armature `prop_scarf_rig`.  The
tails carry a `scarf_s` point attribute (normalised arc length) so the rigs can
blend weights smoothly along each chain; `rig_scarf.scarf_wind_rotations()`
drives wave-like wind flutter through those chains.
"""
import bpy
import os
import sys
import math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import build_wobble as bw


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

# Physical size of one full tartan sett (pattern repeat) in Blender units.
# 0.36 BU = 3.6 cm, so a ~34 cm wide scarf shows roughly one full sett across
# its width and ten setts around the neck loop.
PLAID_PERIOD = 0.36
PLAID_WRAP_REPEATS = 10.0     # integer so the pattern closes seamlessly around the loop


def make_scarf_materials():
    return {'scarf': make_plaid_scarf_material()}


def make_plaid_scarf_material(name='Clay_Scarf_Plaid_Coral'):
    """Warm coral / persimmon tartan as hand-woven wool, driven by plaid_u/v.

    Tartan sett per period (both axes, so bands cross as squares):
      * ground            persimmon coral   #D66A4B
      * broad sett        rust              #93372A  (+ deep #63231E at crossings)
      * dark pin-line     chocolate         #4D201C  (inside the rust sett)
      * medium sett       warm amber        #E9A65A  (#F0B565 at crossings)
      * twin pin-stripes  oat cream         #F5E0BD
    A diagonal 26-rib twill weave modulates both colour and bump; low-frequency
    heather noise and high-frequency fuzz give the surface a soft wool nap.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new('ShaderNodeOutputMaterial'); out.location = (1520, 80)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled'); bsdf.location = (1120, 80)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    def m(op, a=None, b=None):
        n = nodes.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                links.new(v, n.inputs[i])
        return n.outputs[0]

    def band(value, lo, hi, soft=0.005):
        r1 = nodes.new('ShaderNodeMapRange')
        r1.inputs['From Min'].default_value = lo - soft
        r1.inputs['From Max'].default_value = lo + soft
        r1.inputs['To Min'].default_value = 0.0
        r1.inputs['To Max'].default_value = 1.0
        r2 = nodes.new('ShaderNodeMapRange')
        r2.inputs['From Min'].default_value = hi - soft
        r2.inputs['From Max'].default_value = hi + soft
        r2.inputs['To Min'].default_value = 1.0
        r2.inputs['To Max'].default_value = 0.0
        links.new(value, r1.inputs['Value'])
        links.new(value, r2.inputs['Value'])
        return m('MULTIPLY', r1.outputs[0], r2.outputs[0])

    def mix_rgb(col_a, col_b, fac):
        n = nodes.new('ShaderNodeMixRGB')
        n.blend_type = 'MIX'
        if isinstance(col_a, str):
            n.inputs['Color1'].default_value = cs.hex_lin(col_a)
        else:
            links.new(col_a, n.inputs['Color1'])
        if isinstance(col_b, str):
            n.inputs['Color2'].default_value = cs.hex_lin(col_b)
        else:
            links.new(col_b, n.inputs['Color2'])
        if isinstance(fac, (int, float)):
            n.inputs['Fac'].default_value = fac
        else:
            links.new(fac, n.inputs['Fac'])
        return n.outputs['Color']

    def mul_rgb(col, colour_fac, fac=1.0):
        n = nodes.new('ShaderNodeMixRGB')
        n.blend_type = 'MULTIPLY'
        n.inputs['Fac'].default_value = fac
        links.new(col, n.inputs['Color1'])
        links.new(colour_fac, n.inputs['Color2'])
        return n.outputs['Color']

    # --- plaid coordinates: per-vertex attributes + a tiny hand-woven wobble ----
    a_u = nodes.new('ShaderNodeAttribute'); a_u.attribute_name = 'plaid_u'
    a_v = nodes.new('ShaderNodeAttribute'); a_v.attribute_name = 'plaid_v'
    tex = nodes.new('ShaderNodeTexCoord'); tex.location = (-1320, 80)

    wob = nodes.new('ShaderNodeTexNoise'); wob.location = (-1120, 380)
    wob.inputs['Scale'].default_value = 4.4
    wob.inputs['Detail'].default_value = 2.0
    wob.inputs['Roughness'].default_value = 0.55
    links.new(tex.outputs['Object'], wob.inputs['Vector'])
    wob_c = m('SUBTRACT', wob.outputs['Fac'], 0.5)
    u = m('FRACT', m('ADD', a_u.outputs['Fac'], m('MULTIPLY', wob_c, 0.020)))
    v = m('FRACT', m('ADD', a_v.outputs['Fac'], m('MULTIPLY', wob_c, -0.016)))

    # --- tartan sett bands (same layout on both axes) ---------------------------
    ru = band(u, 0.065, 0.415, 0.006)
    rv = band(v, 0.065, 0.415, 0.006)
    au = band(u, 0.545, 0.675, 0.006)
    av = band(v, 0.545, 0.675, 0.006)
    du = band(u, 0.218, 0.252, 0.004)
    dv = band(v, 0.218, 0.252, 0.004)
    c1u = band(u, 0.725, 0.755, 0.0035)
    c1v = band(v, 0.725, 0.755, 0.0035)
    c2u = band(u, 0.797, 0.827, 0.0035)
    c2v = band(v, 0.797, 0.827, 0.0035)

    rust = m('MAXIMUM', ru, rv)
    rust_both = m('MULTIPLY', ru, rv)
    amber = m('MAXIMUM', au, av)
    amber_both = m('MULTIPLY', au, av)
    dark = m('MAXIMUM', du, dv)
    cream = m('MAXIMUM', m('MAXIMUM', c1u, c1v), m('MAXIMUM', c2u, c2v))

    col = '#D66A4B'                                    # persimmon coral ground
    col = mix_rgb(col, '#E9A65A', m('MULTIPLY', amber, 0.62))
    col = mix_rgb(col, '#F0B565', m('MULTIPLY', amber_both, 0.50))
    col = mix_rgb(col, '#93372A', m('MULTIPLY', rust, 0.86))
    col = mix_rgb(col, '#63231E', m('MULTIPLY', rust_both, 0.72))
    col = mix_rgb(col, '#F5E0BD', m('MULTIPLY', cream, 0.90))
    col = mix_rgb(col, '#4D201C', m('MULTIPLY', dark, 0.62))

    # --- diagonal twill weave: 26 ribs per sett, integer => seamless around loop --
    TWR = 26.0
    tw_phase = m('MULTIPLY', m('ADD', u, v), 2.0 * math.pi * TWR)
    tw = m('SINE', tw_phase)
    tw_ramp = nodes.new('ShaderNodeMapRange')
    tw_ramp.inputs['From Min'].default_value = -1.0
    tw_ramp.inputs['From Max'].default_value = 1.0
    tw_ramp.inputs['To Min'].default_value = 0.90
    tw_ramp.inputs['To Max'].default_value = 1.06
    links.new(tw, tw_ramp.inputs['Value'])
    tw_col = nodes.new('ShaderNodeCombineXYZ')
    for axis in ('X', 'Y', 'Z'):
        links.new(tw_ramp.outputs[0], tw_col.inputs[axis])
    col = mul_rgb(col, tw_col.outputs[0], 0.62)

    # --- heather mottling so the tartan reads as dyed wool, not printed cloth ----
    h1 = nodes.new('ShaderNodeTexNoise'); h1.location = (-820, 180)
    h1.inputs['Scale'].default_value = 2.7
    h1.inputs['Detail'].default_value = 5.0
    h1.inputs['Roughness'].default_value = 0.62
    h1.inputs['Distortion'].default_value = 0.42
    links.new(tex.outputs['Object'], h1.inputs['Vector'])
    h2 = nodes.new('ShaderNodeTexNoise'); h2.location = (-820, -30)
    h2.inputs['Scale'].default_value = 12.0
    h2.inputs['Detail'].default_value = 3.0
    h2.inputs['Roughness'].default_value = 0.60
    links.new(tex.outputs['Object'], h2.inputs['Vector'])
    h_mix = m('ADD', m('MULTIPLY', h1.outputs['Fac'], 0.68),
              m('MULTIPLY', h2.outputs['Fac'], 0.32))
    h_ramp = nodes.new('ShaderNodeValToRGB'); h_ramp.location = (-540, 80)
    hel = h_ramp.color_ramp.elements
    hel[0].position = 0.32; hel[0].color = (0.74, 0.71, 0.67, 1.0)
    hel[1].position = 0.70; hel[1].color = (1.15, 1.12, 1.07, 1.0)
    hm = hel.new(0.50); hm.color = (1.0, 0.99, 0.97, 1.0)
    links.new(h_mix, h_ramp.inputs['Fac'])
    col = mul_rgb(col, h_ramp.outputs['Color'], 0.58)
    links.new(col, bsdf.inputs['Base Color'])

    # --- wool surface response ---------------------------------------------------
    bsdf.inputs['Roughness'].default_value = 0.95
    bsdf.inputs['Metallic'].default_value = 0.0
    cs._set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.10)
    cs._set_input(bsdf, ['Sheen Weight', 'Sheen'], 0.50)
    cs._set_input(bsdf, ['Sheen Roughness'], 0.42)
    cs._set_input(bsdf, ['Sheen Tint'], (0.96, 0.82, 0.66, 1.0))
    if 'IOR' in bsdf.inputs:
        bsdf.inputs['IOR'].default_value = 1.45

    # --- bump chain: felted lumps -> twill ribs -> fine wool fuzz ---------------
    n_coarse = nodes.new('ShaderNodeTexNoise'); n_coarse.location = (-820, -300)
    n_coarse.inputs['Scale'].default_value = 5.6
    n_coarse.inputs['Detail'].default_value = 5.0
    n_coarse.inputs['Roughness'].default_value = 0.60
    n_coarse.inputs['Distortion'].default_value = 0.42
    links.new(tex.outputs['Object'], n_coarse.inputs['Vector'])
    bump_c = nodes.new('ShaderNodeBump'); bump_c.location = (120, -260)
    bump_c.inputs['Strength'].default_value = 0.52
    bump_c.inputs['Distance'].default_value = 0.020
    links.new(n_coarse.outputs['Fac'], bump_c.inputs['Height'])

    bump_t = nodes.new('ShaderNodeBump'); bump_t.location = (360, -200)
    bump_t.inputs['Strength'].default_value = 0.30
    bump_t.inputs['Distance'].default_value = 0.0055
    links.new(tw, bump_t.inputs['Height'])
    links.new(bump_c.outputs['Normal'], bump_t.inputs['Normal'])

    n_fuzz = nodes.new('ShaderNodeTexNoise'); n_fuzz.location = (-820, -580)
    n_fuzz.inputs['Scale'].default_value = 185.0
    n_fuzz.inputs['Detail'].default_value = 3.0
    n_fuzz.inputs['Roughness'].default_value = 0.72
    links.new(tex.outputs['Object'], n_fuzz.inputs['Vector'])
    bump_f = nodes.new('ShaderNodeBump'); bump_f.location = (620, -320)
    bump_f.inputs['Strength'].default_value = 0.56
    bump_f.inputs['Distance'].default_value = 0.0050
    links.new(n_fuzz.outputs['Fac'], bump_f.inputs['Height'])
    links.new(bump_t.outputs['Normal'], bump_f.inputs['Normal'])
    links.new(bump_f.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


# ---------------------------------------------------------------------------
# Scarf geometry spec (1 BU = 10 cm; character space: +X = character's left,
# -Y = front, +Z = up)
#
# key tuples: (x, y, z, half_width, half_thickness)
# ---------------------------------------------------------------------------

SCARF = {
    # ---- worn around the snowman's neck (character space) -------------------
    'worn': {
        # thinner, taller band folded around the neck (radial 0.122, vertical 0.176)
        'wrap': {'cx': 0.0, 'cy': -0.01, 'cz': 1.612,
                 'major_x': 0.612, 'major_y': 0.572,
                 'tube_r': 0.122, 'tube_z': 0.176,
                 'tilt': 0.042, 'seed': 301.0},
        # soft second wrap sagging across the front; n_ref=+Z so rN is the
        # vertical half-width and rB the radial half-thickness
        'drape_keys': [
            (-0.50, 0.10, 1.585, 0.085, 0.040),
            (-0.635, -0.14, 1.605, 0.122, 0.050),
            (-0.575, -0.480, 1.665, 0.140, 0.056),
            (-0.31, -0.685, 1.710, 0.152, 0.060),
            (0.00, -0.748, 1.728, 0.156, 0.060),
            (0.31, -0.675, 1.695, 0.150, 0.057),
            (0.57, -0.455, 1.648, 0.135, 0.052),
            (0.645, -0.10, 1.603, 0.112, 0.046),
            (0.50, 0.12, 1.585, 0.085, 0.038),
        ],
        'tail_long': {
            # long thin front tail: tucked under the wrap at the right-front,
            # slides down the chest under gravity and hangs to z ~ 0.36
            'keys': [
                (-0.46, -0.340, 1.575, 0.100, 0.045),
                (-0.46, -0.620, 1.435, 0.130, 0.052),
                (-0.31, -0.722, 1.270, 0.150, 0.056),
                (-0.08, -0.854, 1.100, 0.162, 0.060),
                (0.14, -0.890, 0.920, 0.170, 0.060),
                (0.30, -0.853, 0.750, 0.170, 0.060),
                (0.41, -0.780, 0.600, 0.164, 0.058),
                (0.46, -0.713, 0.500, 0.148, 0.055),
                (0.49, -0.654, 0.430, 0.108, 0.048),
                (0.505, -0.600, 0.375, 0.050, 0.030),
            ],
            'cuts': [0.0, 0.22, 0.43, 0.63, 0.82, 1.0],   # 5 bones
            'n_ref': (0.0, 0.0, 1.0),
            'seed': 321.0,
        },
        'tail_back': {
            # free hanging tail at the right side / back, ending around z ~ 0.53
            'keys': [
                (-0.47, 0.220, 1.585, 0.090, 0.042),
                (-0.74, 0.330, 1.460, 0.120, 0.050),
                (-0.90, 0.400, 1.290, 0.134, 0.054),
                (-0.985, 0.440, 1.100, 0.144, 0.055),
                (-1.015, 0.470, 0.900, 0.146, 0.055),
                (-0.995, 0.490, 0.740, 0.138, 0.052),
                (-0.955, 0.495, 0.620, 0.112, 0.046),
                (-0.925, 0.485, 0.545, 0.050, 0.028),
            ],
            'cuts': [0.0, 0.26, 0.52, 0.76, 1.0],         # 4 bones
            'n_ref': (0.0, 0.0, 1.0),
            'seed': 341.0,
        },
        'drape_seed': 311.0,
    },
    # ---- standalone tabletop prop (resting on z = 0) ------------------------
    'display': {
        'wrap': {'cx': 0.04, 'cy': 0.10, 'cz': 0.166,
                 'major_x': 0.575, 'major_y': 0.495,
                 'tube_r': 0.112, 'tube_z': 0.154,
                 'tilt': 0.012, 'seed': 351.0},
        'drape_keys': [
            (-0.37, 0.45, 0.162, 0.072, 0.035),
            (-0.53, 0.17, 0.170, 0.112, 0.048),
            (-0.46, -0.22, 0.218, 0.138, 0.057),
            (-0.22, -0.395, 0.252, 0.150, 0.060),
            (0.05, -0.440, 0.262, 0.154, 0.060),
            (0.32, -0.375, 0.242, 0.148, 0.057),
            (0.53, -0.195, 0.212, 0.134, 0.052),
            (0.615, 0.10, 0.174, 0.110, 0.047),
            (0.37, 0.45, 0.162, 0.072, 0.035),
        ],
        'tail_long': {
            # n_ref=+Y keeps the wide axis horizontal (rN = half width, rB = half thickness)
            'keys': [
                (-0.515, 0.120, 0.162, 0.088, 0.040),
                (-0.535, -0.180, 0.140, 0.120, 0.050),
                (-0.430, -0.500, 0.085, 0.148, 0.052),
                (-0.150, -0.690, 0.068, 0.168, 0.052),
                (0.200, -0.720, 0.064, 0.178, 0.052),
                (0.51, -0.640, 0.060, 0.174, 0.050),
                (0.80, -0.580, 0.056, 0.162, 0.048),
                (1.03, -0.500, 0.052, 0.140, 0.046),
                (1.19, -0.390, 0.048, 0.100, 0.040),
                (1.27, -0.300, 0.044, 0.038, 0.022),
            ],
            'cuts': [0.0, 0.22, 0.43, 0.63, 0.82, 1.0],   # 5 bones
            'n_ref': (0.0, 1.0, 0.0),
            'seed': 361.0,
        },
        'tail_back': {
            'keys': [
                (-0.47, 0.300, 0.162, 0.085, 0.040),
                (-0.59, 0.445, 0.092, 0.115, 0.048),
                (-0.76, 0.540, 0.070, 0.140, 0.050),
                (-0.97, 0.630, 0.064, 0.135, 0.048),
                (-1.14, 0.740, 0.060, 0.105, 0.044),
                (-1.23, 0.830, 0.056, 0.040, 0.024),
            ],
            'cuts': [0.0, 0.26, 0.52, 0.76, 1.0],         # 4 bones
            'n_ref': (0.0, 1.0, 0.0),
            'seed': 371.0,
        },
        'drape_seed': 361.0,
    },
}

# ---------------------------------------------------------------------------
# Dark twin placement ('worn_dark'): the same draped scarf in black, slouched
# lower on the shoulders so the shadow snowman's angry mouth stays uncovered.
# ---------------------------------------------------------------------------

def _body_front_y(x, z):
    q = 1.0 - ((z - 0.82) / 0.86) ** 2 - (x / 0.92) ** 2
    return 0.02 - 0.86 * math.sqrt(max(0.03, q))


def _derive_worn_dark(src, dz=-0.185):
    out = {
        'wrap': dict(src['wrap']),
        'drape_keys': [(x, y, z + dz, rn, rb) for (x, y, z, rn, rb) in src['drape_keys']],
        'tail_long': {
            # lowered together with the slouched wrap, then re-fitted to the
            # snowball surface at each lower z so it still hangs flush on the belly
            'keys': [
                (-0.460, -0.310, 1.410, 0.100, 0.045),
                (-0.450, -0.640, 1.265, 0.130, 0.052),
                (-0.290, -0.811, 1.095, 0.150, 0.056),
                (-0.070, -0.897, 0.935, 0.162, 0.060),
                (0.150, -0.894, 0.765, 0.170, 0.060),
                (0.310, -0.825, 0.595, 0.170, 0.060),
                (0.420, -0.712, 0.445, 0.164, 0.058),
                (0.470, -0.610, 0.345, 0.148, 0.055),
                (0.500, -0.511, 0.275, 0.108, 0.048),
                (0.515, -0.426, 0.230, 0.050, 0.030),
            ],
            'cuts': [0.0, 0.22, 0.43, 0.63, 0.82, 1.0],
            'n_ref': (0.0, 0.0, 1.0),
            'seed': 321.0,
        },
        'tail_back': {
            # re-routed a little further out so it clears the wider lower belly
            'keys': [
                (-0.470, 0.220, 1.400, 0.090, 0.042),
                (-0.790, 0.360, 1.290, 0.120, 0.050),
                (-0.930, 0.420, 1.130, 0.134, 0.054),
                (-0.970, 0.460, 0.940, 0.144, 0.055),
                (-0.975, 0.490, 0.750, 0.146, 0.055),
                (-0.905, 0.500, 0.610, 0.138, 0.052),
                (-0.835, 0.500, 0.500, 0.112, 0.046),
                (-0.720, 0.490, 0.420, 0.050, 0.028),
            ],
            'cuts': [0.0, 0.26, 0.52, 0.76, 1.0],
            'n_ref': (0.0, 0.0, 1.0),
            'seed': 341.0,
        },
        'drape_seed': 311.0,
    }
    out['wrap']['cz'] += dz
    return out


SCARF['worn_dark'] = _derive_worn_dark(SCARF['worn'])

TAIL_LONG_BONES = ('scarf_tail_01', 'scarf_tail_02', 'scarf_tail_03',
                   'scarf_tail_04', 'scarf_tail_05')
TAIL_BACK_BONES = ('scarf_end_01', 'scarf_end_02', 'scarf_end_03', 'scarf_end_04')


# ---------------------------------------------------------------------------
# Chain sampling (shared by rigs and geometry)
# ---------------------------------------------------------------------------

def tail_chain_keys(placement, which):
    return SCARF[placement][which]['keys']


def tail_chain_points(placement, which, samples=12):
    """Dense piecewise-linear arc-length samples of a tail centreline.

    Returns (points, s_vals) where s_vals are normalised arc lengths 0..1.
    """
    cfg = SCARF[placement][which]
    chain = bw._spline5(cfg['keys'], samples)
    pts = [Vector(p[:3]) for p in chain]
    dist = [0.0]
    for i in range(1, len(pts)):
        dist.append(dist[-1] + (pts[i] - pts[i - 1]).length)
    total = max(1e-9, dist[-1])
    return pts, [d / total for d in dist]


def tail_joint_positions(placement, which, samples=12):
    """Positions of the chain joints (len(cuts) points, root -> tip)."""
    cfg = SCARF[placement][which]
    pts, svals = tail_chain_points(placement, which, samples)
    out = []
    for f in cfg['cuts']:
        k = 0
        while k < len(svals) - 1 and svals[k + 1] < f:
            k += 1
        if k >= len(svals) - 1:
            out.append(pts[-1].copy())
        else:
            t = (f - svals[k]) / max(1e-9, svals[k + 1] - svals[k])
            out.append(pts[k].lerp(pts[k + 1], cs.clamp(t)))
    return out


# ---------------------------------------------------------------------------
# Mesh builders
# ---------------------------------------------------------------------------

def _build_wrap_loop(name, cfg, coll, material):
    """Closed wrap loop made from a flattened (superellipse) clay band."""
    cx, cy, cz = cfg['cx'], cfg['cy'], cfg['cz']
    ax, ay = cfg['major_x'], cfg['major_y']
    tr, tz = cfg['tube_r'], cfg['tube_z']
    seed = cfg.get('seed', 0.0)
    n_major, n_minor = 192, 44
    flat = 0.82            # superellipse exponent: flatter faces, softer corners
    verts, plaid_u, plaid_v = [], [], []
    for i in range(n_major):
        a = 2.0 * math.pi * i / n_major
        ca, sa = math.cos(a), math.sin(a)
        # hand-draped irregularity around the neck: slightly slouched at front
        R = 1.0 + 0.026 * math.sin(3.0 * a + 0.6) + 0.016 * math.sin(5.0 * a + 1.7) \
            + 0.008 * math.sin(8.0 * a + 0.2)
        er = Vector((ax * ca, ay * sa, 0.0))
        er.normalize()
        c = Vector((cx + ax * R * ca, cy + ay * R * sa,
                    cz + cfg['tilt'] * sa + 0.016 * math.sin(2.0 * a + 0.8)
                    + 0.008 * math.sin(6.0 * a + 0.3)))
        radial = tr * (1.0 + 0.060 * math.sin(2.0 * a - 0.4) + 0.032 * math.sin(4.0 * a + 1.1))
        vert = tz * (1.0 + 0.055 * math.sin(3.0 * a + 0.9) + 0.028 * math.sin(5.0 * a - 0.7))
        for j in range(n_minor):
            b = 2.0 * math.pi * j / n_minor
            cb, sb = math.cos(b), math.sin(b)
            cr = math.copysign(abs(cb) ** flat, cb)
            sr = math.copysign(abs(sb) ** flat, sb)
            # soft diagonal folds / creases in the wrapped fabric
            fold = 1.0 + 0.062 * math.sin(7.0 * a + 1.7 * sb + 0.7) \
                + 0.030 * math.sin(3.0 * b + 2.0 * a + 0.4)
            rr = radial * cr * fold
            zz = vert * sr * (1.0 + 0.042 * math.sin(6.0 * a + 2.0 * cb + 0.3))
            p = c + er * rr + Vector((0.0, 0.0, zz))
            verts.append(tuple(p))
            # plaid coordinates in sett units: U wraps around the loop an integer
            # number of times (seamless), V runs vertically across the band
            plaid_u.append((i / n_major) * PLAID_WRAP_REPEATS + 0.04)
            plaid_v.append(0.5 + zz / PLAID_PERIOD)
    faces = []
    for i in range(n_major):
        i2 = (i + 1) % n_major
        for j in range(n_minor):
            j2 = (j + 1) % n_minor
            faces.append((i * n_minor + j, i2 * n_minor + j,
                          i2 * n_minor + j2, i * n_minor + j2))
    obj = cs.mesh_object(name, verts, faces, coll, material)
    for attr_name, values in (('plaid_u', plaid_u), ('plaid_v', plaid_v)):
        attr = obj.data.attributes.new(attr_name, 'FLOAT', 'POINT')
        for i, val in enumerate(values):
            attr.data[i].value = val
    cs.add_surface_noise(obj, amp_low=0.0075, freq_low=3.6, amp_fine=0.0032,
                         freq_fine=10.5, seed=seed)
    return obj


def _build_scarf_band(name, keys, coll, material, n_ref, n_per_seg=16, n_sides=40,
                      seed=0.0, flat=0.80, noise_low=0.0055, noise_fine=0.0028,
                      freq=3.2, attr_name='scarf_s'):
    """Flatter, thin clay-fabric band lofted along a 5-tuple spline.

    keys: (x, y, z, half_width along N, half_thickness along B).
    The cross-section is a superellipse (flat faces, soft clay corners) with
    subtle lengthwise thickness ripples so the band reads as soft fabric rather
    than a smooth pipe.  Writes normalised arc length to `attr_name` and the
    plaid sett coordinates to point attributes `plaid_u` (along the band) and
    `plaid_v` (across the band, tapering with the width).
    """
    chain = bw._spline5(keys, n_per_seg)
    centers = [Vector(p[:3]) for p in chain]
    rNs = [max(0.006, p[3]) for p in chain]
    rBs = [max(0.004, p[4]) for p in chain]
    n = len(centers)
    dist = [0.0]
    for i in range(1, n):
        dist.append(dist[-1] + (centers[i] - centers[i - 1]).length)
    total = max(1e-9, dist[-1])
    svals = [d / total for d in dist]

    verts, plaid_u, plaid_v = [], [], []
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
        s = svals[i]
        for j in range(n_sides):
            a = 2.0 * math.pi * j / n_sides
            ca, sa = math.cos(a), math.sin(a)
            cu = math.copysign(abs(ca) ** flat, ca)
            cv = math.copysign(abs(sa) ** flat, sa)
            # wavy hand-cut edges + gentle thickness ripples along the length
            w_wave = 1.0 + 0.040 * math.sin(3.0 * a + 0.7 + i * 0.055) \
                + 0.024 * math.sin(2.0 * a - 0.9 + i * 0.037)
            t_wave = 1.0 + 0.105 * math.sin(2.0 * math.pi * 1.7 * s + 1.8 * sa + 0.4) \
                + 0.055 * math.sin(2.0 * math.pi * 4.3 * s - 1.2 * ca + 1.1)
            p = centers[i] + N * (cu * rNs[i] * w_wave) + B * (cv * rBs[i] * t_wave)
            verts.append(tuple(p))
            plaid_u.append(dist[i] / PLAID_PERIOD)
            plaid_v.append(0.5 + cu * (rNs[i] / PLAID_PERIOD) * 0.96)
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
    plaid_u.extend([0.0, dist[-1] / PLAID_PERIOD])
    plaid_v.extend([0.5, 0.5])

    obj = cs.mesh_object(name, verts, faces, coll, material)
    if attr_name:
        attr = obj.data.attributes.new(attr_name, 'FLOAT', 'POINT')
        all_s = []
        for s in svals:
            all_s.extend([s] * n_sides)
        all_s.extend([0.0, 1.0])
        for i, s in enumerate(all_s):
            attr.data[i].value = s
    for name_u, values in (('plaid_u', plaid_u), ('plaid_v', plaid_v)):
        attr = obj.data.attributes.new(name_u, 'FLOAT', 'POINT')
        for i, val in enumerate(values):
            attr.data[i].value = val
    cs.add_surface_noise(obj, amp_low=noise_low, freq_low=freq,
                         amp_fine=noise_fine, freq_fine=freq * 2.8, seed=seed)
    return obj


def build_scarf_meshes(prefix, collection, mats, placement='worn'):
    """Build the scarf pieces in `collection` and return {group: object/list}.

    prefix 'Scarf' -> Scarf_Wrap, Scarf_WrapDrape, Scarf_TailLong, Scarf_TailBack
    prefix 'Snowman_Scarf' -> Snowman_Scarf_Wrap, ...
    """
    if placement not in SCARF:
        raise ValueError(f'unknown scarf placement {placement!r}')
    cfg = SCARF[placement]
    mat = mats['scarf']

    wrap = _build_wrap_loop(f'{prefix}_Wrap', cfg['wrap'], collection, mat)

    drape = _build_scarf_band(
        f'{prefix}_WrapDrape', cfg['drape_keys'], collection, mat,
        n_ref=(0.0, 0.0, 1.0), n_per_seg=12, n_sides=36, seed=cfg['drape_seed'],
        flat=0.80, noise_low=0.0050, noise_fine=0.0026, freq=3.4, attr_name=None)

    tl = cfg['tail_long']
    tail_long = _build_scarf_band(
        f'{prefix}_TailLong', tl['keys'], collection, mat,
        n_ref=tl['n_ref'], n_per_seg=16, n_sides=44, seed=tl['seed'],
        flat=0.80, noise_low=0.0055, noise_fine=0.0028, freq=3.2,
        attr_name='scarf_s')

    tb = cfg['tail_back']
    tail_back = _build_scarf_band(
        f'{prefix}_TailBack', tb['keys'], collection, mat,
        n_ref=tb['n_ref'], n_per_seg=14, n_sides=40, seed=tb['seed'],
        flat=0.80, noise_low=0.0055, noise_fine=0.0028, freq=3.2,
        attr_name='scarf_s')

    # make sure nothing dips below the tabletop in display mode
    if placement == 'display':
        for obj in (wrap, drape, tail_long, tail_back):
            zmin = min(v.co.z for v in obj.data.vertices)
            if zmin < 0.0:
                for v in obj.data.vertices:
                    v.co.z -= zmin
                obj.data.update()

    return {'wrap': [wrap, drape], 'tail_long': [tail_long], 'tail_back': [tail_back]}


# ---------------------------------------------------------------------------
# Asset builder hook (standalone prop_scarf)
# ---------------------------------------------------------------------------

def build_prop_asset(cfg, scene):
    """Builder hook for scripts/build_assets.py (standalone prop_scarf)."""
    import rig_scarf
    coll = cs.new_collection(cfg['collection'], scene)
    root = bpy.data.objects.new(cfg['root'], None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.3
    coll.objects.link(root)
    prefix = cfg.get('prefix', 'Scarf')
    mats = make_scarf_materials()
    groups = build_scarf_meshes(prefix, coll, mats, placement='display')
    for objs in groups.values():
        for obj in objs:
            obj.parent = root
    arm = rig_scarf.build_prop_rig(coll, root, cfg['id'], prefix=prefix,
                                   placement='display')
    root['wearable_prop'] = True
    root['worn_by'] = 'char_snowman'
    root['wind_clip'] = 'scarf_wind'
    root['rest_placement'] = 'display'
    root['wear_note'] = ('char_snowman carries the worn copy (placement="worn"); '
                         'the prop_scarf rig uses the same bone names so clips are interchangeable')
    return {'collection': coll, 'root': root, 'armature': arm}
