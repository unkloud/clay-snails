"""Build Snanta -- the clay snail in a floppy Santa hat -- as a standalone model.

Snanta is a new original character for the clay-snails project, modelled after
the hand-sculpted clay reference photos supplied by the author:

  * long, low, pill-shaped cream body (no separate neck; head and tail rounded)
  * thick, nearly round cinnamon-brown shell with a bold raised spiral coil
  * two cream eye stalks that fan out sideways and turn forward, tipped with
    charcoal-black clay balls
  * a red Santa hat sitting on the top-front of the shell: fat pear-shaped
    body, thick rolled white brim, a strong sideways (character's left, +Y)
    flop that ends in a big white pom-pom

Usage (inside Blender, from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_snanta.py -- --render all
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_snanta.py -- --render none
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_snanta.py -- --render hero --test

Options after `--`:
  --render none|hero|all   (default: hero)   --test (quick previews)
  --no-save                (do not write Snanta.blend)
  --out PATH               (override .blend path; relative to clay-snails/)

Outputs:
  Snanta.blend (git-ignored, regenerate any time)
  renders/snanta_hero.png, snanta_front.png, snanta_threequarter.png,
  snanta_side.png, snanta_top.png, snanta_back.png (plus _test_* for --test)
"""
import bpy
import os
import sys
import math
import time
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import copyright_notice as cn


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def make_snanta_materials():
    return {
        'body': cs.make_clay_material(
            'Clay_Body_Snanta_Cream', base_hex='#EACFB5', dark_hex='#CEAD8C',
            light_hex='#F8E4CF', roughness=0.90, spec=0.24, sheen=0.15,
            coarse_bump=(5.0, 5.0, 0.46, 0.022),
            fine_bump=(150.0, 2.6, 0.50, 0.0060),
            color_noise_scale=2.8, fine_color_scale=24.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=1.9),
        'shell': cs.make_clay_material(
            'Clay_Shell_Snanta_Cinnamon', base_hex='#8F4F30', dark_hex='#633621',
            light_hex='#AD6C48', roughness=0.93, spec=0.20, sheen=0.08,
            coarse_bump=(7.6, 5.8, 0.60, 0.026),
            fine_bump=(125.0, 3.0, 0.70, 0.0080),
            color_noise_scale=3.6, fine_color_scale=42.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=5.4),
        'eyes': cs.make_clay_material(
            'Clay_Eyes_Snanta_Charcoal', base_hex='#2B2928', dark_hex='#1A1918',
            light_hex='#454341', roughness=0.80, spec=0.30, sheen=0.08,
            coarse_bump=(9.0, 4.0, 0.32, 0.011),
            fine_bump=(112.0, 2.8, 0.52, 0.0048),
            color_noise_scale=6.0, fine_color_scale=58.0,
            ramp_positions=(0.36, 0.50, 0.64), seed_offset=9.6),
        'hat': cs.make_clay_material(
            'Clay_Hat_Snanta_SantaRed', base_hex='#8F141E', dark_hex='#6E0F17',
            light_hex='#AA2029', roughness=0.90, spec=0.22, sheen=0.12,
            coarse_bump=(6.0, 4.8, 0.46, 0.018),
            fine_bump=(160.0, 2.8, 0.52, 0.0055),
            color_noise_scale=3.0, fine_color_scale=30.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=13.2),
        'trim': cs.make_clay_material(
            'Clay_Hat_Snanta_SnowWhite', base_hex='#EEE9DF', dark_hex='#C9C1B3',
            light_hex='#FCF8F0', roughness=0.91, spec=0.22, sheen=0.20,
            coarse_bump=(8.0, 4.8, 0.54, 0.022),
            fine_bump=(185.0, 3.0, 0.54, 0.0060),
            color_noise_scale=3.4, fine_color_scale=34.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=17.8),
    }


# ---------------------------------------------------------------------------
# Character spec
# ---------------------------------------------------------------------------

SNANTA = {
    'name': 'Snanta',
    'body_keys': [
        (-1.255, 0.050, 0.250, 0.365),
        (-1.215, 0.170, 0.125, 0.450),
        (-1.125, 0.290, 0.060, 0.510),
        (-0.960, 0.370, 0.024, 0.538),
        (-0.700, 0.420, 0.008, 0.546),
        (-0.350, 0.438, 0.000, 0.548),
        (0.000, 0.442, 0.000, 0.548),
        (0.380, 0.440, 0.000, 0.544),
        (0.720, 0.430, 0.000, 0.536),
        (0.960, 0.405, 0.010, 0.526),
        (1.125, 0.355, 0.040, 0.510),
        (1.220, 0.265, 0.088, 0.472),
        (1.272, 0.155, 0.175, 0.414),
        (1.298, 0.050, 0.282, 0.352),
    ],
    'body_shape': None,
    'body_noise': (0.030, 1.20, 0.0075),
    'body_seed': 14.3,
    'body_res': (160, 80),
    'body_exponents': (3.05, 3.55),
    'shell': {
        'cx': -0.165, 'cz': 1.250, 'rx': 0.940, 'rz': 0.930,
        'h_center': 0.315, 'h_edge': 0.238, 'rho0': 0.94,
        'turns': 1.85, 'theta0': 215.0, 'r_out': 0.990, 'r_in': 0.105,
        'groove_depth': 0.112, 'groove_width': 0.052, 'band_bulge': 0.078,
        'wobble': [(2, 0.012, 2.1), (3, 0.018, 0.6), (5, 0.008, 1.55), (7, 0.004, 0.2)],
        'notch': (math.radians(215.0), 0.012, 0.050),
        'n_theta': 324, 'n_face': 82, 'n_rim': 14,
        'noise_low': 0.012, 'noise_freq': 1.65,
        'noise_fine': 0.0038, 'seed': 12.4,
    },
    'stalks': [
        {   # character's left (+Y): slightly bigger, a touch higher
            'name': 'EyeStalk_L',
            'keys': [
                (0.860, 0.130, 0.335, 0.125),
                (0.878, 0.220, 0.520, 0.106),
                (0.955, 0.380, 0.682, 0.093),
                (1.075, 0.555, 0.772, 0.086),
                (1.200, 0.685, 0.815, 0.080),
                (1.300, 0.742, 0.828, 0.077),
            ],
            'ball': {'name': 'EyeBall_L', 'center': (1.362, 0.757, 0.834),
                     'radii': (0.148, 0.153, 0.151), 'rotation': (0.16, 0.28, 0.12),
                     'seed': 24.0, 'noise_low': 0.014, 'noise_fine': 0.0050, 'lump': 0.070},
        },
        {   # character's right (-Y): mirrored curve with a slight hand-made offset
            'name': 'EyeStalk_R',
            'keys': [
                (0.880, -0.130, 0.335, 0.125),
                (0.892, -0.220, 0.530, 0.106),
                (0.982, -0.380, 0.702, 0.093),
                (1.110, -0.548, 0.800, 0.086),
                (1.238, -0.668, 0.850, 0.080),
                (1.338, -0.720, 0.864, 0.077),
            ],
            'ball': {'name': 'EyeBall_R', 'center': (1.400, -0.734, 0.872),
                     'radii': (0.145, 0.150, 0.148), 'rotation': (-0.12, 0.22, -0.16),
                     'seed': 27.5, 'noise_low': 0.014, 'noise_fine': 0.0050, 'lump': 0.070},
        },
    ],
    'hat': {
        # (x, y, z, radius along X, radius along the bend plane)
        'spine': [
            (0.035, 0.000, 2.125, 0.360, 0.330),
            (0.045, 0.000, 2.430, 0.455, 0.420),
            (0.020, 0.020, 2.740, 0.445, 0.395),
            (-0.025, 0.130, 3.020, 0.370, 0.330),
            (-0.085, 0.320, 3.220, 0.285, 0.255),
            (-0.110, 0.550, 3.310, 0.220, 0.210),
            (-0.075, 0.770, 3.330, 0.180, 0.180),
            (0.020, 0.930, 3.290, 0.155, 0.155),
        ],
        'brim': {
            'center': (0.030, 0.000, 2.170),
            'major': (0.375, 0.335),
            'tube': 0.145,
            'tilt_deg': (0.0, 8.0, 0.0),
            'n_major': 112, 'n_minor': 28,
            'noise_low': 0.016, 'noise_fine': 0.0050, 'seed': 31.0,
        },
    },
    'pom': {
        'center': (0.120, 1.085, 3.245),
        'radii': (0.312, 0.318, 0.308),
        'rotation': (0.20, 0.10, 0.35),
        'seed': 36.0, 'noise_low': 0.024, 'noise_fine': 0.0075, 'lump': 0.075,
    },
    'materials': make_snanta_materials,
}


# ---------------------------------------------------------------------------
# Coil shell: thick clay disc with bold, rounded rope-coil spiral relief
# ---------------------------------------------------------------------------

def build_coil_shell(name, spec, collection, material):
    """Build Snanta's fat cinnamon-roll shell.

    Same closed disc topology as clay_studio.build_shell (front face, rounded
    rim, back face), but the spiral profile is a *band* profile: wide raised
    coils separated by deep, narrow creases, instead of Terry/Pedro's incised
    groove in an otherwise smooth pillow.  Both faces carry the spiral.
    """
    cx, cz = spec['cx'], spec['cz']
    rx, rz = spec['rx'], spec['rz']
    Hc, He = spec['h_center'], spec['h_edge']
    rho0 = spec.get('rho0', 0.94)
    turns = spec['turns']
    theta0 = math.radians(spec['theta0'])
    R_out, R_in = spec['r_out'], spec['r_in']
    g_depth = spec['groove_depth']
    g_width = spec['groove_width']
    bulge = spec.get('band_bulge', 0.03)
    wobble = spec.get('wobble', [])
    notch = spec.get('notch')
    n_theta = spec.get('n_theta', 320)
    n_face = spec.get('n_face', 80)
    n_rim = spec.get('n_rim', 14)

    k_spiral = 2.0 * math.pi * turns / (R_out - R_in)

    def R_of(theta):
        R = 1.0
        for h, amp, ph in wobble:
            R += amp * math.sin(h * theta + ph)
        if notch is not None:
            th_n, depth_n, width_n = notch
            R -= depth_n * math.exp(-0.5 * (cs.wrap_pi(theta - th_n) / width_n) ** 2)
        return R

    def base_h(q):
        u = cs.smoothstep(0.0, rho0 * 0.985, q)
        return Hc + (He - Hc) * u

    def coil_relief(q, theta):
        s = (R_out - q) / (R_out - R_in)
        if s <= -0.07 or s >= 1.03:
            return 0.0
        fade = cs.smoothstep(-0.07, 0.035, s) * (1.0 - cs.smoothstep(0.93, 1.03, s))
        if fade <= 0.0:
            return 0.0
        # Clockwise inward on the -Y face (matches the reference clay coil).
        th_g = theta0 - 2.0 * math.pi * turns * s
        phase = cs.wrap_pi(theta - th_g)
        d = q * abs(phase) / math.sqrt(1.0 + (k_spiral * q) ** 2)
        if d < g_width:
            g = 0.5 + 0.5 * math.cos(math.pi * d / g_width)
        else:
            g = 0.0
        g *= fade
        # Rounded rope-coil profile: a sine-squared crest between creases,
        # then a deep narrow crease cut at the groove centreline.
        v = abs(phase) / (2.0 * math.pi)          # 0 at crease, 0.5 at band crest
        crest = math.sin(math.pi * v) ** 2
        return (bulge * crest - g_depth * g) * fade

    def face_height(q, theta):
        return base_h(q) + coil_relief(q, theta)

    verts = []
    faces = []
    ring_indices = []

    # front centre (-Y side, faces the main camera)
    verts.append((cx, -face_height(0.0, 0.0), cz))

    # front face rings
    for i in range(1, n_face + 1):
        rho = rho0 * i / n_face
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            q = rho * R_of(th)
            x = cx + rx * q * math.cos(th)
            z = cz + rz * q * math.sin(th)
            ring.append(len(verts))
            verts.append((x, -face_height(q, th), z))
        ring_indices.append(ring)

    # rounded rim, front junction (beta=0) -> back junction (beta=pi)
    for k in range(1, n_rim):
        beta = math.pi * k / n_rim
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            R = R_of(th)
            fr = rho0 + (1.0 - rho0) * math.sin(beta)
            q = fr * R
            x = cx + rx * q * math.cos(th)
            z = cz + rz * q * math.sin(th)
            qj = rho0 * R
            Hj = base_h(qj)
            rel = coil_relief(q, th)
            y = -Hj * math.cos(beta) + rel
            ring.append(len(verts))
            verts.append((x, y, z))
        ring_indices.append(ring)

    # back face rings, rim inward
    for i in range(n_face, 0, -1):
        rho = rho0 * i / n_face
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            q = rho * R_of(th)
            x = cx + rx * q * math.cos(th)
            z = cz + rz * q * math.sin(th)
            ring.append(len(verts))
            verts.append((x, face_height(q, th), z))
        ring_indices.append(ring)

    # back centre
    back_center = len(verts)
    verts.append((cx, face_height(0.0, 0.0), cz))

    def connect(ra, rb):
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            faces.append((ra[j], ra[jn], rb[jn], rb[j]))

    first = ring_indices[0]
    for j in range(n_theta):
        jn = (j + 1) % n_theta
        faces.append((0, first[jn], first[j]))
    for r in range(len(ring_indices) - 1):
        connect(ring_indices[r], ring_indices[r + 1])
    last = ring_indices[-1]
    for j in range(n_theta):
        jn = (j + 1) % n_theta
        faces.append((back_center, last[j], last[jn]))

    obj = cs.mesh_object(name, verts, faces, collection, material)
    cs.add_surface_noise(obj, amp_low=spec.get('noise_low', 0.010),
                         freq_low=spec.get('noise_freq', 1.7),
                         amp_fine=spec.get('noise_fine', 0.0035),
                         freq_fine=6.0, seed=spec.get('seed', 0.0))
    return obj


# ---------------------------------------------------------------------------
# Santa hat
# ---------------------------------------------------------------------------

def _catmull_5(keys, n_per_seg):
    """Catmull-Rom interpolation for 5-tuples (x, y, z, rx, ry)."""
    out = []
    for i in range(len(keys) - 1):
        p0 = keys[max(i - 1, 0)]
        p1 = keys[i]
        p2 = keys[i + 1]
        p3 = keys[min(i + 2, len(keys) - 1)]
        for s in range(n_per_seg):
            t = s / n_per_seg
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2.0 * p1[k]) + (-p0[k] + p2[k]) * t +
                       (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2 +
                       (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3)
                for k in range(5)))
    out.append(tuple(keys[-1]))
    return out


def build_hat_cone(name, spine, collection, material, n_per_seg=16, n_sides=56,
                   seed=21.0, noise_low=0.021, noise_fine=0.0060, fold=None):
    """Floppy red Santa-hat cone along a curved spine with elliptical sections.

    Writes a POINT float attribute `hat_t` (0 at the brim, 1 at the tip) so
    the armature rig can blend hat_base -> hat_tip weights along the bend.
    `fold` (optional) = (t_centre, depth, width, phase) presses one soft
    hand-pinched crease around the cone at arc parameter `t_centre`.
    """
    chain = _catmull_5(spine, n_per_seg)
    centers = [Vector(p[:3]) for p in chain]
    rxs = [max(0.035, p[3]) for p in chain]
    rys = [max(0.035, p[4]) for p in chain]
    n = len(centers)

    # arc-length parameter for rig weights
    dist = [0.0]
    for i in range(1, n):
        dist.append(dist[-1] + (centers[i] - centers[i - 1]).length)
    total = max(1e-9, dist[-1])
    ts = [d / total for d in dist]

    verts, vts = [], []
    prev_T, N = None, None
    for i in range(n):
        if i == 0:
            T = (centers[1] - centers[0]).normalized()
        elif i == n - 1:
            T = (centers[-1] - centers[-2]).normalized()
        else:
            T = (centers[i + 1] - centers[i - 1]).normalized()
        if N is None:
            ref = Vector((1.0, 0.0, 0.0))
            N = (ref - T * ref.dot(T)).normalized()
        else:
            N = prev_T.rotation_difference(T) @ N
            N = (N - T * N.dot(T)).normalized()
        B = T.cross(N).normalized()
        prev_T = T
        ti = i / max(1, n - 1)
        fold_w = 0.0
        fold_ph = 0.0
        if fold is not None:
            ft, fd, fw, fold_ph = fold
            fold_w = fd * math.exp(-((ti - ft) / max(1e-5, fw)) ** 2)
        for j in range(n_sides):
            a = 2.0 * math.pi * j / n_sides
            # gentle hand-rolled lumpiness, slightly different each ring
            wob = 1.0 + 0.052 * math.sin(3.0 * a + 0.5 + i * 0.045) + \
                0.030 * math.sin(2.0 * a - 0.9 + i * 0.027)
            if fold_w > 0.0:
                # one soft diagonal pinch: makes the clay read as hand-folded
                wob *= 1.0 - fold_w * (0.64 + 0.36 * math.sin(a + fold_ph + ti * 2.6))
            # the brim end is tucked in; the tip narrows into the pom-pom
            rxp = rxs[i] * wob
            ryp = rys[i] * (2.0 - wob)
            p = centers[i] + N * (math.cos(a) * rxp) + B * (math.sin(a) * ryp)
            verts.append(tuple(p))
            vts.append(ts[i])
    faces = []
    for i in range(n - 1):
        for j in range(n_sides):
            a = i * n_sides + j
            b = i * n_sides + (j + 1) % n_sides
            c = (i + 1) * n_sides + (j + 1) % n_sides
            d = (i + 1) * n_sides + j
            faces.append((a, b, c, d))
    # caps (both ends are hidden: base inside brim, tip inside pom-pom)
    T0 = (centers[1] - centers[0]).normalized()
    c0 = len(verts)
    verts.append(tuple(centers[0] - T0 * 0.03))
    vts.append(0.0)
    for j in range(n_sides):
        faces.append((c0, (j + 1) % n_sides, j))
    T1 = (centers[-1] - centers[-2]).normalized()
    c1 = len(verts)
    base = (n - 1) * n_sides
    verts.append(tuple(centers[-1] + T1 * 0.03))
    vts.append(1.0)
    for j in range(n_sides):
        faces.append((c1, base + j, base + (j + 1) % n_sides))

    obj = cs.mesh_object(name, verts, faces, collection, material)
    attr = obj.data.attributes.new('hat_t', 'FLOAT', 'POINT')
    for i, t in enumerate(vts):
        attr.data[i].value = t
    cs.add_surface_noise(obj, amp_low=noise_low, freq_low=2.05,
                         amp_fine=noise_fine, freq_fine=6.6, seed=seed)
    obj['hat_spine_start'] = tuple(spine[0][:3])
    obj['hat_spine_end'] = tuple(spine[-1][:3])
    return obj


def build_hat_brim(name, brim, collection, material):
    """Thick rolled white brim: a lumpy, slightly tilted torus."""
    cx, cy, cz = brim['center']
    amaj, bmaj = brim['major']
    tube = brim['tube']
    tilt = Euler(tuple(math.radians(a) for a in brim.get('tilt_deg', (0, 0, 0))), 'XYZ').to_matrix()
    n_major = brim.get('n_major', 112)
    n_minor = brim.get('n_minor', 28)

    verts, faces = [], []
    for i in range(n_major):
        a = 2.0 * math.pi * i / n_major
        # uneven hand-rolled ring: broad lumps and a slightly wobbling centreline
        lump = 1.0 + 0.048 * math.sin(3.0 * a + 0.7) + 0.032 * math.sin(5.0 * a + 2.1) + \
            0.018 * math.sin(2.0 * a - 0.4)
        lift = 0.018 * math.sin(2.0 * a + 0.3)
        ring_rx = amaj * lump
        ring_ry = bmaj * lump
        cxa, cya = ring_rx * math.cos(a), ring_ry * math.sin(a)
        rt = tube * (1.0 + 0.075 * math.sin(4.0 * a + 0.4) + 0.042 * math.sin(7.0 * a + 1.3))
        for j in range(n_minor):
            b = 2.0 * math.pi * j / n_minor
            # fat roll, slightly flattened vertically (z of the hat axis)
            rb = rt * (1.0 + 0.035 * math.sin(3.0 * b + 1.1 + a * 2.0))
            lx = cxa + rb * math.cos(b) * math.cos(a)
            ly = cya + rb * math.cos(b) * math.sin(a)
            lz = rb * 0.95 * math.sin(b) + lift
            w = tilt @ Vector((lx, ly, lz))
            verts.append((cx + w.x, cy + w.y, cz + w.z))
    for i in range(n_major):
        inx = i * n_minor
        ipx = ((i + 1) % n_major) * n_minor
        for j in range(n_minor):
            jn = (j + 1) % n_minor
            faces.append((inx + j, ipx + j, ipx + jn, inx + jn))
    obj = cs.mesh_object(name, verts, faces, collection, material)
    cs.add_surface_noise(obj, amp_low=brim.get('noise_low', 0.016), freq_low=2.05,
                         amp_fine=brim.get('noise_fine', 0.0050), freq_fine=6.8,
                         seed=brim.get('seed', 31.0))
    return obj


# ---------------------------------------------------------------------------
# Character builder
# ---------------------------------------------------------------------------

def build_character(spec, scene, coll_name=None, root_name=None):
    name = spec['name']
    coll = cs.new_collection(coll_name or name, scene)
    root = bpy.data.objects.new(root_name or name, None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.4
    coll.objects.link(root)

    mats = spec['materials']()
    nl, fl, nf = spec['body_noise']
    n_x, n_phi = spec.get('body_res', (160, 80))
    n_top, n_bot = spec.get('body_exponents', (2.18, 2.65))
    body = cs.build_body(f"{name}_Body", spec['body_keys'], coll, mats['body'],
                         n_x=n_x, n_phi=n_phi, n_top=n_top, n_bot=n_bot,
                         noise_low=nl, freq_low=fl, noise_fine=nf,
                         seed=spec.get('body_seed', 14.3),
                         extra_shape=spec.get('body_shape'))
    body.parent = root

    shell = build_coil_shell(f"{name}_Shell", spec['shell'], coll, mats['shell'])
    shell.parent = root

    for st in spec['stalks']:
        stalk = cs.build_stalk(f"{name}_{st['name']}", st['keys'], coll, mats['body'],
                               seed=4.0 if st['name'].endswith('_R') else 9.0,
                               n_per_seg=16, n_sides=24, wobble=0.032,
                               noise_low=0.0065, noise_fine=0.0026)
        stalk.parent = root
        b = st['ball']
        ball = cs.build_eye_ball(f"{name}_{b['name']}", b['center'], b['radii'],
                                 b['rotation'], coll, mats['eyes'], segments=64, rings=32,
                                 seed=b['seed'], noise_low=b['noise_low'],
                                 noise_fine=b['noise_fine'], lump=b['lump'])
        ball.parent = root

    # Santa hat: floppy cone + rolled brim + pom-pom
    hat = build_hat_cone(f"{name}_Hat", spec['hat']['spine'], coll, mats['hat'])
    hat.parent = root
    brim = build_hat_brim(f"{name}_HatBrim", spec['hat']['brim'], coll, mats['trim'])
    brim.parent = root
    pom = spec['pom']
    pom_obj = cs.build_eye_ball(f"{name}_HatPom", pom['center'], pom['radii'],
                                pom.get('rotation', (0.0, 0.0, 0.0)), coll, mats['trim'],
                                segments=72, rings=40, seed=pom['seed'],
                                noise_low=pom['noise_low'], noise_fine=pom['noise_fine'],
                                lump=pom['lump'])
    pom_obj.parent = root
    return root, coll


# ---------------------------------------------------------------------------
# Studio, cameras, lighting, render
# ---------------------------------------------------------------------------

def build_studio(scene):
    coll = cs.new_collection('Studio', scene)
    stage_mat = cs.make_studio_material()
    cs.build_cyclorama(coll, stage_mat, floor_r=8.6, cove_r=4.2, height=24.0)
    cs.setup_world(scene)

    key = cs.add_area_light('Light_Key', (-4.4, -6.2, 6.0), (0.0, 0.0, 1.80), coll,
                            energy=980.0, color=(1.0, 0.87, 0.74), size=5.0)
    fill = cs.add_area_light('Light_Fill', (5.6, -4.8, 3.6), (0.2, 0.0, 1.65), coll,
                             energy=290.0, color=(0.72, 0.83, 1.0), size=5.6)
    rim = cs.add_area_light('Light_Rim', (1.9, 5.8, 5.6), (0.0, 0.1, 2.05), coll,
                            energy=840.0, color=(1.0, 0.80, 0.62), size=4.0)
    top = cs.add_area_light('Light_TopSoft', (-0.4, -1.4, 8.0), (0.0, 0.1, 1.80), coll,
                            energy=195.0, color=(1.0, 0.94, 0.86), size=5.4)
    lights = {'key': key, 'fill': fill, 'rim': rim, 'top': top}

    cams = {}
    cams['hero'] = cs.make_camera('Cam_Hero', (5.35, -7.05, 3.42), (0.18, 0.24, 1.72), coll,
                                  lens=64.0, dof_target=(0.36, 0.20, 1.88), fstop=6.3)
    cams['front'] = cs.make_camera('Cam_Front', (0.0, -6.6, 2.15), (0.03, 0.16, 1.76), coll,
                                   ortho=True, ortho_scale=5.50)
    cams['threequarter'] = cs.make_camera('Cam_ThreeQuarter', (4.9, -6.0, 3.55), (0.08, 0.26, 1.76), coll,
                                          ortho=True, ortho_scale=5.50)
    cams['side'] = cs.make_camera('Cam_Side_HeadOn', (6.6, 0.15, 2.20), (0.10, 0.34, 1.76), coll,
                                  ortho=True, ortho_scale=5.50)
    cams['top'] = cs.make_camera('Cam_Top', (0.06, 0.30, 10.5), (0.06, 0.30, 1.76), coll,
                                 ortho=True, ortho_scale=5.50)
    cams['back'] = cs.make_camera('Cam_Back', (0.0, 6.6, 2.15), (0.03, 0.16, 1.76), coll,
                                  ortho=True, ortho_scale=5.50)
    scene.camera = cams['hero']
    return cams, lights


def build_snanta_scene(scene, coll_name=None, root_name=None):
    """Build Snanta in an existing scene and stamp the copyright metadata."""
    root, coll = build_character(SNANTA, scene, coll_name=coll_name, root_name=root_name)
    cn.stamp_root(root, asset_id='Snanta')
    cn.stamp_collection(coll, 'Snanta')
    return root, coll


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
    scene.name = 'Snanta_Studio'

    root, coll = build_snanta_scene(scene)
    cams, lights = build_studio(scene)
    cs.setup_render(scene, samples=128, res=(1500, 1200), exposure=0.15)

    # Project-wide copyright notice: scene properties + embedded COPYRIGHT text.
    cn.stamp_scene(scene, asset_id='Snanta')
    scene['character'] = 'Snanta'
    scene['project'] = 'clay-snails'
    scene['license_notice'] = 'See COPYRIGHT.md; commercial use requires prior written permission.'

    bpy.context.view_layer.update()
    print(f'[snanta] built in {time.time() - t0:.1f}s; root={root.name}, objects={len(coll.all_objects)}')

    if opts['save']:
        out_blend = opts['out'] or os.path.join(ROOT, 'Snanta.blend')
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)
        print(f'[snanta] saved {out_blend}')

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
        cs.render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}snanta_hero.png'),
                       res=hero_res(), samples=24 if is_test else 160)
    elif render_mode == 'all':
        cs.render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}snanta_hero.png'),
                       res=hero_res(), samples=24 if is_test else 160)
        for key in ('front', 'threequarter', 'side', 'top', 'back'):
            cs.render_view(scene, cams[key], os.path.join(renders, f'{prefix}snanta_{key}.png'),
                           res=ortho_res(), samples=24 if is_test else 110)
    scene.camera = cams['hero']
    print(f'[snanta] done in {time.time() - t0:.1f}s')


if __name__ == '__main__':
    main()
