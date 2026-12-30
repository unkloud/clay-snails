"""Build Coda -- the soft, piano-ready clay octopus -- from scratch.

Original character, inspired by the author's hand-sculpted yellow clay octopus
photos.  This is the "cute" redesign:

  * soft butter-yellow clay body with a pointed, slightly leaning mantle hood
    and two charcoal oval eyes with tiny pressed-clay catchlights
  * eight tentacles, each a separate object (`Octopus_Tentacle_01..08`), each
    with its own origin at the root and its own two-row -> one-row sucker run
  * tentacles are slimmer and more tapered than the toy: soft rounded curls,
    dexterous "fingertips", several lifted as if ready to play
  * real octopus texture, restrained: pale pressed sucker cups on the underside
    (two staggered rows proximally, single row toward the tip), soft skin
    papillae on the upper side, hand-rolled wobble, thumb dents and fine clay
    grain / fingerprint ridges
  * octopus studio: deep teal seamless bowl, warm key, cool fill, amber rim

Usage (from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_octopus.py -- --render all
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_octopus.py -- --render none
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_octopus.py -- --render test --views hero,top,closeup

Outputs:
  Octopus.blend
  renders/octopus_hero.png        hero 3/4 portrait (1500x1200)
  renders/octopus_closeup.png     face + front arms + sucker hand
  renders/octopus_suckers.png     macro of sucker cups on the raised arm
  renders/octopus_face.png        eyes, hood, thumbprints
  renders/octopus_front.png, octopus_side.png, octopus_back.png,
  renders/octopus_top.png         orthographic turnaround (top is 1100x1100)
  renders/octopus_sheet.png       contact sheet (compose with scripts/make_octopus_sheet.py)
"""
import bpy
import bmesh
import math
import os
import random
import sys
import time
from mathutils import Vector, Euler, Matrix, Quaternion, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import clay_studio as cs
import copyright_notice as cn


# ---------------------------------------------------------------------------
# Small math helpers
# ---------------------------------------------------------------------------

def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(a, b, x):
    if a == b:
        return 0.0 if x < a else 1.0
    t = clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def gauss(x, mu, sigma):
    d = (x - mu) / sigma
    return math.exp(-0.5 * d * d)


def wrap_pi(a):
    while a <= -math.pi:
        a += 2.0 * math.pi
    while a > math.pi:
        a -= 2.0 * math.pi
    return a


def fbm(p, octaves=3, freq=1.0, gain=0.5, offset=0.0):
    v = Vector((p[0] * freq + offset, p[1] * freq + offset * 0.37 + 4.1,
                p[2] * freq - offset * 0.61 - 2.3))
    total = 0.0
    norm = 0.0
    amp = 1.0
    for _ in range(octaves):
        total += amp * noise.noise(v)
        norm += amp
        amp *= gain
        v = v * 2.03 + Vector((13.1, 7.7, 5.3))
    return total / norm


def hermite_keys(keys, x, monotone=False):
    """Cubic Hermite interpolation through sorted (x, y...) rows, clamped ends."""
    n = len(keys)
    if x <= keys[0][0]:
        return keys[0][1:]
    if x >= keys[-1][0]:
        return keys[-1][1:]
    i = 0
    while i < n - 2 and x > keys[i + 1][0]:
        i += 1
    x0, x1 = keys[i][0], keys[i + 1][0]
    h = x1 - x0
    t = (x - x0) / h
    t2, t3 = t * t, t * t * t
    h00 = 2 * t3 - 3 * t2 + 1
    h10 = t3 - 2 * t2 + t
    h01 = -2 * t3 + 3 * t2
    h11 = t3 - t2
    out = []
    for c in range(1, len(keys[0])):
        ys = [k[c] for k in keys]
        def slope(j):
            if j == 0:
                return (ys[1] - ys[0]) / (keys[1][0] - keys[0][0]) * 0.55
            if j == n - 1:
                return (ys[-1] - ys[-2]) / (keys[-1][0] - keys[-2][0]) * 0.55
            return (ys[j + 1] - ys[j - 1]) / (keys[j + 1][0] - keys[j - 1][0])
        m0, m1 = slope(i), slope(i + 1)
        if monotone:
            d = (ys[i + 1] - ys[i]) / h
            if abs(d) < 1e-9:
                m0 = m1 = 0.0
            else:
                if m0 / d < 0.0:
                    m0 = 0.0
                if m1 / d < 0.0:
                    m1 = 0.0
                m0 = max(-3.0 * d, min(3.0 * d, m0)) * 0.62
                m1 = max(-3.0 * d, min(3.0 * d, m1)) * 0.62
        out.append(h00 * ys[i] + h10 * h * m0 + h01 * ys[i + 1] + h11 * h * m1)
    return tuple(out)


def catmull_chain(points, n_per_seg):
    """Centripetal Catmull-Rom chain: no cusps or overshoot on uneven chords."""
    pts = [Vector(p) for p in points]
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    alpha = 0.5
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        t0 = 0.0
        t1 = t0 + max(1e-5, (p1 - p0).length) ** alpha
        t2 = t1 + max(1e-5, (p2 - p1).length) ** alpha
        t3 = t2 + max(1e-5, (p3 - p2).length) ** alpha
        for k in range(n_per_seg):
            t = t1 + (t2 - t1) * (k / n_per_seg)
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(pts[-1])
    return out


# ---------------------------------------------------------------------------
# Character specification
# ---------------------------------------------------------------------------

# Yellow polymer clay, matched to the sunny butter-yellow of the reference toy.
COL_BODY = ('#F6D011', '#DDB10A', '#FFE848')
COL_SUCKER = ('#FFE68C', '#DDAE4D', '#FFF8D8')
COL_EYE = ('#25211E', '#090808', '#3D3731')
COL_BLUSH = ('#F7B445', '#E89A2C', '#FBCB70')

# Body loft: (z, half-width X, half-depth Y, centre X, centre Y).
# Rounded bulb at the bottom, a soft pinch, then a pointed hood leaning back/left.
BODY_KEYS = [
    (0.320, 0.018, 0.018, 0.000, 0.000),
    (0.370, 0.185, 0.170, 0.000, 0.000),
    (0.470, 0.365, 0.330, 0.000, -0.005),
    (0.620, 0.510, 0.462, 0.000, -0.022),
    (0.800, 0.608, 0.538, 0.000, -0.038),
    (0.980, 0.622, 0.548, 0.000, -0.040),
    (1.120, 0.600, 0.530, 0.004, -0.034),
    (1.260, 0.552, 0.496, 0.012, -0.020),
    (1.345, 0.522, 0.474, 0.016, -0.010),
    (1.425, 0.580, 0.514, 0.022, 0.008),
    (1.600, 0.598, 0.532, 0.034, 0.045),
    (1.840, 0.562, 0.508, 0.060, 0.105),
    (2.100, 0.495, 0.456, 0.090, 0.172),
    (2.350, 0.398, 0.374, 0.122, 0.242),
    (2.590, 0.286, 0.272, 0.154, 0.310),
    (2.790, 0.178, 0.172, 0.180, 0.368),
    (2.905, 0.114, 0.112, 0.192, 0.398),
    (2.962, 0.077, 0.077, 0.199, 0.414),
    (2.990, 0.044, 0.044, 0.203, 0.424),
    (3.003, 0.016, 0.016, 0.206, 0.430),
]
BODY_ZMIN, BODY_ZMAX = BODY_KEYS[0][0], BODY_KEYS[-1][0]

# Soft thumb-press dents, placed on the actual surface at build time.
# Front/back: (x, z, depth, sigma);  sides: (angle_deg, z, depth, sigma).
BODY_DENTS_FRONT = [
    (0.295, 1.905, 0.032, 0.105),
    (-0.355, 2.035, 0.024, 0.100),
    (0.455, 1.545, 0.017, 0.085),
    (0.490, 0.655, 0.016, 0.085),
]
BODY_DENTS_BACK = [
    (-0.180, 2.060, 0.030, 0.120),
    (0.270, 1.690, 0.024, 0.110),
    (-0.390, 1.520, 0.020, 0.100),
    (0.240, 1.080, 0.018, 0.095),
]
BODY_DENTS_SIDE = [
    (-10.0, 0.900, 0.018, 0.090),
    (168.0, 1.740, 0.022, 0.110),
    (72.0, 2.260, 0.020, 0.100),
    (-92.0, 2.360, 0.018, 0.100),
]

# Tentacle radius profile along normalised arc length.
RAD_KEYS = [
    (0.00, 0.165), (0.06, 0.176), (0.15, 0.163), (0.27, 0.145),
    (0.39, 0.126), (0.51, 0.108), (0.63, 0.090), (0.74, 0.073),
    (0.84, 0.057), (0.92, 0.043), (0.97, 0.030), (1.00, 0.017),
]

# Eight independent tentacle poses.  Units are BU (~10 cm).
#   theta : base azimuth in degrees (0=+X, -90=front, +90=back)
#   r/a/z : radial distance, angular swing (deg) and height per control point
#   twist : optional roll of the sucker side around the arm, per control point
# Arm 03 (left-front side) rises in a rolled, sucker-showing "hand";
# Arms 02 and 05 curl their fingertips up like little piano fingers.
TENTACLES = [
    dict(
        label='01_front_right', theta=-112.0, scale=0.98, seed=1.3,
        r=[0.38, 0.52, 0.70, 0.92, 1.18, 1.46, 1.74, 2.00, 2.22, 2.38, 2.47],
        a=[0.0, 0.0, -1.0, -2.0, -2.0, -1.0, 0.0, 1.0, 2.0, 2.0, 2.0],
        z=[0.80, 0.72, 0.57, 0.41, 0.30, 0.22, 0.16, 0.13, 0.14, 0.20, 0.32],
        twist=[0.0, 0.0, 0.0, 0.0, 0.0, 2.0, 6.0, 12.0, 18.0, 22.0, 24.0],
    ),
    dict(
        label='02_front_left', theta=-68.0, scale=0.99, seed=2.1,
        r=[0.38, 0.52, 0.70, 0.92, 1.16, 1.42, 1.68, 1.92, 2.12, 2.24, 2.29],
        a=[0.0, 0.0, 0.0, 1.0, 1.0, 0.0, -1.0, -3.0, -6.0, -10.0, -14.0],
        z=[0.80, 0.72, 0.57, 0.41, 0.30, 0.22, 0.16, 0.14, 0.20, 0.36, 0.56],
        twist=[0.0, 0.0, 0.0, 0.0, 2.0, 8.0, 18.0, 32.0, 46.0, 56.0, 62.0],
    ),
    dict(
        label='03_side_left_raised', theta=-16.0, scale=1.03, seed=3.7,
        r=[0.38, 0.52, 0.70, 0.92, 1.16, 1.42, 1.66, 1.88, 2.06, 2.18, 2.24, 2.22],
        a=[0.0, 0.0, 2.0, 4.0, 5.0, 5.0, 4.0, 2.0, 0.0, -3.0, -7.0, -11.0],
        z=[0.80, 0.72, 0.57, 0.41, 0.30, 0.22, 0.16, 0.15, 0.28, 0.50, 0.74, 0.96],
        twist=[0.0, 0.0, 4.0, 10.0, 20.0, 30.0, 38.0, 42.0, 40.0, 36.0, 30.0, 26.0],
    ),
    dict(
        label='04_back_left', theta=24.0, scale=0.96, seed=4.4,
        r=[0.38, 0.52, 0.70, 0.92, 1.16, 1.42, 1.68, 1.94, 2.16, 2.32, 2.40],
        a=[0.0, 0.0, 1.0, 2.0, 2.0, 1.0, 0.0, -2.0, -5.0, -9.0, -14.0],
        z=[0.80, 0.72, 0.57, 0.41, 0.30, 0.22, 0.16, 0.14, 0.15, 0.20, 0.28],
        twist=[0.0, 0.0, -6.0, -14.0, -22.0, -28.0, -32.0, -34.0, -35.0, -34.0, -32.0],
    ),
    dict(
        label='05_back_left_rear', theta=68.0, scale=0.94, seed=5.2,
        r=[0.38, 0.52, 0.70, 0.92, 1.16, 1.42, 1.68, 1.92, 2.12, 2.26, 2.34, 2.38],
        a=[0.0, 0.0, 2.0, 3.0, 3.0, 2.0, 0.0, -2.0, -4.0, -6.0, -9.0, -12.0],
        z=[0.80, 0.72, 0.57, 0.41, 0.30, 0.22, 0.16, 0.14, 0.16, 0.26, 0.42, 0.57],
        twist=[0.0, 0.0, 0.0, 0.0, 0.0, 2.0, 5.0, 10.0, 15.0, 19.0, 22.0, 24.0],
    ),
    dict(
        label='06_back_right_rear', theta=112.0, scale=0.95, seed=6.3,
        r=[0.38, 0.52, 0.70, 0.92, 1.16, 1.42, 1.68, 1.92, 2.12, 2.28, 2.38, 2.40],
        a=[0.0, 0.0, -1.0, -2.0, -2.0, -1.0, 0.0, 2.0, 4.0, 7.0, 10.0, 12.0],
        z=[0.80, 0.72, 0.57, 0.41, 0.30, 0.22, 0.16, 0.14, 0.13, 0.14, 0.16, 0.22],
        twist=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -2.0, -4.0, -6.0, -8.0, -9.0, -10.0],
    ),
    dict(
        label='07_back_right', theta=158.0, scale=0.98, seed=7.4,
        r=[0.38, 0.52, 0.70, 0.92, 1.16, 1.42, 1.68, 1.94, 2.16, 2.32, 2.42, 2.44],
        a=[0.0, 0.0, -1.0, -2.0, -2.0, -1.0, 0.0, 2.0, 4.0, 7.0, 10.0, 12.0],
        z=[0.80, 0.72, 0.57, 0.41, 0.30, 0.22, 0.16, 0.14, 0.15, 0.20, 0.28, 0.34],
        twist=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 2.0, 5.0, 8.0, 11.0, 14.0, 16.0],
    ),
    dict(
        label='08_side_right_front', theta=202.0, scale=0.96, seed=8.6,
        r=[0.38, 0.52, 0.70, 0.92, 1.16, 1.42, 1.66, 1.90, 2.10, 2.22, 2.28, 2.24],
        a=[0.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 7.0, 10.0, 14.0, 19.0, 26.0],
        z=[0.80, 0.72, 0.57, 0.41, 0.30, 0.22, 0.16, 0.14, 0.15, 0.20, 0.28, 0.36],
        twist=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 3.0, 7.0, 12.0, 17.0, 22.0, 26.0],
    ),
]


# ---------------------------------------------------------------------------
# Body profile helpers
# ---------------------------------------------------------------------------

def body_eval(z):
    rx, ry, xc, yc = hermite_keys([(k[0], k[1], k[2], k[3], k[4]) for k in BODY_KEYS], z)
    return max(0.004, rx), max(0.004, ry), xc, yc


def body_front_surface(x, z):
    """Point on the front (-Y) of the body at a given x, z, with outward normal."""
    rx, ry, xc, yc = body_eval(z)
    u = clamp((x - xc) / rx, -0.997, 0.997)
    y = yc - ry * math.sqrt(1.0 - u * u)
    nx = (x - xc) / (rx * rx)
    ny = (y - yc) / (ry * ry)
    n = Vector((nx, ny, 0.0))
    n.normalize()
    return Vector((x, y, z)), n


def body_back_surface(x, z):
    """Point on the back (+Y) of the body at a given x, z."""
    rx, ry, xc, yc = body_eval(z)
    u = clamp((x - xc) / rx, -0.997, 0.997)
    y = yc + ry * math.sqrt(1.0 - u * u)
    return Vector((x, y, z))


def body_dents():
    out = []
    for x, z, depth, sigma in BODY_DENTS_FRONT:
        out.append((body_front_surface(x, z)[0], depth, sigma))
    for x, z, depth, sigma in BODY_DENTS_BACK:
        out.append((body_back_surface(x, z), depth, sigma))
    for ang, z, depth, sigma in BODY_DENTS_SIDE:
        rx, ry, xc, yc = body_eval(z)
        th = math.radians(ang)
        out.append((Vector((xc + rx * math.cos(th), yc + ry * math.sin(th), z)), depth, sigma))
    return out


def make_stamp(surface, normal, ru, rv, rings=10, rot=0.0, phase=0.0):
    """Build a shader thumbprint stamp from a surface point + normal."""
    n = Vector(normal)
    u = Vector((-n.y, n.x, 0.0))
    if u.length < 1e-4:
        u = Vector((1.0, 0.0, 0.0))
    u.normalize()
    v = Vector((0.0, 0.0, 1.0))
    return (Vector(surface), u, v, ru, rv, rings, rot, phase)


def body_stamps():
    """A few loose, partial thumbprint whorls pressed into the body clay."""
    stamps = []
    # big fingerprint on the front-left of the hood (hero side)
    p, n = body_front_surface(0.315, 1.875)
    stamps.append(make_stamp(p, n, 0.155, 0.205, rings=10, rot=0.45, phase=0.4))
    # back of the hood
    p = body_back_surface(-0.180, 2.060)
    stamps.append(make_stamp(p, (0.0, 1.0, 0.0), 0.180, 0.225, rings=11, rot=0.15, phase=1.1))
    # left flank above the raised arm
    rx, ry, xc, yc = body_eval(1.610)
    th = math.radians(-30.0)
    p = Vector((xc + rx * math.cos(th), yc + ry * math.sin(th), 1.610))
    stamps.append(make_stamp(p, (math.cos(th) / rx, math.sin(th) / ry, 0.0),
                             0.105, 0.145, rings=8, rot=0.2, phase=0.9))
    # right rear side
    rx, ry, xc, yc = body_eval(1.780)
    th = math.radians(168.0)
    p = Vector((xc + rx * math.cos(th), yc + ry * math.sin(th), 1.780))
    stamps.append(make_stamp(p, (math.cos(th) / rx, math.sin(th) / ry, 0.0),
                             0.135, 0.165, rings=9, rot=-0.3, phase=2.2))
    return stamps


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def _set_input(node, names, value):
    if isinstance(names, str):
        names = [names]
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return True
    return False


def make_clay_material(name, base_hex, dark_hex, light_hex,
                       roughness=0.84, spec=0.27, sheen=0.10,
                       coarse=(5.0, 5.0, 0.24, 0.011),
                       pebble=(28.0, 3.0, 0.13, 0.005),
                       fine=(165.0, 2.4, 0.23, 0.0025),
                       stamps=None, stamp_bump=(0.34, 0.007),
                       color_scale=(2.8, 22.0), seed=0.0,
                       subsurface=0.07, sub_radius=(1.0, 0.42, 0.16),
                       sub_scale=0.10, ramp_positions=(0.33, 0.50, 0.67),
                       coat=0.0, coat_rough=0.25, emission=None,
                       emission_strength=0.0):
    """Hand-worked matte polymer clay.

    Bump chain: broad hand lumps -> soft skin pebble -> real projected
    fingerprint / thumbprint whorls (optional `stamps`) -> fine clay grain.
    A stamp is (centre_world, U, V, radius_u, radius_v, rings, rot, phase)
    in object coordinates; `rings` ridge pairs span the stamp radius.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (1250, 60)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (900, 60)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    tex = nodes.new('ShaderNodeTexCoord')
    tex.location = (-1380, 120)

    # ---- broad mottling + fine speckle colour --------------------------------
    n_a = nodes.new('ShaderNodeTexNoise')
    n_a.location = (-1110, 470)
    n_a.inputs['Scale'].default_value = color_scale[0]
    n_a.inputs['Detail'].default_value = 4.0
    n_a.inputs['Roughness'].default_value = 0.58
    n_a.inputs['Distortion'].default_value = 0.35
    links.new(tex.outputs['Object'], n_a.inputs['Vector'])

    n_b = nodes.new('ShaderNodeTexNoise')
    n_b.location = (-1110, 230)
    n_b.inputs['Scale'].default_value = color_scale[1]
    n_b.inputs['Detail'].default_value = 2.6
    n_b.inputs['Roughness'].default_value = 0.67
    n_b.inputs['Distortion'].default_value = 0.18
    links.new(tex.outputs['Object'], n_b.inputs['Vector'])

    m_a = nodes.new('ShaderNodeMath')
    m_a.operation = 'MULTIPLY'
    m_a.location = (-860, 450)
    m_a.inputs[1].default_value = 0.72
    links.new(n_a.outputs['Fac'], m_a.inputs[0])
    m_b = nodes.new('ShaderNodeMath')
    m_b.operation = 'MULTIPLY'
    m_b.location = (-860, 260)
    m_b.inputs[1].default_value = 0.28
    links.new(n_b.outputs['Fac'], m_b.inputs[0])
    m_s = nodes.new('ShaderNodeMath')
    m_s.operation = 'ADD'
    m_s.location = (-650, 360)
    links.new(m_a.outputs[0], m_s.inputs[0])
    links.new(m_b.outputs[0], m_s.inputs[1])

    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.location = (-430, 370)
    el = ramp.color_ramp.elements
    el[0].position = ramp_positions[0]
    el[0].color = cs.hex_lin(dark_hex)
    el[1].position = ramp_positions[2]
    el[1].color = cs.hex_lin(light_hex)
    mid = el.new(ramp_positions[1])
    mid.color = cs.hex_lin(base_hex)
    links.new(m_s.outputs[0], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])

    # ---- surface response ----------------------------------------------------
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = 0.0
    _set_input(bsdf, ['Specular IOR Level', 'Specular'], spec)
    _set_input(bsdf, ['Sheen Weight', 'Sheen'], sheen)
    _set_input(bsdf, ['Sheen Roughness'], 0.72)
    _set_input(bsdf, ['IOR'], 1.45)
    if subsurface > 0.0:
        _set_input(bsdf, ['Subsurface Weight', 'Subsurface'], subsurface)
        _set_input(bsdf, ['Subsurface Radius'], sub_radius)
        _set_input(bsdf, ['Subsurface Scale'], sub_scale)
        _set_input(bsdf, ['Subsurface Method'], 'RANDOM_WALK')
    if coat > 0.0:
        _set_input(bsdf, ['Coat Weight', 'Clearcoat'], coat)
        _set_input(bsdf, ['Coat Roughness', 'Clearcoat Roughness'], coat_rough)
    if emission is not None:
        er, eg, eb = cs.hex_lin(emission)[:3]
        _set_input(bsdf, ['Emission Color', 'Emission'], (er, eg, eb, 1.0))
        _set_input(bsdf, ['Emission Strength'], emission_strength)

    # ---- bump chain ----------------------------------------------------------
    chain = None

    def add_bump(height_out, strength, dist, loc):
        nonlocal chain
        bump = nodes.new('ShaderNodeBump')
        bump.location = loc
        bump.inputs['Strength'].default_value = strength
        bump.inputs['Distance'].default_value = dist
        links.new(height_out, bump.inputs['Height'])
        if chain is not None:
            links.new(chain.outputs['Normal'], bump.inputs['Normal'])
        chain = bump
        return bump

    def add_noise(scale, detail, rough, distortion, loc):
        nd = nodes.new('ShaderNodeTexNoise')
        nd.location = loc
        nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = detail
        nd.inputs['Roughness'].default_value = rough
        nd.inputs['Distortion'].default_value = distortion
        links.new(tex.outputs['Object'], nd.inputs['Vector'])
        return nd

    if coarse:
        nd = add_noise(coarse[0], coarse[1], 0.58, 0.42, (-1110, -240))
        add_bump(nd.outputs['Fac'], coarse[2], coarse[3], (200, -240))
    if pebble:
        nd = add_noise(pebble[0], pebble[1], 0.62, 0.30, (-1110, -440))
        add_bump(nd.outputs['Fac'], pebble[2], pebble[3], (370, -300))

    # ---- pressed thumbprint whorls (localized, projected in object space) ----
    if stamps:
        terms = []
        # patchy noise gate: the print only takes in some smudged patches
        gate_n = add_noise(8.5, 2.4, 0.55, 0.30, (-1110, -2260))
        gate_r = nodes.new('ShaderNodeMapRange')
        gate_r.location = (-820, -2260)
        gate_r.clamp = True
        gate_r.interpolation_type = 'SMOOTHSTEP'
        gate_r.inputs['From Min'].default_value = 0.40
        gate_r.inputs['From Max'].default_value = 0.63
        gate_r.inputs['To Min'].default_value = 0.0
        gate_r.inputs['To Max'].default_value = 1.0
        links.new(gate_n.outputs['Fac'], gate_r.inputs['Value'])
        gate = gate_r.outputs['Result']

        def m(op, loc, a=None, b=None, av=None, bv=None):
            nd = nodes.new('ShaderNodeMath')
            nd.operation = op
            nd.location = loc
            if a is not None:
                links.new(a, nd.inputs[0])
            elif av is not None:
                nd.inputs[0].default_value = av
            if b is not None:
                links.new(b, nd.inputs[1])
            elif bv is not None:
                nd.inputs[1].default_value = bv
            return nd.outputs[0]

        for si, (centre, U, V, ru, rv, rings, rot, phase) in enumerate(stamps):
            yy = -640 - si * 260
            diff = nodes.new('ShaderNodeVectorMath')
            diff.operation = 'SUBTRACT'
            diff.location = (-1120, yy)
            links.new(tex.outputs['Object'], diff.inputs[0])
            diff.inputs[1].default_value = tuple(centre)
            du = nodes.new('ShaderNodeVectorMath')
            du.operation = 'DOT_PRODUCT'
            du.location = (-930, yy + 60)
            links.new(diff.outputs['Vector'], du.inputs[0])
            du.inputs[1].default_value = tuple(U)
            dv = nodes.new('ShaderNodeVectorMath')
            dv.operation = 'DOT_PRODUCT'
            dv.location = (-930, yy - 20)
            links.new(diff.outputs['Vector'], dv.inputs[0])
            dv.inputs[1].default_value = tuple(V)
            u = m('MULTIPLY', (-750, yy + 70), du.outputs['Value'], bv=1.0 / ru)
            v = m('MULTIPLY', (-750, yy - 10), dv.outputs['Value'], bv=1.0 / rv)
            u2 = m('MULTIPLY', (-600, yy + 70), u, u)
            v2 = m('MULTIPLY', (-600, yy - 10), v, v)
            s2 = m('ADD', (-460, yy + 30), u2, v2)
            rr = m('SQRT', (-330, yy + 30), s2)
            theta = m('ARCTAN2', (-600, yy - 100), v, u)
            # eccentric, slightly lopsided loops (not a perfect bullseye)
            ecc_arg = m('ADD', (-600, yy - 190), m('MULTIPLY', (-750, yy - 190), theta, bv=2.0), bv=rot + 0.8)
            ecc = m('MULTIPLY', (-460, yy - 190), m('SINE', (-330, yy - 190), ecc_arg), bv=0.105)
            rr_eff = m('MULTIPLY', (-460, yy + 30), rr, m('ADD', (-460, yy - 250), m('MULTIPLY', (-600, yy - 250), ecc, rr), bv=1.0))
            w1arg = m('ADD', (-330, yy - 90), m('MULTIPLY', (-600, yy - 290), theta, bv=2.0), bv=rot)
            w1 = m('MULTIPLY', (-200, yy - 90), m('SINE', (-80, yy - 90), w1arg), bv=0.42)
            w2arg = m('ADD', (-330, yy - 170), m('MULTIPLY', (-600, yy - 350), theta, bv=3.0), bv=0.7)
            w2 = m('MULTIPLY', (-200, yy - 170), m('SINE', (-80, yy - 170), w2arg), bv=0.18)
            base = m('MULTIPLY', (-200, yy + 30), rr_eff, bv=rings * 2.0 * math.pi)
            p1 = m('ADD', (-60, yy + 10), base, w1)
            p2 = m('ADD', (80, yy - 20), p1, w2)
            p3 = m('ADD', (200, yy - 50), p2, bv=phase)
            ridge = m('MULTIPLY', (330, yy - 60), m('SINE', (200, yy - 110), p3), bv=0.5)
            ridge = m('ADD', (480, yy - 60), ridge, bv=0.5)
            mr = nodes.new('ShaderNodeMapRange')
            mr.location = (330, yy + 70)
            mr.clamp = True
            mr.interpolation_type = 'SMOOTHSTEP'
            mr.inputs['From Min'].default_value = 0.56
            mr.inputs['From Max'].default_value = 1.0
            mr.inputs['To Min'].default_value = 1.0
            mr.inputs['To Max'].default_value = 0.0
            links.new(rr, mr.inputs['Value'])
            msk = m('MULTIPLY', (600, yy + 40), mr.outputs['Result'], gate)
            terms.append(m('MULTIPLY', (700, yy), ridge, msk))
        height = terms[0]
        for k, t in enumerate(terms[1:]):
            h = m('ADD', (780, -960 - k * 80), height, t)
            height = h
        add_bump(height, stamp_bump[0], stamp_bump[1], (860, -640))

    if fine:
        nd = add_noise(fine[0], fine[1], 0.70, 0.22, (-1110, -1780))
        add_bump(nd.outputs['Fac'], fine[2], fine[3], (720, -520))
    if chain is not None:
        links.new(chain.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def make_stage_material():
    """Deep teal seamless studio with a soft, non-distracting mottle."""
    mat = bpy.data.materials.new('Studio_DeepTeal')
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (700, 0)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (380, 0)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Roughness'].default_value = 0.80
    bsdf.inputs['Metallic'].default_value = 0.0
    _set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.24)

    tex = nodes.new('ShaderNodeTexCoord')
    tex.location = (-840, 40)
    n1 = nodes.new('ShaderNodeTexNoise')
    n1.location = (-620, 160)
    n1.inputs['Scale'].default_value = 0.55
    n1.inputs['Detail'].default_value = 3.0
    n1.inputs['Roughness'].default_value = 0.48
    n1.inputs['Distortion'].default_value = 0.18
    links.new(tex.outputs['Object'], n1.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.location = (-360, 170)
    el = ramp.color_ramp.elements
    el[0].position = 0.30
    el[0].color = cs.hex_lin('#12292D')
    el[1].position = 0.72
    el[1].color = cs.hex_lin('#224348')
    mid = el.new(0.50)
    mid.color = cs.hex_lin('#18343A')
    links.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])

    n2 = nodes.new('ShaderNodeTexNoise')
    n2.location = (-620, -220)
    n2.inputs['Scale'].default_value = 36.0
    n2.inputs['Detail'].default_value = 2.2
    n2.inputs['Roughness'].default_value = 0.6
    links.new(tex.outputs['Object'], n2.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump')
    bump.location = (-40, -160)
    bump.inputs['Strength'].default_value = 0.10
    bump.inputs['Distance'].default_value = 0.004
    links.new(n2.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def make_materials():
    mats = {}
    mats['body'] = make_clay_material(
        'Clay_Octopus_ButterYellow', *COL_BODY,
        roughness=0.84, spec=0.27, sheen=0.10,
        coarse=(4.6, 5.0, 0.26, 0.012),
        pebble=(24.0, 3.0, 0.22, 0.0055),
        stamps=body_stamps(), stamp_bump=(0.30, 0.0072),
        fine=(170.0, 2.4, 0.32, 0.0028),
        color_scale=(2.7, 21.0), subsurface=0.070,
        sub_radius=(1.0, 0.42, 0.16), sub_scale=0.080,
    )
    # Same butter-yellow clay for the arm tubes, without body-space thumb stamps
    # (each tentacle is its own object with local coordinates).
    mats['tentacle'] = make_clay_material(
        'Clay_Octopus_ButterYellow_Tentacle', *COL_BODY,
        roughness=0.84, spec=0.27, sheen=0.10,
        coarse=(4.2, 5.0, 0.26, 0.012),
        pebble=(22.0, 3.4, 0.26, 0.0055),
        fine=(165.0, 2.4, 0.32, 0.0028),
        color_scale=(2.7, 21.0), subsurface=0.070,
        sub_radius=(1.0, 0.42, 0.16), sub_scale=0.080,
    )
    mats['sucker'] = make_clay_material(
        'Clay_Octopus_SuckerCream', *COL_SUCKER,
        roughness=0.78, spec=0.30, sheen=0.08,
        coarse=(12.0, 3.0, 0.10, 0.006),
        pebble=None,
        fine=(180.0, 2.0, 0.20, 0.0022),
        color_scale=(7.0, 34.0), subsurface=0.11,
        sub_radius=(1.0, 0.55, 0.24), sub_scale=0.07,
        ramp_positions=(0.30, 0.50, 0.70),
    )
    mats['eye'] = make_clay_material(
        'Clay_Octopus_CharcoalEye', *COL_EYE,
        roughness=0.58, spec=0.28, sheen=0.0,
        coarse=(9.0, 3.0, 0.10, 0.004),
        pebble=None,
        fine=(70.0, 2.0, 0.14, 0.0015),
        color_scale=(5.0, 28.0), subsurface=0.0,
        coat=0.0, coat_rough=0.32,
        ramp_positions=(0.34, 0.50, 0.66),
    )
    mats['glint'] = make_clay_material(
        'Clay_Octopus_WarmGlint', '#FFF7E6', '#F0E2C4', '#FFFFFF',
        roughness=0.34, spec=0.35, sheen=0.0,
        coarse=None, pebble=None,
        fine=(85.0, 1.5, 0.05, 0.001),
        color_scale=(4.0, 22.0), subsurface=0.05,
        emission='#FFF2D6', emission_strength=0.25,
    )
    mats['blush'] = make_clay_material(
        'Clay_Octopus_ApricotBlush', *COL_BLUSH,
        roughness=0.86, spec=0.24, sheen=0.12,
        coarse=(15.0, 3.0, 0.12, 0.006),
        pebble=None,
        fine=(165.0, 2.2, 0.24, 0.0026),
        color_scale=(6.0, 26.0), subsurface=0.09,
        sub_radius=(1.0, 0.38, 0.12), sub_scale=0.06,
    )
    mats['stage'] = make_stage_material()
    return mats


# ---------------------------------------------------------------------------
# Body
# ---------------------------------------------------------------------------

def build_body(collection, material, root):
    n_z, n_phi = 156, 120
    ang = 2.0 * math.pi / n_phi
    verts, faces = [], []
    for i in range(n_z):
        t = i / (n_z - 1)
        z = lerp(BODY_ZMIN, BODY_ZMAX, t)
        rx, ry, xc, yc = body_eval(z)
        for j in range(n_phi):
            ph = ang * j
            # subtle hand-rolled asymmetry (never perfectly turned on a wheel)
            wob = (1.0 + 0.012 * math.sin(2.0 * ph + 0.6 + z * 1.1) +
                   0.008 * math.sin(3.0 * ph - 0.4 + z * 1.9) +
                   0.005 * math.sin(5.0 * ph + 1.7))
            # superellipse: just a touch squarer than a pure circle at the bulb
            c, s = math.cos(ph), math.sin(ph)
            e = 2.0 / 2.06
            sx = math.copysign(abs(c) ** e, c)
            sy = math.copysign(abs(s) ** e, s)
            verts.append((xc + rx * sx * wob, yc + ry * sy * wob, z))
    for i in range(n_z - 1):
        for j in range(n_phi):
            a = i * n_phi + j
            b = i * n_phi + (j + 1) % n_phi
            c = (i + 1) * n_phi + (j + 1) % n_phi
            d = (i + 1) * n_phi + j
            faces.append((a, b, c, d))
    # caps
    c_bot = len(verts)
    _, _, xb, yb = body_eval(BODY_ZMIN)
    verts.append((xb, yb, BODY_ZMIN - 0.008))
    for j in range(n_phi):
        faces.append((c_bot, (j + 1) % n_phi, j))
    c_top = len(verts)
    _, _, xt, yt = body_eval(BODY_ZMAX)
    verts.append((xt, yt, BODY_ZMAX + 0.007))
    base = (n_z - 1) * n_phi
    for j in range(n_phi):
        faces.append((c_top, base + j, base + (j + 1) % n_phi))

    obj = cs.mesh_object('Octopus_Body', verts, faces, collection, material)
    me = obj.data
    me.update()

    # Sculpt displacement: hand lumps, a soft hood fold, thumb dents, and warm
    # little root swells where the eight arms tuck under the bulb.
    normals = [v.normal.copy() for v in me.vertices]
    sock_angles = [math.radians(t['theta']) for t in TENTACLES]
    dents = body_dents()
    new_co = []
    for v, nrm in zip(me.vertices, normals):
        p = v.co.copy()
        d = 0.017 * fbm((p.x, p.y, p.z), octaves=3, freq=1.55, offset=0.8)
        d += 0.0055 * fbm((p.x, p.y, p.z), octaves=2, freq=5.6, offset=17.0)
        # stronger, slightly asymmetric mantle-hood fold around z ~ 1.345
        fold = gauss(p.z, 1.345, 0.050)
        d -= 0.015 * fold
        d += 0.008 * fold * math.sin(3.0 * math.atan2(p.y, p.x) + 0.8)
        # thumb-press dents
        for c, depth, sigma in dents:
            dist2 = (p - c).length_squared
            if dist2 < (sigma * 3.4) ** 2:
                d -= depth * math.exp(-0.5 * dist2 / (sigma * sigma))
        # arm-root sockets on the lower bulb
        ang_v = math.atan2(p.y + 0.03, p.x)
        sv = 0.0
        if 0.60 < p.z < 1.05:
            for sa in sock_angles:
                dp = wrap_pi(ang_v - sa)
                sv += math.exp(-0.5 * (dp / 0.30) ** 2)
            d += 0.020 * min(1.0, sv) * gauss(p.z, 0.82, 0.13)
        q = p + nrm * d
        new_co.append(q)
    for v, q in zip(me.vertices, new_co):
        v.co = q
    me.update()
    obj.parent = root
    obj['part'] = 'body'
    return obj


# ---------------------------------------------------------------------------
# Conforming clay lenses (eyes, glints, blush)
# ---------------------------------------------------------------------------

def build_body_lens(name, cx, cz, a, b, thickness, rim, back, collection, material,
                    rot_deg=0.0, center_fn=None, power=0.60, n_r=16, n_theta=56):
    """Puffy oval patch pressed onto the front of the body (or a parent lens).

    center_fn(x, z) -> (Vector point, Vector normal).  Defaults to the body front.
    """
    if center_fn is None:
        center_fn = body_front_surface
    rot = math.radians(rot_deg)
    cr, sr = math.cos(rot), math.sin(rot)

    def xz(u, v):
        du = u * cr - v * sr
        dv = u * sr + v * cr
        return cx + a * du, cz + b * dv

    verts, faces = [], []
    front_rings, back_rings = [], []

    def height(r):
        return rim + thickness * (1.0 - min(1.0, r * r)) ** power

    x, z = xz(0.0, 0.0)
    p, n = center_fn(x, z)
    fc = len(verts)
    verts.append(tuple(p + n * height(0.0)))
    for i in range(1, n_r + 1):
        r = i / n_r
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            # tiny hand-pressed irregularity at the rim only
            rr = r * (1.0 + 0.018 * r * math.sin(3.0 * th + 0.7) + 0.010 * r * math.sin(5.0 * th + 0.2))
            x, z = xz(rr * math.cos(th), rr * math.sin(th))
            p, n = center_fn(x, z)
            ring.append(len(verts))
            verts.append(tuple(p + n * height(rr)))
        front_rings.append(ring)

    x, z = xz(0.0, 0.0)
    p, n = center_fn(x, z)
    bc = len(verts)
    verts.append(tuple(p - n * back))
    for i in range(1, n_r + 1):
        r = i / n_r
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            rr = r * (1.0 + 0.018 * r * math.sin(3.0 * th + 0.7) + 0.010 * r * math.sin(5.0 * th + 0.2))
            x, z = xz(rr * math.cos(th), rr * math.sin(th))
            p, n = center_fn(x, z)
            ring.append(len(verts))
            verts.append(tuple(p - n * back))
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
    return obj


class EyeLens:
    """The charcoal eye is a conforming puffy lens; glints are seated on it."""

    def __init__(self, cx, cz, a, b, thickness, rim, power=0.60):
        self.cx, self.cz = cx, cz
        self.a, self.b = a, b
        self.thickness, self.rim, self.power = thickness, rim, power

    def height(self, u, v):
        r2 = u * u + v * v
        return self.rim + self.thickness * max(0.0, 1.0 - min(1.0, r2)) ** self.power

    def surface(self, x, z):
        p, n = body_front_surface(x, z)
        u = (x - self.cx) / self.a
        v = (z - self.cz) / self.b
        return p + n * self.height(u, v), n


def build_eye(cx, cz, side, collection, materials, root):
    a, b = 0.142, 0.182
    thickness, rim, back = 0.060, 0.006, 0.038
    lens = EyeLens(cx, cz, a, b, thickness, rim)
    eye = build_body_lens(f'Octopus_Eye_{side}', cx, cz, a, b, thickness, rim, back,
                          collection, materials['eye'], center_fn=body_front_surface,
                          power=0.62, n_r=18, n_theta=64)
    eye.parent = root
    eye['part'] = 'eye'

    # Catchlights: pressed warm-white clay dots on the eye dome.  Both eyes get
    # their main glint toward the viewer's upper-left, so the light reads as one key.
    glint_specs = [
        (-0.041, 0.062, 0.035, 0.045, 26.0),
        (0.050, -0.050, 0.016, 0.019, -18.0),
    ]
    glint_objs = []
    for gi, (du, dv, ga, gb, grot) in enumerate(glint_specs):
        gx = cx + du
        gz = cz + dv
        rot = math.radians(grot)
        cr, sr = math.cos(rot), math.sin(rot)
        n_ring, n_lat = 28, 10
        gverts, gfaces = [], []
        # local ellipsoid, then map onto the eye surface
        local = []
        local.append((0.0, 0.0, 1.0))  # top pole (unit sphere)
        for i in range(1, n_lat):
            th = math.pi * i / n_lat
            for j in range(n_ring):
                ph = 2.0 * math.pi * j / n_ring
                local.append((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
        local.append((0.0, 0.0, -1.0))
        # orient ellipsoid tangent to the eye at (gx, gz)
        p, n = body_front_surface(gx, gz)
        # tangent directions in xz plane
        tx = Vector((n.y, -n.x, 0.0)).normalized()  # horizontal tangent
        tz = Vector((0.0, 0.0, 1.0))
        # include eye height at glint centre
        u0, v0 = (gx - cx) / a, (gz - cz) / b
        center = p + n * (lens.height(u0, v0) + 0.002)
        g_thick = 0.013
        for lx, ly, lz in local:
            # unit sphere: lz=+1 is outward; lx/ly are tangent-plane axes.
            # ellipse rotated by grot within the tangent plane
            ex = lx * ga * cr - ly * gb * sr
            ey = lx * ga * sr + ly * gb * cr
            q = center + tx * ex + tz * ey + n * (lz * g_thick)
            gverts.append(tuple(q))
        # faces: top fan, quads, bottom fan
        for j in range(n_ring):
            gfaces.append((0, 1 + j, 1 + (j + 1) % n_ring))
        for i in range(n_lat - 2):
            a0 = 1 + i * n_ring
            b0 = 1 + (i + 1) * n_ring
            for j in range(n_ring):
                jn = (j + 1) % n_ring
                gfaces.append((a0 + j, b0 + j, b0 + jn, a0 + jn))
        last = 1 + (n_lat - 2) * n_ring
        bot = len(gverts) - 1
        for j in range(n_ring):
            gfaces.append((bot, last + (j + 1) % n_ring, last + j))
        gobj = cs.mesh_object(f'Octopus_Glint_{side}_{gi + 1}', gverts, gfaces,
                              collection, materials['glint'])
        gobj.parent = root
        gobj['part'] = 'eye_glint'
        glint_objs.append(gobj)
    return eye, glint_objs


def build_blush(cx, cz, side, collection, materials, root):
    obj = build_body_lens(f'Octopus_Blush_{side}', cx, cz, 0.094, 0.056,
                          0.008, 0.0015, 0.018, collection, materials['blush'],
                          rot_deg=(-8.0 if cx > 0 else 8.0), power=0.76,
                          n_r=10, n_theta=40)
    obj.parent = root
    obj['part'] = 'blush'
    return obj


# ---------------------------------------------------------------------------
# Tentacles: swept, tapered clay ropes with suckers and papillae
# ---------------------------------------------------------------------------

# Sucker cup local profile: (radius fraction, height in units of sucker radius).
SUCKER_PROFILE = [
    (0.30, 0.055), (0.55, 0.20), (0.78, 0.45), (0.92, 0.60),
    (1.00, 0.48), (1.03, 0.22), (0.97, -0.02), (0.80, -0.14),
]
SUCKER_CENTER_TOP = 0.022
SUCKER_CENTER_BOTTOM = -0.14


def build_sucker_local(R, n_seg=12, phase=0.0):
    """Closed sucker cup in local frame (x,y tangent, z outward).  Retuns verts, faces."""
    verts = [(0.0, 0.0, SUCKER_CENTER_TOP * R)]
    faces = []
    ring_ids = []
    for rho, h in SUCKER_PROFILE:
        rid = []
        for j in range(n_seg):
            a = 2.0 * math.pi * j / n_seg + phase
            rid.append(len(verts))
            verts.append((rho * R * math.cos(a), rho * R * math.sin(a), h * R))
        ring_ids.append(rid)
    cbot = len(verts)
    verts.append((0.0, 0.0, SUCKER_CENTER_BOTTOM * R))
    # face from centre top to first ring (fan)
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        faces.append((0, ring_ids[0][j], ring_ids[0][jn]))
    for k in range(len(ring_ids) - 1):
        ra, rb = ring_ids[k], ring_ids[k + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            faces.append((ra[j], rb[j], rb[jn], ra[jn]))
    # close underside
    last = ring_ids[-1]
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        faces.append((cbot, last[jn], last[j]))
    return verts, faces


def build_tentacle(spec, index, collection, materials, root, norm_total=None,
                   sucker_plan=None):
    n_per_seg = 20
    # 1) control polygon -> smooth centreline via Catmull-Rom
    pts = []
    for r, a, z in zip(spec['r'], spec['a'], spec['z']):
        th = math.radians(spec['theta'] + a)
        pts.append((r * math.cos(th), r * math.sin(th), z))
    chain = catmull_chain(pts, n_per_seg)
    n = len(chain)

    # 2) arc length
    lens = [0.0]
    for i in range(1, n):
        lens.append(lens[-1] + (chain[i] - chain[i - 1]).length)
    total = lens[-1]
    ss = [l / total for l in lens]

    # 3) radii from the sleek taper profile, with gentle hand-rolled variation
    radii = []
    for i, s in enumerate(ss):
        r = hermite_keys(RAD_KEYS, s, monotone=True)[0]
        r = max(0.018, r) * spec['scale']
        var = 1.0 + 0.022 * math.sin(s * 17.0 + spec['seed'] * 2.1) + 0.012 * math.sin(s * 41.0 + 1.3)
        radii.append(r * var)

    # 4) whisper of lateral hand wobble (zero at root and tip)
    centers = []
    for i, p in enumerate(chain):
        s = ss[i]
        fade = math.sin(math.pi * s) ** 1.4
        wob = Vector((fbm((s * 3.2, 0.3, spec['seed']), 2, 1.0) * 0.024,
                      fbm((s * 3.2, 5.1, spec['seed'] + 2.0), 2, 1.0) * 0.024,
                      0.0)) * fade
        centers.append(p + wob)

    # 5) keep every grounded section resting on z=0 without sinking
    for i in range(n):
        floor = radii[i] * 0.935 + 0.010
        if centers[i].z < floor:
            centers[i].z = floor

    # 6) tangents + parallel-transported underside frame
    tangents = []
    for i in range(n):
        if i == 0:
            t = centers[1] - centers[0]
        elif i == n - 1:
            t = centers[-1] - centers[-2]
        else:
            t = centers[i + 1] - centers[i - 1]
        tangents.append(t.normalized())
    Ds = []
    d0 = Vector((0.0, 0.0, -1.0))
    d0 = (d0 - tangents[0] * d0.dot(tangents[0]))
    if d0.length < 1e-4:
        d0 = Vector((1.0, 0.0, 0.0))
    Ds.append(d0.normalized())
    for i in range(1, n):
        q = tangents[i - 1].rotation_difference(tangents[i])
        d = q @ Ds[i - 1]
        d = d - tangents[i] * d.dot(tangents[i])
        if d.length < 1e-5:
            d = Ds[i - 1]
        Ds.append(d.normalized())

    # 6b) optional gentle roll of the sucker side along the arm (piano "hand" arm
    # turns its palm out toward the viewer near the lifted tip)
    if spec.get('twist'):
        m = len(spec['twist'])
        tw_keys = [(k / (m - 1), spec['twist'][k]) for k in range(m)]
        for i in range(n):
            ang = math.radians(hermite_keys(tw_keys, ss[i])[0])
            if abs(ang) > 1e-6:
                Ds[i] = (Quaternion(tangents[i], ang) @ Ds[i]).normalized()

    n_sides = 32
    phase = spec['seed']
    verts, faces, fmat = [], [], []

    # Precompute per-ring cross-section softness modulation (hand-rolled ropes)
    def section_mod(i, a):
        s = ss[i]
        mod = 1.0
        mod += 0.024 * math.sin(2.0 * a + phase * 1.3 + s * 4.6)
        mod += 0.018 * math.sin(3.0 * a - 0.6 + phase + s * 7.0)
        # soft skin papillae: only on the upper half (cos a < 0 means away from underside D)
        top = max(0.0, -math.cos(a)) ** 1.6
        if top > 0.0:
            pv = fbm((s * 17.0 + phase, 2.4 * math.cos(a) + 3.0 * math.sin(a),
                      phase * 0.7 + 1.3 * math.sin(a * 2.0)), octaves=2, freq=1.0, offset=4.0)
            mod += 0.060 * top * max(0.0, pv + 0.15)
        return mod

    def section_point(i, a):
        r = radii[i]
        rd = r * 0.935
        rw = r * 1.055
        m = section_mod(i, a)
        D = Ds[i]
        S = tangents[i].cross(D).normalized()
        c, s = math.cos(a), math.sin(a)
        return centers[i] + D * (c * rd * m) + S * (s * rw * m)

    # tube rings
    for i in range(n):
        for j in range(n_sides):
            a = 2.0 * math.pi * j / n_sides
            verts.append(tuple(section_point(i, a)))
    for i in range(n - 1):
        for j in range(n_sides):
            jn = (j + 1) % n_sides
            a0 = i * n_sides + j
            b0 = i * n_sides + jn
            c0 = (i + 1) * n_sides + jn
            d0 = (i + 1) * n_sides + j
            faces.append((a0, b0, c0, d0))
            fmat.append(0)
    # base cap (hidden inside body)
    cb = len(verts)
    verts.append(tuple(centers[0] - tangents[0] * radii[0] * 0.30))
    for j in range(n_sides):
        faces.append((cb, (j + 1) % n_sides, j))
        fmat.append(0)
    # rounded tip cap
    ct = len(verts)
    verts.append(tuple(centers[-1] + tangents[-1] * radii[-1] * 0.95))
    base = (n - 1) * n_sides
    for j in range(n_sides):
        faces.append((ct, base + j, base + (j + 1) % n_sides))
        fmat.append(0)

    # 7) Suckers: two staggered rows for the proximal run, then a single row.
    def frame_at(s):
        s = clamp(s, 0.0, 1.0)
        # binary search in ss
        lo, hi = 0, n - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ss[mid] <= s:
                lo = mid
            else:
                hi = mid
        f = 0.0 if ss[hi] == ss[lo] else (s - ss[lo]) / (ss[hi] - ss[lo])
        P = centers[lo].lerp(centers[hi], f)
        T = tangents[lo].lerp(tangents[hi], f).normalized()
        D = Ds[lo].lerp(Ds[hi], f)
        D = (D - T * D.dot(T)).normalized()
        r = lerp(radii[lo], radii[hi], f)
        return P, T, D, r

    sucker_count = 0
    # Optional fixed arc-length normaliser: lets alternative poses of the same
    # arm keep an identical sucker grid / vertex count (used by shape keys).
    arc_total = norm_total if norm_total else total

    def place_sucker(s, phi, R) -> None:
        nonlocal sucker_count
        P, T, D, r = frame_at(s)
        S = T.cross(D).normalized()
        c, sn = math.cos(phi), math.sin(phi)
        # direction around the elliptical section; phi=0 is the underside
        U = (D * c + S * sn).normalized()
        rd, rw = 0.935, 1.055
        r_surf = r * math.sqrt((rd * c) ** 2 + (rw * sn) ** 2)
        # average the local rope modulation so the cup skirt is fully seated
        a_sec = phi if phi >= 0 else phi + 2.0 * math.pi
        r_surf *= section_mod_for_frame(s, a_sec, phase)
        N = (D * (c / rd) + S * (sn / rw))
        N = (N - T * N.dot(T)).normalized()
        Q = P + U * r_surf
        # local frame: x along arm, y across, z outward
        ex = (T - N * T.dot(N)).normalized()
        ey = N.cross(ex).normalized()
        Rj = R * (0.96 + 0.08 * fbm((s * 31.0 + phase, 2.1, 0.7), 2, 1.0))
        sv, sf = build_sucker_local(Rj, n_seg=12, phase=phase * 0.37 + s * 9.0)
        base_idx = len(verts)
        for lx, ly, lz in sv:
            p = Q + ex * lx + ey * ly + N * lz
            verts.append(tuple(p))
        for f in sf:
            faces.append(tuple(base_idx + k for k in f))
            fmat.append(1)
        sucker_count += 1

    # helper matching the tube's section modulation at an arbitrary s
    def section_mod_for_frame(s, a, ph):
        mod = 1.0
        mod += 0.024 * math.sin(2.0 * a + ph * 1.3 + s * 4.6)
        mod += 0.018 * math.sin(3.0 * a - 0.6 + ph + s * 7.0)
        top = max(0.0, -math.cos(a)) ** 1.6
        if top > 0.0:
            pv = fbm((s * 17.0 + ph, 2.4 * math.cos(a) + 3.0 * math.sin(a),
                      ph * 0.7 + 1.3 * math.sin(a * 2.0)), octaves=2, freq=1.0, offset=4.0)
            mod += 0.060 * top * max(0.0, pv + 0.15)
        return mod

    def sucker_R(s, r):
        return clamp(0.445 * r, 0.0100, 0.086)

    # Optional shared sucker plan: when rebuilding the same arm in other poses
    # (for shape keys), the caller passes the same list so every pose gets an
    # identical sucker grid (s, phi, R) and therefore an identical vertex count.
    if sucker_plan is None:
        sucker_plan = []
    if not sucker_plan:
        # double row: s in [0.155, 0.560)
        s = 0.155
        row = -1.0
        row_phi = math.radians(23.0)
        while s < 0.565:
            _, _, _, r = frame_at(s)
            R = sucker_R(s, r) * 0.97
            sucker_plan.append((s, row * row_phi, R))
            s += (2.18 * R) / arc_total
            row = -row
        # single row: s in [0.590, 0.980]
        s = 0.595
        while s < 0.982:
            _, _, _, r = frame_at(s)
            R = sucker_R(s, r) * 0.95
            if R < 0.0100:
                break
            sucker_plan.append((s, 0.0, R))
            s += (2.10 * R) / arc_total
    for s_pl, phi_pl, R_pl in sucker_plan:
        place_sucker(s_pl, phi_pl, R_pl)

    # 8) mesh + materials + normals
    a = Vector(pts[0])  # origin at the buried root control point
    me = bpy.data.meshes.new(f'Octopus_Tentacle_{spec["label"]}_mesh')
    local_verts = [(v[0] - a.x, v[1] - a.y, v[2] - a.z) for v in verts]
    me.from_pydata(local_verts, [], faces)
    me.update()
    me.materials.append(materials['tentacle'])
    me.materials.append(materials['sucker'])
    for poly, mi in zip(me.polygons, fmat):
        poly.material_index = mi
        poly.use_smooth = True
    obj = bpy.data.objects.new(f'Octopus_Tentacle_{spec["label"]}', me)
    collection.objects.link(obj)
    obj.location = a
    obj.parent = root
    # recalc outward normals on the closed tube and every closed sucker island
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    obj['part'] = 'tentacle'
    obj['index'] = index
    obj['base_angle_deg'] = spec['theta']
    obj['arc_length'] = round(total, 4)
    obj['base_radius'] = round(radii[0], 4)
    obj['tip_radius'] = round(radii[-1], 4)
    obj['sucker_count'] = sucker_count
    obj['sucker_layout'] = '2 staggered rows proximal -> 1 row distal'
    return obj, total, sucker_count


# ---------------------------------------------------------------------------
# Character assembly
# ---------------------------------------------------------------------------

def build_character(scene):
    root_coll = cs.new_collection('char_octopus', scene)
    root = bpy.data.objects.new('Octopus_Root', None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.6
    root_coll.objects.link(root)
    root['character'] = 'Coda the clay octopus'
    root['style'] = 'cute hand-sculpted yellow clay, piano-ready'
    root['tentacles'] = 8
    root['tentacle_layout'] = 'each tentacle is a separate mesh with its own origin'
    root['sucker_layout'] = '2 staggered rows proximal -> 1 row distal, underside'
    root['units'] = 'Blender units (1 BU = 10 cm)'

    mats = make_materials()
    body = build_body(root_coll, mats['body'], root)
    objects = {'body': body}
    glints = []

    eye_specs = {'R': (-0.228, 1.088), 'L': (0.228, 1.088)}  # L = character's left (+X)
    for side, (cx, cz) in eye_specs.items():
        eye, gs = build_eye(cx, cz, side, root_coll, mats, root)
        objects[f'eye_{side}'] = eye
        glints.extend(gs)
    objects['glints'] = glints
    objects['blush_L'] = build_blush(0.440, 0.928, 'L', root_coll, mats, root)
    objects['blush_R'] = build_blush(-0.440, 0.928, 'R', root_coll, mats, root)

    tentacles, arc_lens, sucker_counts = [], [], []
    for idx, spec in enumerate(TENTACLES, start=1):
        ob, total, sc = build_tentacle(spec, idx, root_coll, mats, root)
        tentacles.append(ob)
        arc_lens.append(total)
        sucker_counts.append(sc)
    objects['tentacles'] = tentacles
    objects['root'] = root
    objects['materials'] = mats

    for ob in root_coll.all_objects:
        if ob.type == 'MESH' and ob is not body and ob not in tentacles and ob not in glints \
                and ob not in (objects['blush_L'], objects['blush_R']) \
                and ob not in (objects['eye_L'], objects['eye_R']):
            ob.parent = root
    # parent blush explicitly (already parented inside builder)
    print(f'[octopus] tentacles: {len(tentacles)}, arc lengths '
          f'{["%.2f" % v for v in arc_lens]}, suckers {sucker_counts} '
          f'(total {sum(sucker_counts)})')
    return root_coll, root, objects


# ---------------------------------------------------------------------------
# Studio, cameras, lights
# ---------------------------------------------------------------------------

def build_studio(scene, mats):
    coll = cs.new_collection('Studio', scene)
    cs.build_cyclorama(coll, mats['stage'], floor_r=12.5, cove_r=7.0,
                       height=24.0, segments=128)
    cs.setup_world(scene, color=(0.016, 0.020, 0.022), strength=0.38)

    lights = {}
    lights['key'] = cs.add_area_light(
        'Light_Key', (-5.0, -6.6, 7.4), (0.05, -0.25, 1.35), coll,
        energy=1500.0, color=(1.0, 0.92, 0.82), size=5.0)
    lights['fill'] = cs.add_area_light(
        'Light_Fill', (6.4, -4.4, 3.9), (0.25, -0.20, 1.35), coll,
        energy=420.0, color=(0.70, 0.84, 1.0), size=6.0)
    lights['rim'] = cs.add_area_light(
        'Light_Rim', (2.6, 6.0, 6.5), (0.0, 0.10, 1.60), coll,
        energy=1500.0, color=(1.0, 0.83, 0.64), size=4.2)
    lights['rim2'] = cs.add_area_light(
        'Light_RimLeft', (-5.4, 4.4, 4.6), (-0.15, 0.10, 1.45), coll,
        energy=620.0, color=(0.72, 0.85, 1.0), size=4.0)
    lights['top'] = cs.add_area_light(
        'Light_TopSoft', (-0.5, -1.4, 8.6), (0.0, -0.20, 1.45), coll,
        energy=300.0, color=(1.0, 0.95, 0.88), size=5.8)

    cams = {}
    cams['hero'] = cs.make_camera(
        'Cam_Hero', (4.55, -8.85, 3.22), (0.06, -0.22, 1.24), coll,
        lens=59.0, fstop=8.0)
    # Turnaround cameras: slightly elevated so the seamless floor fills the
    # lower frame in orthographic projection (no black band under the horizon).
    cams['front'] = cs.make_camera(
        'Cam_Front', (0.0, -6.7, 2.65), (0.0, 0.0, 1.42), coll,
        ortho=True, ortho_scale=6.1)
    cams['side'] = cs.make_camera(
        'Cam_Side', (6.7, 0.0, 2.65), (0.0, 0.0, 1.42), coll,
        ortho=True, ortho_scale=6.1)
    cams['back'] = cs.make_camera(
        'Cam_Back', (0.0, 6.7, 2.65), (0.0, 0.0, 1.42), coll,
        ortho=True, ortho_scale=6.1)
    cams['top'] = cs.make_camera(
        'Cam_Top', (0.0, 0.0, 10.0), (0.0, 0.0, 0.0), coll,
        ortho=True, ortho_scale=6.6)
    cams['top'].rotation_euler = (0.0, 0.0, 0.0)
    # traditional 3/4 turnaround view, hide in final .blend (kept for sheets)
    cams['threequarter'] = cs.make_camera(
        'Cam_ThreeQuarter', (5.8, -8.8, 3.9), (0.05, -0.05, 1.52), coll,
        ortho=True, ortho_scale=6.0)
    # detail view: face + front arms + the rolled-up sucker "piano hand"
    cams['closeup'] = cs.make_camera(
        'Cam_TentacleCloseup', (4.60, -3.90, 1.70), (1.62, -1.12, 0.64), coll,
        lens=76.0, fstop=7.1)
    # macro on the raised arm's single-file cups and the soft neighbouring arms
    cams['suckers'] = cs.make_camera(
        'Cam_SuckersMacro', (4.15, -3.15, 1.42), (2.02, -0.98, 0.63), coll,
        lens=90.0, fstop=7.1)
    # face / hood / eyes closeup
    cams['face'] = cs.make_camera(
        'Cam_Face', (1.55, -4.65, 1.95), (0.0, -0.42, 1.48), coll,
        lens=86.0, fstop=8.0)
    scene.camera = cams['hero']
    return cams, lights


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def parse_args(argv):
    opts = {'render': 'hero', 'test': False, 'save': True, 'out': None, 'views': None}
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--render':
            opts['render'] = args[i + 1].lower()
            i += 2
        elif a == '--test':
            opts['test'] = True
            i += 1
        elif a == '--no-save':
            opts['save'] = False
            i += 1
        elif a == '--out':
            opts['out'] = args[i + 1]
            i += 2
        elif a == '--views':
            opts['views'] = [v.strip().lower() for v in args[i + 1].split(',') if v.strip()]
            i += 2
        else:
            raise SystemExit(f'Unknown argument: {a}')
    if opts['render'] not in ('none', 'test', 'hero', 'all'):
        raise SystemExit(f'Unknown --render value: {opts["render"]}')
    return opts


def main():
    opts = parse_args(sys.argv)
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Octopus_Studio'

    coll, root, objects = build_character(scene)
    cams, lights = build_studio(scene, objects['materials'])
    cs.setup_render(scene, samples=144, res=(1500, 1200), exposure=0.42,
                    look='None')
    try:
        scene.view_settings.view_transform = 'Khronos PBR Neutral'
    except Exception:
        pass

    scene['character'] = 'Coda the clay octopus'
    scene['project'] = 'clay-snails'
    scene['notes'] = ('Cute hand-sculpted yellow clay octopus, inspired by the reference toy; '
                      'eight separately modelled piano-ready tentacles with 2->1 sucker rows.')
    # copyright / IP metadata (same convention as the other clay-snails models)
    cn.stamp_scene(scene, asset_id='Octopus')
    cn.stamp_root(root, asset_id='Octopus')
    cn.stamp_collection(coll, 'Octopus')
    # metadata on the object and materials
    for m in objects['materials'].values():
        if m.name.startswith('Clay_'):
            m['finish'] = 'hand-worked matte polymer clay'

    bpy.context.view_layer.update()
    meshes = [o for o in coll.all_objects if o.type == 'MESH']
    print(f'[octopus] built in {time.time() - t0:.1f}s: {len(meshes)} meshes, '
          f'{sum(len(o.data.vertices) for o in meshes)} verts, '
          f'{sum(len(o.data.polygons) for o in meshes)} faces')
    zs = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    print('[octopus] bounds x[%.2f, %.2f] y[%.2f, %.2f] z[%.2f, %.2f]' % (
        min(v.x for v in zs), max(v.x for v in zs),
        min(v.y for v in zs), max(v.y for v in zs),
        min(v.z for v in zs), max(v.z for v in zs)))

    if opts['save']:
        blend_path = opts['out'] or os.path.join(ROOT, 'Octopus.blend')
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f'[octopus] saved {blend_path}')

    mode = opts['render']
    if mode == 'none':
        return
    renders = os.path.join(ROOT, 'renders')
    os.makedirs(renders, exist_ok=True)
    is_test = opts['test'] or mode == 'test'

    view_names = opts['views']
    if mode == 'hero':
        view_names = view_names or ['hero']
    elif mode == 'all':
        view_names = view_names or ['hero', 'closeup', 'suckers', 'face',
                                   'front', 'side', 'back', 'top']
    elif mode == 'test':
        view_names = view_names or ['hero', 'front', 'top', 'closeup']

    cam_by_view = {
        'hero': ('hero', (1500, 1200), 160),
        'front': ('front', (1100, 880), 100),
        'side': ('side', (1100, 880), 100),
        'top': ('top', (1100, 1100), 100),
        'back': ('back', (1100, 880), 100),
        'closeup': ('closeup', (1320, 1100), 144),
        'suckers': ('suckers', (1320, 1100), 144),
        'face': ('face', (1320, 1100), 144),
        'threequarter': ('threequarter', (1100, 880), 100),
    }
    prefix = '_test_' if is_test else ''
    for view in view_names:
        cam_key, res, samples = cam_by_view[view]
        if is_test:
            res = (int(res[0] * 0.52), int(res[1] * 0.52))
            samples = 28
        path = os.path.join(renders, f'{prefix}octopus_{view}.png')
        cs.render_view(scene, cams[cam_key], path, res=res, samples=samples)
        print(f'[octopus] rendered {view} -> {path}')
    scene.camera = cams['hero']
    # persist the final camera + render config
    if opts['save']:
        cs.setup_render(scene, samples=144, res=(1500, 1200), exposure=0.42,
                        look='None')
        try:
            scene.view_settings.view_transform = 'Khronos PBR Neutral'
        except Exception:
            pass
        scene.camera = cams['hero']
        bpy.ops.wm.save_as_mainfile(filepath=opts['out'] or os.path.join(ROOT, 'Octopus.blend'))


if __name__ == '__main__':
    main()
