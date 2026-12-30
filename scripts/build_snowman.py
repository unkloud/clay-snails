"""Build the clay Snowman character + his independent hat and wind-fluttering scarf.

Inspired by the author's hand-sculpted clay snowman photos: two hand-rolled
snowballs (a round head on a plump, softly flattened body), a bright orange
carrot nose, two flat obsidian-glass marbles half sunk into the face as eyes
(no rims, no thread: smooth smoky dark-glass domes, reusing the existing
eyeballs), a tall floppy red Santa hat with a rolled white brim and white
pom-pom, and a warm coral tartan-wool scarf with a woven twill plaid.

The hat and scarf are not part of the snowman mesh.  They are modelled as
separate pieces that can be hidden independently:

  * `Snowman_Scarf_Wrap`, `Snowman_Scarf_WrapDrape`, `Snowman_Scarf_TailLong`
    and `Snowman_Scarf_TailBack` -- driven by the `scarf` / `scarf_tail_*` /
    `scarf_end_*` bones (same generator builds the standalone `prop_scarf`).
  * `Snowman_Hat` (red cone), `Snowman_HatBrim` (rolled white ring) and
    `Snowman_HatPom` (white pom-pom) -- driven by the `hat` and `hat_pom`
    bones under `head`; hide every `Snowman_Hat*` object to reveal the bare head.

Usage (inside Blender, from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_snowman.py -- --render all
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_snowman.py -- --render none
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_snowman.py -- --render hero --test

Options after `--`:
  --render none|hero|all   (default: hero)   --test (quick low-res previews)
  --no-save                (do not write Snowman.blend)
  --out PATH               (override .blend path; relative to clay-snails/)
"""
import bpy
import os
import sys
import math
import time
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import copyright_notice as cn
import build_wobble as bw
import build_snanta as bsn
import scarf_studio as scf


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def make_marble_eye_material():
    """Polished obsidian-black glass marble: glossy dark dome with smoky silver veins."""
    mat = bpy.data.materials.new('Marble_Snowman_Eye_Obsidian')
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new('ShaderNodeOutputMaterial'); out.location = (900, 80)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled'); bsdf.location = (560, 80)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    tex = nodes.new('ShaderNodeTexCoord'); tex.location = (-980, 60)

    # broad smoky swirl
    swirl = nodes.new('ShaderNodeTexNoise'); swirl.location = (-740, 220)
    swirl.noise_dimensions = '3D'
    swirl.inputs['Scale'].default_value = 2.6
    swirl.inputs['Detail'].default_value = 6.0
    swirl.inputs['Roughness'].default_value = 0.62
    swirl.inputs['Distortion'].default_value = 2.6
    links.new(tex.outputs['Object'], swirl.inputs['Vector'])

    # finer wisps breaking up the broad swirl
    wisp = nodes.new('ShaderNodeTexNoise'); wisp.location = (-740, -30)
    wisp.noise_dimensions = '3D'
    wisp.inputs['Scale'].default_value = 7.5
    wisp.inputs['Detail'].default_value = 3.0
    wisp.inputs['Roughness'].default_value = 0.55
    wisp.inputs['Distortion'].default_value = 1.1
    links.new(tex.outputs['Object'], wisp.inputs['Vector'])

    mul_a = nodes.new('ShaderNodeMath'); mul_a.operation = 'MULTIPLY'; mul_a.location = (-500, 250)
    mul_a.inputs[1].default_value = 0.82
    links.new(swirl.outputs['Fac'], mul_a.inputs[0])
    mul_b = nodes.new('ShaderNodeMath'); mul_b.operation = 'MULTIPLY'; mul_b.location = (-500, 30)
    mul_b.inputs[1].default_value = 0.18
    links.new(wisp.outputs['Fac'], mul_b.inputs[0])
    add = nodes.new('ShaderNodeMath'); add.operation = 'ADD'; add.location = (-330, 160)
    links.new(mul_a.outputs[0], add.inputs[0])
    links.new(mul_b.outputs[0], add.inputs[1])

    # dark obsidian body with sparse silvery smoky veins (narrow bright band near 0.61)
    ramp = nodes.new('ShaderNodeValToRGB'); ramp.location = (-130, 240)
    el = ramp.color_ramp.elements
    el[0].position = 0.30; el[0].color = (0.005, 0.006, 0.009, 1.0)
    el[1].position = 0.78; el[1].color = (0.018, 0.020, 0.027, 1.0)
    stops = [
        (0.50, (0.007, 0.008, 0.012, 1.0)),
        (0.565, (0.030, 0.034, 0.045, 1.0)),
        (0.600, (0.170, 0.190, 0.225, 1.0)),
        (0.618, (0.520, 0.570, 0.620, 1.0)),
        (0.636, (0.140, 0.160, 0.190, 1.0)),
        (0.675, (0.020, 0.023, 0.030, 1.0)),
    ]
    for pos, col in stops:
        e = el.new(pos)
        e.color = col
    links.new(add.outputs[0], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])

    # polished glass / stone response
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Roughness'].default_value = 0.12
    cs._set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.62)
    cs._set_input(bsdf, ['IOR'], 1.54)
    cs._set_input(bsdf, ['Coat Weight', 'Clearcoat'], 0.55)
    cs._set_input(bsdf, ['Coat Roughness', 'Clearcoat Roughness'], 0.045)

    # very faint orange-peel ripple so the sharp reflections feel hand-polished
    n_bump = nodes.new('ShaderNodeTexNoise'); n_bump.location = (-500, -300)
    n_bump.inputs['Scale'].default_value = 34.0
    n_bump.inputs['Detail'].default_value = 2.0
    n_bump.inputs['Roughness'].default_value = 0.5
    links.new(tex.outputs['Object'], n_bump.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump'); bump.location = (90, -260)
    bump.inputs['Strength'].default_value = 0.075
    bump.inputs['Distance'].default_value = 0.0015
    links.new(n_bump.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def make_snowman_materials():
    mats = {
        'snow': cs.make_clay_material(
            'Clay_Snow_Snowman_White', base_hex='#F0ECE4', dark_hex='#C9C4BA',
            light_hex='#FFFDF8', roughness=0.92, spec=0.22, sheen=0.16,
            coarse_bump=(5.6, 5.6, 0.58, 0.022),
            fine_bump=(160.0, 3.0, 0.52, 0.0065),
            color_noise_scale=2.6, fine_color_scale=34.0,
            ramp_positions=(0.31, 0.50, 0.69), seed_offset=401.3),
        'marble': make_marble_eye_material(),
        'carrot': cs.make_clay_material(
            'Clay_Nose_Snowman_Carrot', base_hex='#E9530B', dark_hex='#AE3203',
            light_hex='#FF7A1E', roughness=0.62, spec=0.45, sheen=0.10,
            coarse_bump=(6.0, 5.0, 0.42, 0.015),
            fine_bump=(140.0, 2.8, 0.50, 0.0050),
            color_noise_scale=3.6, fine_color_scale=34.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=431.7),
        # Santa hat: hand-rolled saturated red clay + clean snow-white trim
        'hat_red': cs.make_clay_material(
            'Clay_Hat_Snowman_SantaRed', base_hex='#AC1923', dark_hex='#710C15',
            light_hex='#D03138', roughness=0.90, spec=0.22, sheen=0.10,
            coarse_bump=(6.0, 4.8, 0.50, 0.019),
            fine_bump=(160.0, 2.8, 0.52, 0.0055),
            color_noise_scale=3.0, fine_color_scale=30.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=451.3),
        'hat_trim': cs.make_clay_material(
            'Clay_Hat_Snowman_SnowWhite', base_hex='#F1EDE5', dark_hex='#C8C1B6',
            light_hex='#FFFBF4', roughness=0.91, spec=0.22, sheen=0.20,
            coarse_bump=(8.0, 4.8, 0.54, 0.022),
            fine_bump=(185.0, 3.0, 0.54, 0.0060),
            color_noise_scale=3.4, fine_color_scale=34.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=457.8),
    }
    mats.update(scf.make_scarf_materials())
    return mats


def _add_gloss(mat, coat=0.20):
    bsdf = cs._principled(mat)
    if bsdf is None:
        return
    cs._set_input(bsdf, ['Coat Weight', 'Clearcoat'], coat)
    cs._set_input(bsdf, ['Coat Roughness', 'Clearcoat Roughness'], 0.22)


def make_snowman_dark_materials():
    """Shadow twin: ashen grey snow, black draped scarf, black buttons + bone thread."""
    mats = {
        'snow': cs.make_clay_material(
            'Clay_Body_Shadow_Ash', base_hex='#7F858C', dark_hex='#565B63',
            light_hex='#B4B9BF', roughness=0.90, spec=0.24, sheen=0.12,
            coarse_bump=(5.8, 5.6, 0.66, 0.024),
            fine_bump=(160.0, 3.0, 0.55, 0.0065),
            color_noise_scale=2.8, fine_color_scale=34.0,
            ramp_positions=(0.31, 0.50, 0.69), seed_offset=511.3),
        'button': cs.make_clay_material(
            'Clay_EyeButton_Shadow_Black', base_hex='#1A1B1F', dark_hex='#090A0C',
            light_hex='#34373D', roughness=0.58, spec=0.42, sheen=0.12,
            coarse_bump=(8.0, 4.2, 0.20, 0.006),
            fine_bump=(150.0, 2.8, 0.28, 0.0026),
            color_noise_scale=5.5, fine_color_scale=55.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=526.9),
        'thread': cs.make_clay_material(
            'Clay_EyeThread_Shadow_Bone', base_hex='#C9C5BC', dark_hex='#9A968D',
            light_hex='#EFEDE6', roughness=0.85, spec=0.20, sheen=0.15,
            coarse_bump=(9.0, 4.0, 0.40, 0.010),
            fine_bump=(170.0, 2.8, 0.50, 0.0045),
            color_noise_scale=4.0, fine_color_scale=40.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=532.4),
        'mouth': cs.make_clay_material(
            'Clay_Mouth_Shadow_Charcoal', base_hex='#1D1E23', dark_hex='#0B0B0F',
            light_hex='#3A3C45', roughness=0.58, spec=0.34, sheen=0.08,
            coarse_bump=(8.0, 4.2, 0.32, 0.010),
            fine_bump=(150.0, 2.8, 0.42, 0.0048),
            color_noise_scale=4.0, fine_color_scale=42.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=541.1),
        'carrot': cs.make_clay_material(
            'Clay_Nose_Shadow_Ember', base_hex='#A8441A', dark_hex='#6E2909',
            light_hex='#D06A2C', roughness=0.66, spec=0.38, sheen=0.08,
            coarse_bump=(6.0, 5.0, 0.45, 0.015),
            fine_bump=(140.0, 2.8, 0.50, 0.0050),
            color_noise_scale=3.6, fine_color_scale=34.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=551.7),
        'scarf': cs.make_clay_material(
            'Clay_Scarf_Shadow_Black', base_hex='#14161B', dark_hex='#06070A',
            light_hex='#2E323B', roughness=0.84, spec=0.22, sheen=0.14,
            coarse_bump=(8.2, 5.6, 0.85, 0.026),
            fine_bump=(210.0, 3.2, 0.90, 0.0080),
            color_noise_scale=3.4, fine_color_scale=32.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=521.7),
    }
    _add_gloss(mats['button'], 0.20)
    return mats


# ---------------------------------------------------------------------------
# Character spec (rest pose; rounded base on z = 0)
# ---------------------------------------------------------------------------

SNOWMAN = {
    'name': 'Snowman',
    'body': {
        'center': (0.0, 0.02, 0.82), 'radii': (0.92, 0.86, 0.86),
        'soft_k': 0.034,
        # shallow hand-pressed dents (+ = pushed out, - = pressed in) in world space
        'features': [
            (-0.28, -0.76, 0.50, -0.026, 0.17),
            (0.44, -0.66, 0.60, 0.022, 0.18),
            (0.62, -0.36, 1.10, 0.017, 0.15),
            (-0.50, -0.54, 0.95, -0.015, 0.16),
            (0.10, 0.80, 0.72, 0.016, 0.20),
        ],
        'seed': 411.0,
    },
    'head': {
        'center': (0.0, -0.05, 1.98), 'radii': (0.68, 0.66, 0.64),
        'soft_k': 0.0,
        'features': [
            (0.34, -0.25, 2.46, 0.016, 0.11),
            (-0.36, -0.42, 2.16, -0.012, 0.10),
            (-0.10, 0.55, 2.25, 0.014, 0.15),
        ],
        'seed': 421.0,
    },
    'nose': {
        'keys': [
            (0.000, -0.540, 2.012, 0.172, 0.162),
            (0.004, -0.660, 2.010, 0.178, 0.168),
            (0.010, -0.800, 1.986, 0.158, 0.148),
            (0.016, -0.950, 1.946, 0.128, 0.118),
            (0.022, -1.085, 1.902, 0.098, 0.090),
            (0.027, -1.195, 1.866, 0.066, 0.060),
            (0.030, -1.270, 1.844, 0.040, 0.036),
            (0.031, -1.310, 1.832, 0.018, 0.017),
        ],
        'seed': 431.0,
    },
    # two flat obsidian-glass marble eyes, half sunk into the face: a/b are the
    # lateral / vertical radii of the oval, depth is along the face normal, and
    # `embed` pushes the centre below the snowball surface (more than half hidden)
    'eyes': {
        'L': {'x': 0.255, 'z': 2.222, 'a': 0.148, 'b': 0.130, 'depth': 0.090,
              'roll_deg': 7.0, 'embed': 0.037, 'seed': 441.0},
        'R': {'x': -0.255, 'z': 2.222, 'a': 0.148, 'b': 0.130, 'depth': 0.090,
              'roll_deg': -7.0, 'embed': 0.037, 'seed': 445.0},
    },
    'scarf_prefix': 'Snowman_Scarf',
    # Tall, slightly backward-flopped Santa hat: fat pear-shaped red cone bending
    # to the character's right (-X) with a big white pom-pom hanging off the tip,
    # sitting on a chunky rolled white brim that hugs the crown above the eyes.
    'hat': {
        'prefix': 'Snowman_Hat',
        'seed': 451.0,
        # one soft hand-pinched crease where the floppy cone begins to bend
        'fold': (0.34, 0.095, 0.080, 0.85),
        # (x, y, z, radius along X/bend plane, radius along Y)
        'spine': [
            (0.000, 0.015, 2.415, 0.425, 0.405),
            (0.000, 0.025, 2.665, 0.490, 0.450),
            (-0.022, 0.070, 2.935, 0.462, 0.416),
            (-0.095, 0.145, 3.205, 0.376, 0.336),
            (-0.235, 0.235, 3.420, 0.280, 0.250),
            (-0.405, 0.315, 3.550, 0.200, 0.185),
            (-0.575, 0.365, 3.545, 0.155, 0.150),
            (-0.700, 0.385, 3.445, 0.125, 0.125),
        ],
        'brim': {
            'center': (0.000, -0.035, 2.492),
            'major': (0.480, 0.458),
            'tube': 0.106,
            'tilt_deg': (2.5, -1.5, 0.0),
            'n_major': 144, 'n_minor': 32,
            'noise_low': 0.016, 'noise_fine': 0.0052, 'seed': 453.0,
        },
        'pom': {
            'center': (-0.855, 0.430, 3.285),
            'radii': (0.255, 0.258, 0.250),
            'rotation': (0.22, 0.12, 0.35),
            'seed': 461.0, 'noise_low': 0.021, 'noise_fine': 0.0065, 'lump': 0.075,
        },
    },
}

# Shadow twin: same snowball body and carrot silhouette, but ashen grey snow,
# black eyes made of two sewing buttons with bone-coloured X stitches, a black
# draped scarf slouched lower on the shoulders and a charcoal downturned mouth
# (corners drooping) so he reads as the cute snowman's angry dark doppelganger.
SNOWMAN_DARK = {
    'name': 'SnowmanDark',
    'variant': 'shadow',
    'eye_style': 'button',
    'scarf_placement': 'worn_dark',
    'body': dict(SNOWMAN['body']),
    'head': dict(SNOWMAN['head']),
    'nose': dict(SNOWMAN['nose']),
    'eyes': {
        # tilted with inner edges lower for a subtle glare
        'L': {'x': 0.258, 'z': 2.228, 'a': 0.158, 'b': 0.134, 'roll_deg': -8.0,
              'embed': 0.018, 'seed': 541.0},
        'R': {'x': -0.258, 'z': 2.228, 'a': 0.158, 'b': 0.134, 'roll_deg': 8.0,
              'embed': 0.018, 'seed': 545.0},
    },
    'button': {
        'hole_x': 0.33, 'hole_y': 0.33, 'hole_r': 0.0275, 'thread_r': 0.0105,
    },
    'mouth': {
        'seed': 571.0, 'out': 0.012,
        # (x, z, radius): an arched frown under the carrot, both corners drooping
        'keys': [
            (-0.238, 1.762, 0.014),
            (-0.212, 1.782, 0.026),
            (-0.155, 1.824, 0.034),
            (-0.080, 1.852, 0.037),
            (0.000, 1.860, 0.038),
            (0.080, 1.852, 0.037),
            (0.155, 1.824, 0.034),
            (0.212, 1.782, 0.026),
            (0.238, 1.762, 0.014),
        ],
    },
    'scarf_prefix': 'SnowmanDark_Scarf',
    'materials': make_snowman_dark_materials,
}


# ---------------------------------------------------------------------------
# Snowball builder
# ---------------------------------------------------------------------------

def _feat_gauss(p, f):
    fx, fy, fz, _amp, sig = f
    d2 = (p[0] - fx) ** 2 + (p[1] - fy) ** 2 + (p[2] - fz) ** 2
    return math.exp(-d2 / (2.0 * sig * sig))


def _softplus(x, k):
    if k <= 0.0:
        return x
    z = x / k
    if z > 30.0:
        return x
    if z < -30.0:
        return 0.0
    return k * math.log1p(math.exp(z))


def build_snow_ball(name, cfg, coll, material, lump=0.024):
    """Hand-rolled snowball: irregular ellipsoid, thumb dents, soft flat base."""
    cx, cy, cz = cfg['center']
    rx, ry, rz = cfg['radii']
    k = cfg.get('soft_k', 0.0)
    features = cfg.get('features', [])
    seed = cfg.get('seed', 0.0)
    n_phi, n_th = 144, 76
    verts = []
    faces = []

    def point(th, ph):
        st, ct = math.sin(th), math.cos(th)
        cp, sp = math.cos(ph), math.sin(ph)
        # low-frequency hand-rolled asymmetry (all ph terms use integer harmonics
        # so the ring closes seamlessly across ph = 0 / 2*pi)
        b = (1.0 + lump * (0.50 * math.sin(2.0 * ph + 0.45 + seed * 0.013) * st
                           + 0.34 * math.sin(3.0 * ph + 1.15 + 0.3 * th) * st
                           + 0.22 * math.sin(2.0 * th + ph + 0.7))
             + 0.010 * math.sin(3.0 * th + 0.9 + ph))
        p = [cx + rx * st * cp * b, cy + ry * st * sp * b, cz + rz * ct * b]
        if features:
            n = Vector(((p[0] - cx) / (rx * rx), (p[1] - cy) / (ry * ry),
                        (p[2] - cz) / (rz * rz)))
            if n.length > 1e-9:
                n.normalize()
                disp = sum(f[3] * _feat_gauss(p, f) for f in features)
                p[0] += n.x * disp
                p[1] += n.y * disp
                p[2] += n.z * disp
        p[2] = _softplus(p[2], k)
        return p

    # north pole
    verts.append(tuple(point(0.0, 0.0)))
    ring_start = []
    for i in range(1, n_th):
        th = math.pi * i / n_th
        ring_start.append(len(verts))
        for j in range(n_phi):
            ph = 2.0 * math.pi * j / n_phi
            verts.append(tuple(point(th, ph)))
    bottom = len(verts)
    verts.append(tuple(point(math.pi, 0.0)))

    for j in range(n_phi):
        faces.append((0, ring_start[0] + j, ring_start[0] + (j + 1) % n_phi))
    for i in range(len(ring_start) - 1):
        a0, b0 = ring_start[i], ring_start[i + 1]
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            faces.append((a0 + j, b0 + j, b0 + jn, a0 + jn))
    last = ring_start[-1]
    for j in range(n_phi):
        faces.append((bottom, last + (j + 1) % n_phi, last + j))

    # settle the lowest point of the body exactly on the tabletop
    if k > 0.0:
        zmin = min(v[2] for v in verts)
        verts = [(v[0], v[1], v[2] - zmin) for v in verts]

    obj = cs.mesh_object(name, verts, faces, coll, material)
    cs.add_surface_noise(obj, amp_low=0.017, freq_low=1.9, amp_fine=0.0058,
                         freq_fine=7.2, seed=seed, protect_ground=(k > 0.0),
                         ground_soft=0.10)
    if k > 0.0:
        zmin = min(v.co.z for v in obj.data.vertices)
        if zmin < 0.0:
            for v in obj.data.vertices:
                v.co.z -= zmin
        obj.data.update()
    return obj


# ---------------------------------------------------------------------------
# Carrot nose
# ---------------------------------------------------------------------------

def build_carrot_nose(name, cfg, coll, material):
    obj = bw.build_sweep_ellipse(
        name, cfg['keys'], coll, material, n_ref=(1.0, 0.0, 0.0),
        n_per_seg=14, n_sides=40, wobble=0.022, seed=cfg['seed'],
        noise_low=0.0060, noise_fine=0.0028, freq=2.6)
    obj['nose_root'] = tuple(cfg['keys'][0][:3])
    obj['nose_tip'] = tuple(cfg['keys'][-1][:3])
    return obj


# ---------------------------------------------------------------------------
# Flat obsidian-glass marble eyes, half sunk into the snowball
# ---------------------------------------------------------------------------

def _head_surface(spec, x, z):
    c = Vector(spec['head']['center'])
    rx, ry, rz = spec['head']['radii']
    u = (x - c.x) / rx
    w = (z - c.z) / rz
    v = -math.sqrt(max(0.03, 1.0 - u * u - w * w))
    p = Vector((c.x + u * rx, c.y + v * ry, c.z + w * rz))
    n = Vector((u / rx, v / ry, w / rz)).normalized()
    return p, n


def _eye_matrix(normal, roll_deg):
    """Local frame: +X = lateral across the face, +Y = up, +Z = outward normal."""
    n = Vector(normal).normalized()
    x = Vector((1.0, 0.0, 0.0)) - n * n.x
    if x.length < 1e-5:
        x = Vector((1.0, 0.0, 0.0))
    x.normalize()
    y = n.cross(x).normalized()
    R0 = Matrix((x, y, n)).transposed().to_4x4()
    return R0 @ Matrix.Rotation(math.radians(roll_deg), 4, 'Z')


def _build_marble_eye(name, M, a, b, depth, coll, material, seed):
    """Smooth flattened obsidian marble (prolate-in-Z ellipsoid) transformed by M.

    `a` = lateral radius, `b` = vertical radius, `depth` = radius along the face
    normal.  The centre is buried by `embed` so only a low, gently domed oval cap
    sits proud of the snowball, like a glass marble pressed halfway into clay.
    """
    n_phi, n_th = 72, 40
    verts, faces = [], []

    def point(th, ph):
        st, ct = math.sin(th), math.cos(th)
        # gentle hand-shaped irregularity; integer ph harmonics keep the ring seamless
        bump = 1.0 + 0.016 * (0.60 * math.sin(2.0 * ph + seed * 0.7) * st
                              + 0.30 * math.sin(3.0 * ph + 0.8 + seed * 0.3) * st
                              + 0.22 * math.sin(2.0 * th + ph + 0.4))
        local = Vector((a * st * math.cos(ph) * bump,
                        b * st * math.sin(ph) * bump,
                        depth * ct * bump))
        return tuple(M @ local)

    verts.append(point(0.0, 0.0))                  # front pole (+normal)
    ring_start = []
    for i in range(1, n_th):
        th = math.pi * i / n_th
        ring_start.append(len(verts))
        for j in range(n_phi):
            ph = 2.0 * math.pi * j / n_phi
            verts.append(point(th, ph))
    bottom = len(verts)
    verts.append(point(math.pi, 0.0))              # hidden back pole
    for j in range(n_phi):
        faces.append((0, ring_start[0] + j, ring_start[0] + (j + 1) % n_phi))
    for i in range(len(ring_start) - 1):
        a0, b0 = ring_start[i], ring_start[i + 1]
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            faces.append((a0 + j, b0 + j, b0 + jn, a0 + jn))
    last = ring_start[-1]
    for j in range(n_phi):
        faces.append((bottom, last + (j + 1) % n_phi, last + j))

    obj = cs.mesh_object(name, verts, faces, coll, material)
    cs.add_surface_noise(obj, amp_low=0.0012, freq_low=6.0, amp_fine=0.0005,
                         freq_fine=16.0, seed=seed)
    return obj


def build_marble_eye(side, spec, coll, mats):
    name = spec['name']
    e = spec['eyes'][side]
    surface, normal = _head_surface(spec, e['x'], e['z'])
    centre = surface - normal * e['embed']
    M = Matrix.Translation(centre) @ _eye_matrix(normal, e['roll_deg'])
    eye = _build_marble_eye(f'{name}_Eye_{side}', M, e['a'], e['b'], e['depth'],
                            coll, mats['marble'], e['seed'])
    eye['pivot'] = tuple(centre)
    eye['axis'] = tuple(normal)
    eye['front_pole'] = tuple(centre + normal * e['depth'])
    return eye


# ---------------------------------------------------------------------------
# Shadow-twin eyes: black sewing buttons with real holes + bone X-stitch thread
# ---------------------------------------------------------------------------

def _cylinder_mesh(name, radius, depth, n=28):
    verts = []
    for zs in (-0.5 * depth, 0.5 * depth):
        for j in range(n):
            a = 2.0 * math.pi * j / n
            verts.append((radius * math.cos(a), radius * math.sin(a), zs))
    faces = []
    for j in range(n):
        jn = (j + 1) % n
        faces.append((j, jn, n + jn, n + j))
    top = len(verts)
    verts.append((0.0, 0.0, 0.5 * depth))
    bot = len(verts)
    verts.append((0.0, 0.0, -0.5 * depth))
    for j in range(n):
        jn = (j + 1) % n
        faces.append((top, n + j, n + jn))
        faces.append((bot, jn, j))
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], faces)
    me.update()
    return me


def _build_button_base(name, M, a, b, coll, material, seed):
    """Lathe a chunky oval button (raised rim + dished centre), no holes yet."""
    # (normalised radius, height along the button normal)
    profile = [
        (0.42, -0.050), (0.80, -0.050), (0.95, -0.040), (1.015, -0.018),
        (1.030, 0.010), (1.005, 0.038), (0.940, 0.056), (0.840, 0.064),
        (0.750, 0.057), (0.640, 0.036), (0.520, 0.026), (0.300, 0.023),
    ]
    n_theta = 72
    verts = []
    for ri, (r, z) in enumerate(profile):
        for j in range(n_theta):
            ph = 2.0 * math.pi * j / n_theta
            # gentle hand-shaped irregularity in the rim
            lump = 1.0 + 0.014 * math.sin(3.0 * ph + seed) + 0.007 * math.sin(5.0 * ph + 1.3 + 0.2 * ri)
            lx = r * a * math.cos(ph) * lump
            ly = r * b * math.sin(ph) * lump
            verts.append(tuple(M @ Vector((lx, ly, z))))
    faces = []
    nr = len(profile)
    for i in range(nr - 1):
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            faces.append((i * n_theta + j, i * n_theta + jn,
                          (i + 1) * n_theta + jn, (i + 1) * n_theta + j))
    # caps (back = -Z, front = +Z in local button space)
    for (z, ring, flip) in ((-0.050, 0, True), (0.022, nr - 1, False)):
        cidx = len(verts)
        verts.append(tuple(M @ Vector((0.0, 0.0, z))))
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            if flip:
                faces.append((cidx, ring * n_theta + jn, ring * n_theta + j))
            else:
                faces.append((cidx, ring * n_theta + j, ring * n_theta + jn))
    obj = cs.mesh_object(name, verts, faces, coll, material)
    cs.add_surface_noise(obj, amp_low=0.0, amp_fine=0.0014, freq_fine=11.0, seed=seed)
    return obj


def _cut_button_holes(obj, M, a, b, hole_cfg, coll):
    """Punch four real thread holes through the button with exact booleans."""
    hx = hole_cfg['hole_x'] * a
    hy = hole_cfg['hole_y'] * b
    r = hole_cfg['hole_r']
    for sx in (1.0, -1.0):
        for sy in (1.0, -1.0):
            me = _cylinder_mesh('ButtonHoleCutter', r, 0.26, n=28)
            cutter = bpy.data.objects.new('ButtonHoleCutter', me)
            coll.objects.link(cutter)
            cutter.matrix_world = M @ Matrix.Translation(Vector((sx * hx, sy * hy, 0.020)))
            bpy.context.view_layer.update()
            mod = obj.modifiers.new('Hole', 'BOOLEAN')
            mod.operation = 'DIFFERENCE'
            mod.solver = 'EXACT'
            mod.object = cutter
            try:
                mod.material_mode = 'TRANSFER'
            except Exception:
                pass
            for o in bpy.context.selected_objects:
                o.select_set(False)
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.select_set(False)
            bpy.data.objects.remove(cutter, do_unlink=True)
            bpy.data.meshes.remove(me)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.update()


def _build_button_thread(name, M, a, b, hole_cfg, coll, material, seed):
    """X-stitch: two rounded thread loops arcing over the dished button centre."""
    hx = hole_cfg['hole_x'] * a
    hy = hole_cfg['hole_y'] * b
    r = hole_cfg['thread_r']
    dst = None
    for k, (sx, sy, lift) in enumerate(((1.0, 1.0, 0.0), (1.0, -1.0, 0.0035))):
        pts = [Vector((sx * hx, sy * hy, 0.014)),
               Vector((sx * hx * 0.80, sy * hy * 0.80, 0.034)),
               Vector((0.0, 0.0, 0.047 + lift)),
               Vector((-sx * hx * 0.80, -sy * hy * 0.80, 0.034 + lift * 0.5)),
               Vector((-sx * hx, -sy * hy, 0.014))]
        keys = []
        for p in pts:
            w = M @ p
            keys.append((w.x, w.y, w.z, r, r))
        n_ref = tuple(M.to_3x3() @ Vector((1.0, 0.0, 0.0)))
        t = bw.build_sweep_ellipse(
            f'{name}_tmp{k}', keys, coll, material, n_ref=n_ref, n_per_seg=7,
            n_sides=12, wobble=0.03, seed=seed + k * 3.7,
            noise_low=0.0012, noise_fine=0.0006, freq=4.0)
        if dst is None:
            dst = t
            dst.name = name
            dst.data.name = name + '_mesh'
        else:
            bw._append_mesh(dst, t, 0)
            me = t.data
            bpy.data.objects.remove(t, do_unlink=True)
            bpy.data.meshes.remove(me)
    return dst


def build_button_eye(side, spec, coll, mats):
    name = spec['name']
    e = spec['eyes'][side]
    surface, normal = _head_surface(spec, e['x'], e['z'])
    centre = surface + normal * e['embed']
    M = Matrix.Translation(centre) @ _eye_matrix(normal, e['roll_deg'])
    btn = _build_button_base(f'{name}_EyeButton_{side}', M, e['a'], e['b'],
                             coll, mats['button'], e['seed'])
    _cut_button_holes(btn, M, e['a'], e['b'], spec['button'], coll)
    btn['pivot'] = tuple(centre)
    btn['axis'] = tuple(normal)
    thread = _build_button_thread(f'{name}_EyeThread_{side}', M, e['a'], e['b'],
                                  spec['button'], coll, mats['thread'], e['seed'] + 20.0)
    return btn, thread


# ---------------------------------------------------------------------------
# Shadow-twin mouth: a thick charcoal clay stroke, corners turned down (angry)
# ---------------------------------------------------------------------------

def build_mouth(name, spec, coll, material):
    cfg = spec['mouth']
    c = spec['head']['center']
    rx, ry, rz = spec['head']['radii']
    keys = []
    for (x, z, r) in cfg['keys']:
        q = 1.0 - ((x - c[0]) / rx) ** 2 - ((z - c[2]) / rz) ** 2
        y = c[1] - ry * math.sqrt(max(0.02, q)) - cfg.get('out', 0.012)
        keys.append((x, y, z, r, r * 0.82))
    return bw.build_sweep_ellipse(
        name, keys, coll, material, n_ref=(0.0, 0.0, 1.0), n_per_seg=10,
        n_sides=24, wobble=0.030, seed=cfg['seed'], noise_low=0.0030,
        noise_fine=0.0015, freq=5.0)


# ---------------------------------------------------------------------------
# Independent Santa hat: floppy red cone + rolled white brim + white pom-pom
# ---------------------------------------------------------------------------

def build_snowman_hat(name, cfg, coll, mats):
    """Build the three separate hat meshes; none of them touches the snowball."""
    prefix = cfg.get('prefix', f'{name}_Hat')
    cone = bsn.build_hat_cone(
        f'{prefix}', cfg['spine'], coll, mats['hat_red'], n_per_seg=18, n_sides=64,
        seed=cfg.get('seed', 451.0), noise_low=0.019, noise_fine=0.0060,
        fold=cfg.get('fold'))
    cone['hat_part'] = 'cone'
    brim = bsn.build_hat_brim(f'{prefix}Brim', cfg['brim'], coll, mats['hat_trim'])
    brim['hat_part'] = 'brim'
    pom = cfg['pom']
    pom_obj = cs.build_eye_ball(
        f'{prefix}Pom', pom['center'], pom['radii'], pom.get('rotation', (0.0, 0.0, 0.0)),
        coll, mats['hat_trim'], segments=72, rings=40, seed=pom['seed'],
        noise_low=pom['noise_low'], noise_fine=pom['noise_fine'], lump=pom['lump'])
    pom_obj['hat_part'] = 'pom'
    return cone, brim, pom_obj


# ---------------------------------------------------------------------------
# Character builder
# ---------------------------------------------------------------------------

def build_character(spec, scene, coll_name=None, root_name=None, with_scarf=True):
    name = spec['name']
    coll = cs.new_collection(coll_name or name, scene)
    root = bpy.data.objects.new(root_name or name, None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.4
    coll.objects.link(root)
    mats = spec.get('materials', make_snowman_materials)()

    def adopt(obj):
        obj.parent = root
        return obj

    # ---- two hand-rolled snowballs + carrot nose -----------------------------
    body = build_snow_ball(f'{name}_Body', spec['body'], coll, mats['snow'])
    adopt(body)
    head = build_snow_ball(f'{name}_Head', spec['head'], coll, mats['snow'])
    adopt(head)
    nose = build_carrot_nose(f'{name}_Nose', spec['nose'], coll, mats['carrot'])
    adopt(nose)

    # ---- eyes: obsidian marbles (cute) or black sewing buttons (shadow) ------
    if spec.get('eye_style', 'marble') == 'button':
        for side in ('L', 'R'):
            btn, thread = build_button_eye(side, spec, coll, mats)
            adopt(btn)
            adopt(thread)
    else:
        for side in ('L', 'R'):
            eye = build_marble_eye(side, spec, coll, mats)
            adopt(eye)

    # ---- optional angry downturned mouth (shadow twin) -----------------------
    if spec.get('mouth'):
        mouth = build_mouth(f'{name}_Mouth', spec, coll, mats['mouth'])
        adopt(mouth)

    # ---- separate Santa hat pieces (cute Snowman only; never fused to the head)
    if spec.get('hat'):
        for obj in build_snowman_hat(name, spec['hat'], coll, mats):
            adopt(obj)

    # ---- separate scarf prop pieces (worn placement; shadow uses a lowered one)
    if with_scarf:
        groups = scf.build_scarf_meshes(spec.get('scarf_prefix', f'{name}_Scarf'),
                                        coll, mats,
                                        placement=spec.get('scarf_placement', 'worn'))
        for objs in groups.values():
            for obj in objs:
                adopt(obj)
    return root, coll


# ---------------------------------------------------------------------------
# Studio, cameras, lighting, render
# ---------------------------------------------------------------------------

def build_studio(scene, with_hat=False):
    """Charcoal studio.  `with_hat=True` reframes for the taller hat-wearing
    Snowman; `with_hat=False` keeps Shadow's original shorter framing."""
    coll = cs.new_collection('Studio', scene)
    stage_mat = cs.make_studio_material()
    cs.build_cyclorama(coll, stage_mat, floor_r=9.2, cove_r=4.4, height=24.0)
    cs.setup_world(scene, color=(0.012, 0.010, 0.009), strength=0.58)

    if with_hat:
        key = cs.add_area_light('Light_Key', (-4.8, -6.6, 6.6), (0.0, -0.15, 1.78), coll,
                                energy=1120.0, color=(1.0, 0.88, 0.76), size=5.4)
        fill = cs.add_area_light('Light_Fill', (6.0, -4.8, 3.9), (0.10, -0.20, 1.65), coll,
                                 energy=340.0, color=(0.72, 0.83, 1.0), size=5.8)
        rim = cs.add_area_light('Light_Rim', (2.2, 5.8, 6.3), (0.0, 0.0, 1.85), coll,
                                energy=1180.0, color=(1.0, 0.81, 0.64), size=4.2)
        rim2 = cs.add_area_light('Light_RimLeft', (-4.8, 3.8, 4.6), (-0.20, 0.0, 1.65), coll,
                                 energy=480.0, color=(0.78, 0.86, 1.0), size=3.6)
        top = cs.add_area_light('Light_TopSoft', (-0.4, -1.4, 8.6), (0.0, -0.20, 1.75), coll,
                                energy=250.0, color=(1.0, 0.94, 0.86), size=5.8)
    else:
        key = cs.add_area_light('Light_Key', (-4.6, -6.4, 6.2), (0.0, -0.20, 1.35), coll,
                                energy=1080.0, color=(1.0, 0.88, 0.76), size=5.2)
        fill = cs.add_area_light('Light_Fill', (5.8, -4.8, 3.6), (0.15, -0.25, 1.25), coll,
                                 energy=330.0, color=(0.72, 0.83, 1.0), size=5.8)
        rim = cs.add_area_light('Light_Rim', (2.2, 5.8, 5.8), (0.0, 0.0, 1.45), coll,
                                energy=1150.0, color=(1.0, 0.81, 0.64), size=4.2)
        rim2 = cs.add_area_light('Light_RimLeft', (-4.8, 3.8, 4.2), (-0.35, 0.0, 1.25), coll,
                                 energy=480.0, color=(0.78, 0.86, 1.0), size=3.6)
        top = cs.add_area_light('Light_TopSoft', (-0.4, -1.4, 8.2), (0.0, -0.25, 1.35), coll,
                                energy=220.0, color=(1.0, 0.94, 0.86), size=5.6)
    lights = {'key': key, 'fill': fill, 'rim': rim, 'rim2': rim2, 'top': top}

    cams = {}
    if with_hat:
        # tall framing: ~3.8 BU from the rounded base to the peak of the hat
        cams['hero'] = cs.make_camera('Cam_Hero', (3.65, -7.35, 2.72),
                                      (-0.10, -0.16, 1.94), coll, lens=56.0,
                                      dof_target=(-0.08, -0.70, 2.10), fstop=7.1)
        cams['front'] = cs.make_camera('Cam_Front', (0.0, -8.6, 1.90), (0.0, -0.20, 1.90),
                                       coll, ortho=True, ortho_scale=5.12)
        cams['threequarter'] = cs.make_camera('Cam_ThreeQuarter', (5.2, -7.5, 3.15),
                                              (-0.08, -0.16, 1.92), coll, ortho=True,
                                              ortho_scale=5.12)
        cams['side'] = cs.make_camera('Cam_Side', (8.6, -0.25, 1.92), (0.0, -0.25, 1.92),
                                      coll, ortho=True, ortho_scale=5.12)
        cams['top'] = cs.make_camera('Cam_Top', (0.0, -0.20, 11.0), (0.0, -0.20, 1.92),
                                     coll, ortho=True, ortho_scale=4.80)
        cams['back'] = cs.make_camera('Cam_Back', (0.0, 8.6, 1.92), (-0.08, -0.05, 1.92),
                                      coll, ortho=True, ortho_scale=5.12)
        cams['closeup'] = cs.make_camera('Cam_Closeup', (1.55, -3.40, 2.52),
                                         (-0.02, -0.58, 2.10), coll, lens=66.0,
                                         dof_target=(-0.04, -0.72, 2.18), fstop=5.6)
    else:
        cams['hero'] = cs.make_camera('Cam_Hero', (3.35, -6.45, 2.45), (0.02, -0.20, 1.34),
                                      coll, lens=62.0, dof_target=(0.0, -0.72, 1.92),
                                      fstop=7.1)
        cams['front'] = cs.make_camera('Cam_Front', (0.0, -8.6, 1.34), (0.0, -0.20, 1.34), coll,
                                       ortho=True, ortho_scale=3.55)
        cams['threequarter'] = cs.make_camera('Cam_ThreeQuarter', (4.9, -6.6, 2.65),
                                              (0.02, -0.18, 1.34), coll, ortho=True,
                                              ortho_scale=3.55)
        cams['side'] = cs.make_camera('Cam_Side', (8.6, -0.25, 1.34), (0.0, -0.25, 1.34), coll,
                                      ortho=True, ortho_scale=3.55)
        cams['top'] = cs.make_camera('Cam_Top', (0.0, -0.25, 10.0), (0.0, -0.25, 1.34), coll,
                                     ortho=True, ortho_scale=3.55)
        cams['back'] = cs.make_camera('Cam_Back', (0.0, 8.6, 1.34), (0.0, 0.0, 1.34), coll,
                                      ortho=True, ortho_scale=3.55)
        cams['closeup'] = cs.make_camera('Cam_Closeup', (1.45, -3.35, 2.42),
                                         (0.02, -0.58, 2.08), coll, lens=68.0,
                                         dof_target=(0.0, -0.68, 2.18), fstop=5.0)
    scene.camera = cams['hero']
    return cams, lights


def build_snowman_scene(scene, coll_name=None, root_name=None, asset_id='Snowman'):
    """Build Snowman (with rig) in an existing scene and stamp copyright metadata."""
    import rig_snowman
    root, coll = build_character(SNOWMAN, scene, coll_name=coll_name, root_name=root_name)
    arm = rig_snowman.build_rig(SNOWMAN, coll, root, asset_id)
    cn.stamp_root(root, asset_id=asset_id)
    cn.stamp_collection(coll, asset_id)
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
        raise SystemExit('Unknown --render value')
    if opts['out'] and not os.path.isabs(opts['out']):
        opts['out'] = os.path.join(ROOT, opts['out'])
    return opts


def main():
    import rig_snowman
    opts = parse_args(sys.argv)
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Snowman_Studio'

    root, coll, arm = build_snowman_scene(scene)
    cams, lights = build_studio(scene, with_hat=True)
    cs.setup_render(scene, samples=128, res=(1500, 1200), exposure=0.14)

    cn.stamp_scene(scene, asset_id='Snowman')
    scene['character'] = 'Snowman'
    scene['project'] = 'clay-snails'
    scene['license_notice'] = 'See COPYRIGHT.md; commercial use requires prior written permission.'

    bpy.context.view_layer.update()
    meshes = [o for o in coll.all_objects if o.type == 'MESH']
    print(f'[snowman] built in {time.time() - t0:.1f}s; root={root.name}, '
          f'objects={len(coll.all_objects)}, meshes={len(meshes)}, '
          f'verts={sum(len(o.data.vertices) for o in meshes)}, '
          f'bones={len(arm.data.bones)}')
    print('[snowman] bounds:', _bounds(meshes))

    if opts['save']:
        out_blend = opts['out'] or os.path.join(ROOT, 'Snowman.blend')
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)
        print(f'[snowman] saved {out_blend}')

    render_mode = opts['render']
    if render_mode == 'none':
        return

    renders = os.path.join(ROOT, 'renders')
    os.makedirs(renders, exist_ok=True)
    is_test = opts['test']
    prefix = '_test_' if is_test else ''
    hero_res = (750, 600) if is_test else (1500, 1200)
    ortho_res = (750, 600) if is_test else (1200, 960)
    spp_hero = 24 if is_test else 160
    spp_ortho = 24 if is_test else 110

    cs.render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}snowman_hero.png'),
                   res=hero_res, samples=spp_hero)
    if render_mode == 'all':
        for key in ('front', 'threequarter', 'side', 'top', 'back'):
            cs.render_view(scene, cams[key],
                           os.path.join(renders, f'{prefix}snowman_{key}.png'),
                           res=ortho_res, samples=spp_ortho)
        cs.render_view(scene, cams['closeup'],
                       os.path.join(renders, f'{prefix}snowman_closeup.png'),
                       res=hero_res, samples=spp_hero)
        # scarf removed -> bare snowman, proves the scarf is a separate prop
        scarf_objs = [o for o in coll.objects if o.name.startswith('Snowman_Scarf')]
        for o in scarf_objs:
            o.hide_render = True
        cs.render_view(scene, cams['hero'],
                       os.path.join(renders, f'{prefix}snowman_no_scarf.png'),
                       res=hero_res, samples=spp_hero)
        for o in scarf_objs:
            o.hide_render = False
        # hat removed -> bare-headed snowman still wearing his plaid scarf,
        # proves the hat is a separate prop just like the scarf
        hat_objs = [o for o in coll.objects if o.name.startswith('Snowman_Hat')]
        for o in hat_objs:
            o.hide_render = True
        cs.render_view(scene, cams['hero'],
                       os.path.join(renders, f'{prefix}snowman_no_hat.png'),
                       res=hero_res, samples=spp_hero)
        for o in hat_objs:
            o.hide_render = False
        # wind showcase: same snowman, scarf driven by its separate chain bones
        frames = [('a', 0.08, 1.25), ('b', 0.15, 1.25), ('c', 0.25, 1.25), ('d', 0.40, 1.25)]
        for label, t, wind in frames:
            rig_snowman.apply_pose(arm, 'breeze', t=t, params={'wind': wind}, frame=None, key=False)
            cs.render_view(scene, cams['hero'],
                           os.path.join(renders, f'{prefix}snowman_wind_{label}.png'),
                           res=ortho_res, samples=spp_ortho)
        rig_snowman.apply_pose(arm, 'rest')
    scene.camera = cams['hero']
    print(f'[snowman] done in {time.time() - t0:.1f}s')


def _bounds(objects):
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    bpy.context.view_layer.update()
    for o in objects:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            for i in range(3):
                lo[i] = min(lo[i], p[i]); hi[i] = max(hi[i], p[i])
    return [round(v, 3) for v in lo] + [round(v, 3) for v in hi]


if __name__ == '__main__':
    main()
