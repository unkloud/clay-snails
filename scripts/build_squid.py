"""Build Coda -- the soft, piano-ready clay SQUID -- from scratch.

Species correction: Coda is a squid (Decabranchia: 8 arms + 2 feeding
tentacles = 10 appendages), not an octopus.  The redesign keeps the butter-
yellow clay body and the cute face, but rebuilds the anatomy after real squid
morphology (see docs/squid-anatomy.md):

  * head (z 0.56-1.14): rounded, with two large charcoal eyes + catchlights,
    apricot blush, a tiny dark chitin beak under the arm crown
  * collar (z ~1.14): the rolled mantle-opening rim around the neck
  * funnel / siphon: a short muscular clay spout on the ventral (front)
    midline under the collar, with a dark recessed opening
  * mantle (z 1.18-3.35): long muscular cone, widest around z~1.85 and
    tapering to the pointed posterior apex
  * paired lateral fins (`Squid_Fin_L/R`): soft rounded clay paddles at the
    mantle apex
  * 8 shorter arms (`Squid_Tentacle_01..08`): 2 rows of suckers nearly the
    whole way, single row at the tip
  * 2 long feeding tentacles (`Squid_Tentacle_09/10`): slender smooth stalks
    (no suckers), each ending in a flattened lanceolate club with 4 rows of
    small suckers
  * chromatophores: sparse warm-amber clay dots pressed into the yellow skin
  * deep teal seamless studio, warm key, cool fill, amber rim

Usage (from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid.py -- --render all
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid.py -- --render none
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid.py -- --render test --views hero,front,closeup

Outputs:
  Squid.blend
  renders/squid_hero.png         hero 3/4 portrait (1500x1200)
  renders/squid_closeup.png      head, funnel, front arms + raised arm
  renders/squid_suckers.png      macro of a feeding-tentacle club (4-row cups)
  renders/squid_face.png         eyes, beak, collar, mantle thumbprints
  renders/squid_front.png, squid_side.png, squid_back.png,
  renders/squid_top.png          orthographic turnaround (top is 1100x1100)
  renders/squid_sheet.png        contact sheet (scripts/make_squid_sheet.py)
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
COL_BEAK = ('#4A2F1F', '#1E130D', '#6B4630')
COL_FUNNEL_INNER = ('#3B2720', '#140D0A', '#5C4033')
COL_CHROMA = '#DE8A0E'

# Squid body loft: (z, half-width X, half-depth Y, centre X, centre Y).
# Three clear squid regions, bottom -> top:
#   * head (z 0.56-1.08): rounded, slightly narrower than the mantle, bears
#     the two large lateral eyes, the blush and the arm crown around the mouth
#   * collar / neck pinch (z 1.14): the rolled mantle-opening rim, with the
#     funnel emerging on the ventral (front) midline
#   * mantle (z 1.18-3.345): long muscular cone, widest around z~1.85 and
#     tapering to the pointed posterior apex that carries the paired fins
BODY_KEYS = [
    (0.560, 0.055, 0.055, 0.000, -0.020),
    (0.600, 0.185, 0.175, 0.000, -0.020),
    (0.660, 0.300, 0.280, 0.000, -0.018),
    (0.760, 0.385, 0.360, 0.000, -0.012),
    (0.880, 0.428, 0.400, 0.000, -0.006),
    (1.000, 0.432, 0.404, 0.000, 0.000),
    (1.080, 0.402, 0.380, 0.000, 0.004),
    (1.140, 0.355, 0.338, 0.000, 0.008),
    (1.185, 0.385, 0.366, 0.000, 0.010),
    (1.300, 0.475, 0.450, 0.000, 0.016),
    (1.550, 0.548, 0.518, 0.000, 0.026),
    (1.850, 0.578, 0.545, 0.000, 0.042),
    (2.150, 0.558, 0.527, 0.000, 0.062),
    (2.450, 0.488, 0.462, 0.000, 0.082),
    (2.700, 0.398, 0.382, 0.000, 0.102),
    (2.920, 0.300, 0.290, 0.000, 0.122),
    (3.100, 0.200, 0.194, 0.000, 0.138),
    (3.240, 0.110, 0.108, 0.000, 0.150),
    (3.320, 0.045, 0.045, 0.000, 0.158),
    (3.345, 0.016, 0.016, 0.000, 0.160),
]
BODY_ZMIN, BODY_ZMAX = BODY_KEYS[0][0], BODY_KEYS[-1][0]

# Soft thumb-press dents, placed on the actual surface at build time.
# Front/back: (x, z, depth, sigma);  sides: (angle_deg, z, depth, sigma).
BODY_DENTS_FRONT = [
    (0.225, 2.060, 0.028, 0.105),
    (-0.270, 2.280, 0.022, 0.100),
    (0.330, 1.620, 0.016, 0.085),
    (0.190, 1.270, 0.012, 0.070),
]
BODY_DENTS_BACK = [
    (-0.170, 2.160, 0.026, 0.115),
    (0.210, 1.760, 0.022, 0.105),
    (-0.270, 1.560, 0.018, 0.095),
    (0.150, 1.210, 0.014, 0.080),
]
BODY_DENTS_SIDE = [
    (-8.0, 1.450, 0.016, 0.085),
    (168.0, 2.050, 0.020, 0.105),
    (62.0, 2.350, 0.018, 0.095),
    (-95.0, 2.460, 0.016, 0.095),
]

# Arm radius profile along normalised arc length (8 shorter arms).
RAD_KEYS = [
    (0.00, 0.165), (0.06, 0.176), (0.15, 0.160), (0.27, 0.140),
    (0.39, 0.120), (0.51, 0.101), (0.63, 0.083), (0.74, 0.066),
    (0.84, 0.051), (0.92, 0.038), (0.97, 0.026), (1.00, 0.014),
]

# Feeding-tentacle radius profile along normalised arc length: slender smooth
# stalk (s 0-0.72) that swells into a flattened lanceolate club (s 0.76-1.0).
TENTACLE_RAD_KEYS = [
    (0.00, 0.085), (0.05, 0.092), (0.15, 0.082), (0.30, 0.070),
    (0.45, 0.060), (0.60, 0.052), (0.72, 0.049), (0.77, 0.064),
    (0.82, 0.090), (0.87, 0.102), (0.92, 0.100), (0.955, 0.082),
    (0.98, 0.050), (1.00, 0.014),
]

# Eight independent arm poses (BU, ~10 cm).  Units are BU.
#   theta : base azimuth in degrees (0=+X, -90=front, +90=back)
#   r/a/z : radial distance, angular swing (deg) and height per control point
#   twist : optional roll of the sucker side around the arm, per control point
# Root ring stays at z=0.80 / r=0.38 (arms 01-08) so the piano rig's key
# trajectories keep working.  Arms are now shorter than the old octopus arms.
ARM_COMMON = dict(kind='arm', sucker_layout='arm', sucker_scale=0.445,
                  sucker_min=0.010, sucker_max=0.075)
ARMS = [
    dict(
        label='01_front_right', theta=-112.0, scale=0.96, seed=1.3,
        r=[0.38, 0.51, 0.67, 0.85, 1.03, 1.21, 1.39, 1.55, 1.68, 1.77, 1.82],
        a=[0.0, 0.0, -1.0, -2.0, -2.0, -1.0, 0.0, 1.0, 2.0, 2.0, 2.0],
        z=[0.80, 0.72, 0.56, 0.40, 0.28, 0.20, 0.15, 0.13, 0.14, 0.20, 0.30],
        twist=[0.0, 0.0, 0.0, 0.0, 0.0, 2.0, 6.0, 12.0, 18.0, 22.0, 24.0],
        **ARM_COMMON,
    ),
    dict(
        label='02_front_left', theta=-68.0, scale=0.97, seed=2.1,
        r=[0.38, 0.51, 0.67, 0.84, 1.01, 1.17, 1.33, 1.47, 1.59, 1.67, 1.71],
        a=[0.0, 0.0, 0.0, 1.0, 1.0, 0.0, -1.0, -3.0, -6.0, -10.0, -14.0],
        z=[0.80, 0.72, 0.56, 0.40, 0.28, 0.20, 0.15, 0.14, 0.20, 0.36, 0.54],
        twist=[0.0, 0.0, 0.0, 0.0, 2.0, 8.0, 18.0, 32.0, 46.0, 56.0, 62.0],
        **ARM_COMMON,
    ),
    dict(
        label='03_side_left_raised', theta=-16.0, scale=1.00, seed=3.7,
        r=[0.38, 0.51, 0.67, 0.84, 1.01, 1.18, 1.34, 1.49, 1.62, 1.72, 1.78, 1.80],
        a=[0.0, 0.0, 2.0, 4.0, 5.0, 5.0, 4.0, 2.0, 0.0, -3.0, -7.0, -11.0],
        z=[0.80, 0.72, 0.56, 0.40, 0.28, 0.20, 0.15, 0.15, 0.28, 0.48, 0.70, 0.90],
        twist=[0.0, 0.0, 4.0, 10.0, 20.0, 30.0, 38.0, 42.0, 40.0, 36.0, 30.0, 26.0],
        **ARM_COMMON,
    ),
    dict(
        label='04_back_left', theta=24.0, scale=0.94, seed=4.4,
        r=[0.38, 0.51, 0.67, 0.85, 1.03, 1.21, 1.39, 1.56, 1.71, 1.83, 1.90],
        a=[0.0, 0.0, 1.0, 2.0, 2.0, 1.0, 0.0, -2.0, -5.0, -9.0, -14.0],
        z=[0.80, 0.72, 0.56, 0.40, 0.28, 0.20, 0.15, 0.13, 0.14, 0.19, 0.27],
        twist=[0.0, 0.0, -6.0, -14.0, -22.0, -28.0, -32.0, -34.0, -35.0, -34.0, -32.0],
        **ARM_COMMON,
    ),
    dict(
        label='05_back_left_rear', theta=68.0, scale=0.92, seed=5.2,
        r=[0.38, 0.51, 0.67, 0.85, 1.03, 1.21, 1.39, 1.56, 1.70, 1.80, 1.86, 1.89],
        a=[0.0, 0.0, 2.0, 3.0, 3.0, 2.0, 0.0, -2.0, -4.0, -6.0, -9.0, -12.0],
        z=[0.80, 0.72, 0.56, 0.40, 0.28, 0.20, 0.15, 0.13, 0.15, 0.25, 0.40, 0.54],
        twist=[0.0, 0.0, 0.0, 0.0, 0.0, 2.0, 5.0, 10.0, 15.0, 19.0, 22.0, 24.0],
        **ARM_COMMON,
    ),
    dict(
        label='06_back_right_rear', theta=112.0, scale=0.93, seed=6.3,
        r=[0.38, 0.51, 0.67, 0.85, 1.03, 1.21, 1.39, 1.56, 1.71, 1.82, 1.89, 1.91],
        a=[0.0, 0.0, -1.0, -2.0, -2.0, -1.0, 0.0, 2.0, 4.0, 7.0, 10.0, 12.0],
        z=[0.80, 0.72, 0.56, 0.40, 0.28, 0.20, 0.15, 0.13, 0.13, 0.14, 0.16, 0.22],
        twist=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -2.0, -4.0, -6.0, -8.0, -9.0, -10.0],
        **ARM_COMMON,
    ),
    dict(
        label='07_back_right', theta=158.0, scale=0.96, seed=7.4,
        r=[0.38, 0.51, 0.67, 0.85, 1.03, 1.22, 1.40, 1.57, 1.72, 1.84, 1.91, 1.93],
        a=[0.0, 0.0, -1.0, -2.0, -2.0, -1.0, 0.0, 2.0, 4.0, 7.0, 10.0, 12.0],
        z=[0.80, 0.72, 0.56, 0.40, 0.28, 0.20, 0.15, 0.13, 0.14, 0.19, 0.27, 0.33],
        twist=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 2.0, 5.0, 8.0, 11.0, 14.0, 16.0],
        **ARM_COMMON,
    ),
    dict(
        label='08_side_right_front', theta=202.0, scale=0.94, seed=8.6,
        r=[0.38, 0.51, 0.67, 0.85, 1.03, 1.20, 1.38, 1.54, 1.68, 1.78, 1.84, 1.85],
        a=[0.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 7.0, 10.0, 14.0, 19.0, 26.0],
        z=[0.80, 0.72, 0.56, 0.40, 0.28, 0.20, 0.15, 0.13, 0.14, 0.19, 0.27, 0.35],
        twist=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 3.0, 7.0, 12.0, 17.0, 22.0, 26.0],
        **ARM_COMMON,
    ),
]

# Two long feeding tentacles (appendages 09 / 10), ventrolateral between the
# 3rd and 4th arm pairs.  Absolute root-local points (x, y, z) define the
# relaxed pose: long smooth stalk sweeping out and down to the floor, then a
# graceful upward curl ending in a flattened club held up for the camera.
T09_POINTS = [
    (0.338, 0.036, 0.740), (0.465, 0.022, 0.665), (0.640, -0.018, 0.530),
    (0.845, -0.075, 0.375), (1.070, -0.145, 0.250), (1.310, -0.215, 0.170),
    (1.560, -0.285, 0.145), (1.800, -0.345, 0.185), (2.010, -0.395, 0.300),
    (2.170, -0.435, 0.460), (2.260, -0.465, 0.640), (2.270, -0.490, 0.820),
    (2.215, -0.510, 0.980), (2.105, -0.530, 1.090), (1.975, -0.550, 1.145),
    (1.845, -0.565, 1.155), (1.715, -0.570, 1.115), (1.600, -0.565, 1.030),
]
T10_POINTS = [
    (-0.338, 0.036, 0.740), (-0.470, 0.040, 0.660), (-0.655, 0.032, 0.515),
    (-0.870, 0.004, 0.355), (-1.100, -0.036, 0.230), (-1.345, -0.086, 0.160),
    (-1.595, -0.146, 0.145), (-1.835, -0.210, 0.195), (-2.035, -0.290, 0.320),
    (-2.175, -0.370, 0.490), (-2.250, -0.440, 0.670), (-2.240, -0.495, 0.850),
    (-2.160, -0.535, 1.000), (-2.030, -0.565, 1.100), (-1.885, -0.590, 1.135),
    (-1.735, -0.605, 1.105), (-1.600, -0.610, 1.030), (-1.490, -0.605, 0.930),
]

TENTACLE_COMMON = dict(
    kind='tentacle', sucker_layout='club', rad_keys=TENTACLE_RAD_KEYS,
    rd_stalk=0.92, rw_stalk=1.04, rd_club=0.66, rw_club=1.22,
    club_start=0.76, sucker_scale=0.17, sucker_min=0.008, sucker_max=0.026,
)
TENTACLES = [
    dict(
        label='09_feeding_left', theta=6.0, scale=1.0, seed=9.4,
        points=T09_POINTS,
        twist=[0, 0, 0, 0, 0, 0, 0, 0, 0, -10, -25, -45, -65, -80, -92, -100, -105, -108],
        **TENTACLE_COMMON,
    ),
    dict(
        label='10_feeding_right', theta=174.0, scale=1.0, seed=10.7,
        points=T10_POINTS,
        twist=[0, 0, 0, 0, 0, 0, 0, 0, 0, 10, 25, 45, 65, 80, 92, 100, 105, 108],
        **TENTACLE_COMMON,
    ),
]

APPENDAGES = ARMS + TENTACLES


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
    """Loose, partial thumbprint whorls pressed into the mantle clay."""
    stamps = []
    # big fingerprint on the front-left of the mantle (hero side)
    p, n = body_front_surface(0.225, 2.040)
    stamps.append(make_stamp(p, n, 0.135, 0.190, rings=10, rot=0.45, phase=0.4))
    # back of the mantle
    p = body_back_surface(-0.170, 2.180)
    stamps.append(make_stamp(p, (0.0, 1.0, 0.0), 0.155, 0.205, rings=11, rot=0.15, phase=1.1))
    # left flank above the raised arm
    rx, ry, xc, yc = body_eval(1.760)
    th = math.radians(-28.0)
    p = Vector((xc + rx * math.cos(th), yc + ry * math.sin(th), 1.760))
    stamps.append(make_stamp(p, (math.cos(th) / rx, math.sin(th) / ry, 0.0),
                             0.090, 0.130, rings=8, rot=0.2, phase=0.9))
    # right rear side of the mantle
    rx, ry, xc, yc = body_eval(1.980)
    th = math.radians(165.0)
    p = Vector((xc + rx * math.cos(th), yc + ry * math.sin(th), 1.980))
    stamps.append(make_stamp(p, (math.cos(th) / rx, math.sin(th) / ry, 0.0),
                             0.115, 0.150, rings=9, rot=-0.3, phase=2.2))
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
                       emission_strength=0.0, chromatophores=None):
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

    # ---- squid chromatophores: sparse warm-amber dots pressed into the clay ---
    if chromatophores:
        vscale, vrad, gate_lo, gate_hi, strength = chromatophores
        vor = nodes.new('ShaderNodeTexVoronoi')
        vor.voronoi_dimensions = '3D'
        vor.feature = 'F1'
        vor.distance = 'EUCLIDEAN'
        vor.location = (-520, 110)
        vor.inputs['Scale'].default_value = vscale
        vor.inputs['Randomness'].default_value = 1.0
        links.new(tex.outputs['Object'], vor.inputs['Vector'])
        dm = nodes.new('ShaderNodeMapRange')
        dm.location = (-300, 110)
        dm.clamp = True
        dm.interpolation_type = 'SMOOTHSTEP'
        dm.inputs['From Min'].default_value = 0.045
        dm.inputs['From Max'].default_value = vrad
        dm.inputs['To Min'].default_value = 1.0
        dm.inputs['To Max'].default_value = 0.0
        links.new(vor.outputs['Distance'], dm.inputs['Value'])
        gn = nodes.new('ShaderNodeTexNoise')
        gn.location = (-520, -150)
        gn.inputs['Scale'].default_value = 4.2
        gn.inputs['Detail'].default_value = 2.2
        gn.inputs['Roughness'].default_value = 0.52
        gn.inputs['Distortion'].default_value = 0.25
        links.new(tex.outputs['Object'], gn.inputs['Vector'])
        gr = nodes.new('ShaderNodeMapRange')
        gr.location = (-300, -150)
        gr.clamp = True
        gr.interpolation_type = 'SMOOTHSTEP'
        gr.inputs['From Min'].default_value = gate_lo
        gr.inputs['From Max'].default_value = gate_hi
        gr.inputs['To Min'].default_value = 0.0
        gr.inputs['To Max'].default_value = 1.0
        links.new(gn.outputs['Fac'], gr.inputs['Value'])
        m_dot = nodes.new('ShaderNodeMath')
        m_dot.operation = 'MULTIPLY'
        m_dot.location = (-60, 20)
        links.new(dm.outputs['Result'], m_dot.inputs[0])
        links.new(gr.outputs['Result'], m_dot.inputs[1])
        m_fac = nodes.new('ShaderNodeMath')
        m_fac.operation = 'MULTIPLY'
        m_fac.location = (90, 20)
        links.new(m_dot.outputs[0], m_fac.inputs[0])
        m_fac.inputs[1].default_value = strength
        mix = nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MIX'
        mix.location = (280, 210)
        links.new(m_fac.outputs[0], mix.inputs['Fac'])
        links.new(ramp.outputs['Color'], mix.inputs['Color1'])
        dot = cs.hex_lin(COL_CHROMA)
        mix.inputs['Color2'].default_value = tuple(dot[:3]) + (1.0,)
        links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
    else:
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
    # chromatophores tuple: (voronoi scale, dot radius, gate lo, gate hi, strength)
    CHROMA_BODY = (9.5, 0.210, 0.44, 0.60, 0.78)
    CHROMA_ARM = (11.0, 0.205, 0.45, 0.61, 0.62)
    mats['body'] = make_clay_material(
        'Clay_Squid_ButterYellow', *COL_BODY,
        roughness=0.84, spec=0.27, sheen=0.10,
        coarse=(4.6, 5.0, 0.26, 0.012),
        pebble=(24.0, 3.0, 0.22, 0.0055),
        stamps=body_stamps(), stamp_bump=(0.30, 0.0072),
        fine=(170.0, 2.4, 0.32, 0.0028),
        color_scale=(2.7, 21.0), subsurface=0.070,
        sub_radius=(1.0, 0.42, 0.16), sub_scale=0.080,
        chromatophores=CHROMA_BODY,
    )
    # Same butter-yellow clay for the appendage tubes, fins, collar and funnel,
    # without body-space thumb stamps (each is its own object).
    mats['tentacle'] = make_clay_material(
        'Clay_Squid_ButterYellow_Tentacle', *COL_BODY,
        roughness=0.84, spec=0.27, sheen=0.10,
        coarse=(4.2, 5.0, 0.26, 0.012),
        pebble=(22.0, 3.4, 0.26, 0.0055),
        fine=(165.0, 2.4, 0.32, 0.0028),
        color_scale=(2.7, 21.0), subsurface=0.070,
        sub_radius=(1.0, 0.42, 0.16), sub_scale=0.080,
        chromatophores=CHROMA_ARM,
    )
    mats['fin'] = make_clay_material(
        'Clay_Squid_ButterYellow_Fin', *COL_BODY,
        roughness=0.84, spec=0.27, sheen=0.10,
        coarse=(4.0, 5.0, 0.28, 0.012),
        pebble=(20.0, 3.4, 0.24, 0.0052),
        fine=(165.0, 2.4, 0.32, 0.0028),
        color_scale=(2.9, 22.0), subsurface=0.085,
        sub_radius=(1.0, 0.46, 0.18), sub_scale=0.085,
        chromatophores=(10.5, 0.205, 0.44, 0.61, 0.80),
    )
    mats['sucker'] = make_clay_material(
        'Clay_Squid_SuckerCream', *COL_SUCKER,
        roughness=0.78, spec=0.30, sheen=0.08,
        coarse=(12.0, 3.0, 0.10, 0.006),
        pebble=None,
        fine=(180.0, 2.0, 0.20, 0.0022),
        color_scale=(7.0, 34.0), subsurface=0.11,
        sub_radius=(1.0, 0.55, 0.24), sub_scale=0.07,
        ramp_positions=(0.30, 0.50, 0.70),
    )
    mats['eye'] = make_clay_material(
        'Clay_Squid_CharcoalEye', *COL_EYE,
        roughness=0.58, spec=0.28, sheen=0.0,
        coarse=(9.0, 3.0, 0.10, 0.004),
        pebble=None,
        fine=(70.0, 2.0, 0.14, 0.0015),
        color_scale=(5.0, 28.0), subsurface=0.0,
        coat=0.0, coat_rough=0.32,
        ramp_positions=(0.34, 0.50, 0.66),
    )
    mats['glint'] = make_clay_material(
        'Clay_Squid_WarmGlint', '#FFF7E6', '#F0E2C4', '#FFFFFF',
        roughness=0.34, spec=0.35, sheen=0.0,
        coarse=None, pebble=None,
        fine=(85.0, 1.5, 0.05, 0.001),
        color_scale=(4.0, 22.0), subsurface=0.05,
        emission='#FFF2D6', emission_strength=0.25,
    )
    mats['blush'] = make_clay_material(
        'Clay_Squid_ApricotBlush', *COL_BLUSH,
        roughness=0.86, spec=0.24, sheen=0.12,
        coarse=(15.0, 3.0, 0.12, 0.006),
        pebble=None,
        fine=(165.0, 2.2, 0.24, 0.0026),
        color_scale=(6.0, 26.0), subsurface=0.09,
        sub_radius=(1.0, 0.38, 0.12), sub_scale=0.06,
    )
    mats['beak'] = make_clay_material(
        'Clay_Squid_ChitinBeak', *COL_BEAK,
        roughness=0.46, spec=0.34, sheen=0.0,
        coarse=(11.0, 3.0, 0.10, 0.004),
        pebble=None,
        fine=(90.0, 2.0, 0.16, 0.0016),
        color_scale=(6.0, 30.0), subsurface=0.0,
        coat=0.18, coat_rough=0.30,
        ramp_positions=(0.34, 0.50, 0.66),
    )
    mats['funnel_inner'] = make_clay_material(
        'Clay_Squid_FunnelDark', *COL_FUNNEL_INNER,
        roughness=0.62, spec=0.24, sheen=0.0,
        coarse=(12.0, 3.0, 0.10, 0.004),
        pebble=None,
        fine=(120.0, 2.0, 0.14, 0.0018),
        color_scale=(7.0, 32.0), subsurface=0.0,
        ramp_positions=(0.34, 0.50, 0.66),
    )
    mats['stage'] = make_stage_material()
    return mats


# ---------------------------------------------------------------------------
# Body
# ---------------------------------------------------------------------------

def build_body(collection, material, root):
    n_z, n_phi = 168, 128
    ang = 2.0 * math.pi / n_phi
    verts, faces = [], []
    for i in range(n_z):
        t = i / (n_z - 1)
        z = lerp(BODY_ZMIN, BODY_ZMAX, t)
        rx, ry, xc, yc = body_eval(z)
        for j in range(n_phi):
            ph = ang * j
            # subtle hand-rolled asymmetry (never perfectly turned on a wheel)
            wob = (1.0 + 0.011 * math.sin(2.0 * ph + 0.6 + z * 1.0) +
                   0.007 * math.sin(3.0 * ph - 0.4 + z * 1.6) +
                   0.004 * math.sin(5.0 * ph + 1.7))
            # superellipse: almost round, just a touch of hand-rolled squareness
            c, s_ = math.cos(ph), math.sin(ph)
            e = 2.0 / 2.02
            sx = math.copysign(abs(c) ** e, c)
            sy = math.copysign(abs(s_) ** e, s_)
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

    obj = cs.mesh_object('Squid_Body', verts, faces, collection, material)
    me = obj.data
    me.update()

    # Sculpt displacement: hand lumps, a soft neck/collar crease, thumb dents,
    # and little root swells where the 8 arms + 2 feeding tentacles tuck in.
    normals = [v.normal.copy() for v in me.vertices]
    arm_angles = [math.radians(t['theta']) for t in ARMS]
    tent_angles = [math.radians(t['theta']) for t in TENTACLES]
    dents = body_dents()
    new_co = []
    for v, nrm in zip(me.vertices, normals):
        p = v.co.copy()
        d = 0.015 * fbm((p.x, p.y, p.z), octaves=3, freq=1.55, offset=0.8)
        d += 0.0050 * fbm((p.x, p.y, p.z), octaves=2, freq=5.6, offset=17.0)
        # neck crease under the collar rim, slightly asymmetric
        fold = gauss(p.z, 1.132, 0.034)
        d -= 0.014 * fold
        d += 0.006 * fold * math.sin(3.0 * math.atan2(p.y, p.x) + 0.8)
        # thumb-press dents
        for c, depth, sigma in dents:
            dist2 = (p - c).length_squared
            if dist2 < (sigma * 3.4) ** 2:
                d -= depth * math.exp(-0.5 * dist2 / (sigma * sigma))
        # arm-root sockets around the lower head (z ~ 0.80)
        ang_v = math.atan2(p.y + 0.02, p.x)
        sv = 0.0
        if 0.60 < p.z < 1.04:
            for sa in arm_angles:
                dp = wrap_pi(ang_v - sa)
                sv += math.exp(-0.5 * (dp / 0.27) ** 2)
            d += 0.019 * min(1.0, sv) * gauss(p.z, 0.82, 0.12)
        # feeding-tentacle root sockets (ventrolateral, a little lower)
        st = 0.0
        if 0.62 < p.z < 0.90:
            for sa in tent_angles:
                dp = wrap_pi(ang_v - sa)
                st += math.exp(-0.5 * (dp / 0.22) ** 2)
            d += 0.013 * min(1.0, st) * gauss(p.z, 0.75, 0.09)
        q = p + nrm * d
        new_co.append(q)
    for v, q in zip(me.vertices, new_co):
        v.co = q
    me.update()
    obj.parent = root
    obj['part'] = 'body'
    return obj


# ---------------------------------------------------------------------------
# Squid-specific clay parts: fins, collar, funnel / siphon, beak
# ---------------------------------------------------------------------------

def _chain_frame(chain, w0):
    """Tangents + parallel-transported (width, normal) frame along a chain."""
    n = len(chain)
    tangents = []
    for i in range(n):
        if i == 0:
            t = chain[1] - chain[0]
        elif i == n - 1:
            t = chain[-1] - chain[-2]
        else:
            t = chain[i + 1] - chain[i - 1]
        tangents.append(t.normalized())
    Ws, Ns = [], []
    w = Vector(w0)
    w = (w - tangents[0] * w.dot(tangents[0]))
    if w.length < 1e-5:
        w = Vector((1.0, 0.0, 0.0))
    Ws.append(w.normalized())
    Ns.append(tangents[0].cross(Ws[0]).normalized())
    for i in range(1, n):
        q = tangents[i - 1].rotation_difference(tangents[i])
        w = q @ Ws[i - 1]
        w = (w - tangents[i] * w.dot(tangents[i])).normalized()
        Ws.append(w)
        Ns.append(tangents[i].cross(w).normalized())
    return tangents, Ws, Ns


def _chain_s(chain):
    lens = [0.0]
    for i in range(1, len(chain)):
        lens.append(lens[-1] + (chain[i] - chain[i - 1]).length)
    total = lens[-1] if lens[-1] > 1e-9 else 1.0
    return [l / total for l in lens], total


def _sweep_tube(name, spine_pts, wa_keys, wb_keys, collection, material, root,
                n_per_seg=8, n_sides=24, w0=(0.0, 1.0, 0.0), phase=0.0,
                mod=0.022, n_ref_keys=None, cap_ext=(0.55, 0.55)):
    """Closed hand-rolled clay tube swept along spine_pts.

    wa_keys / wb_keys: [(t, half_extent), ...] along the spine (t in 0..1).
    """
    ctrl = [Vector(p) for p in spine_pts]
    chain = catmull_chain(ctrl, n_per_seg)
    ss, total = _chain_s(chain)
    # t parameter is the control-polygon arc fraction (matches wa/wb keys)
    ctrl_ss, _ = _chain_s(ctrl)
    def prof(keys, s):
        # map chain s onto the control points' arc fraction
        n = len(ctrl)
        lo, hi = 0, n - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ctrl_ss[mid] <= s:
                lo = mid
            else:
                hi = mid
        f = 0.0 if ctrl_ss[hi] == ctrl_ss[lo] else (s - ctrl_ss[lo]) / (ctrl_ss[hi] - ctrl_ss[lo])
        t = (lo + f) / (n - 1)
        return hermite_keys(keys, t, monotone=False)[0]
    tangents, Ws, Ns = _chain_frame(chain, w0)
    n = len(chain)
    va = [max(0.004, prof(wa_keys, s)) for s in ss]
    vb = [max(0.004, prof(wb_keys, s)) for s in ss]
    verts, faces = [], []
    for i in range(n):
        for j in range(n_sides):
            a = 2.0 * math.pi * j / n_sides
            m = 1.0 + mod * math.sin(2.0 * a + phase + ss[i] * 3.4) + mod * 0.55 * math.sin(3.0 * a - phase * 0.7 + ss[i] * 5.1)
            p = chain[i] + Ws[i] * (math.cos(a) * va[i] * m) + Ns[i] * (math.sin(a) * vb[i] * m)
            verts.append(tuple(p))
    for i in range(n - 1):
        for j in range(n_sides):
            jn = (j + 1) % n_sides
            faces.append((i * n_sides + j, i * n_sides + jn,
                          (i + 1) * n_sides + jn, (i + 1) * n_sides + j))
    # end caps (rounded centres slightly beyond the ends)
    c0 = len(verts)
    verts.append(tuple(chain[0] - tangents[0] * (va[0] * cap_ext[0])))
    for j in range(n_sides):
        faces.append((c0, (j + 1) % n_sides, j))
    c1 = len(verts)
    verts.append(tuple(chain[-1] + tangents[-1] * (vb[-1] * cap_ext[1])))
    bse = (n - 1) * n_sides
    for j in range(n_sides):
        faces.append((c1, bse + j, bse + (j + 1) % n_sides))
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(material)
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    collection.objects.link(obj)
    obj['part'] = 'body_part'
    # recalc outward normals
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    if root is not None:
        obj.parent = root
    return obj, {'chain': chain, 'ss': ss, 'total': total, 'tangents': tangents,
                 'Ws': Ws, 'Ns': Ns, 'va': va, 'vb': vb}


def build_fin(side, collection, material, root, body):
    """Paired soft clay fin at the posterior mantle apex (squid tail fin)."""
    sgn = 1.0 if side == 'L' else -1.0
    spine = [
        (sgn * 0.140, 0.035, 2.900),
        (sgn * 0.300, 0.060, 3.000),
        (sgn * 0.500, 0.100, 3.030),
        (sgn * 0.700, 0.155, 2.980),
        (sgn * 0.880, 0.220, 2.860),
        (sgn * 1.020, 0.280, 2.700),
        (sgn * 1.100, 0.320, 2.520),
    ]
    widths = [(0.00, 0.085), (0.14, 0.175), (0.32, 0.230), (0.52, 0.225),
              (0.72, 0.182), (0.88, 0.108), (1.00, 0.028)]
    thicks = [(0.00, 0.052), (0.14, 0.068), (0.32, 0.072), (0.52, 0.067),
              (0.72, 0.057), (0.88, 0.042), (1.00, 0.018)]
    obj, _ = _sweep_tube(f'Squid_Fin_{side}', spine, widths, thicks,
                         collection, material, root, n_per_seg=10, n_sides=28,
                         w0=(0.0, 0.0, 1.0), phase=(0.4 if side == 'L' else 2.1),
                         mod=0.020)
    obj.location = (0.0, 0.0, 0.0)
    obj.parent = body
    obj['part'] = 'fin'
    obj['side'] = side
    return obj


def build_collar(collection, material, root, body):
    """Rolled clay rim around the neck = the mantle opening (squid collar)."""
    n_major, n_minor = 76, 16
    zc = 1.142
    rx, ry, xc, yc = 0.366, 0.348, 0.0, 0.008
    r_rad, r_vert = 0.043, 0.050
    verts, faces = [], []
    for i in range(n_major):
        ph = 2.0 * math.pi * i / n_major
        c, s_ = math.cos(ph), math.sin(ph)
        z = zc + 0.006 * math.sin(2.0 * ph + 0.5) + 0.004 * math.sin(3.0 * ph + 1.1)
        wob = 1.0 + 0.012 * math.sin(3.0 * ph + 0.8) + 0.007 * math.sin(5.0 * ph + 2.0)
        cx = xc + rx * c * wob
        cy = yc + ry * s_ * wob
        # outward radial dir of the ellipse
        nrm = Vector((c / rx, s_ / ry, 0.0)).normalized()
        for j in range(n_minor):
            ps = 2.0 * math.pi * j / n_minor
            p = Vector((cx, cy, z)) + nrm * (math.cos(ps) * r_rad * (1.0 + 0.03 * math.sin(3.0 * ps + ph * 2.0))) + Vector((0.0, 0.0, math.sin(ps) * r_vert))
            verts.append(tuple(p))
    for i in range(n_major):
        inext = (i + 1) % n_major
        for j in range(n_minor):
            jn = (j + 1) % n_minor
            faces.append((i * n_minor + j, inext * n_minor + j,
                          inext * n_minor + jn, i * n_minor + jn))
    me = bpy.data.meshes.new('Squid_Collar_mesh')
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(material)
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new('Squid_Collar', me)
    collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    obj.parent = body
    obj['part'] = 'collar'
    return obj


def build_funnel(collection, mats, root, body):
    """Ventral funnel / siphon: muscular clay spout + dark recessed opening."""
    spine = [
        (0.0, -0.300, 1.080),
        (0.0, -0.385, 1.072),
        (0.0, -0.470, 1.060),
        (0.0, -0.555, 1.044),
        (0.0, -0.625, 1.028),
        (0.0, -0.672, 1.016),
    ]
    wa = [(0.0, 0.062), (0.20, 0.068), (0.50, 0.058), (0.75, 0.056),
          (0.90, 0.068), (1.00, 0.086)]
    wb = [(0.0, 0.068), (0.20, 0.072), (0.50, 0.062), (0.75, 0.060),
          (0.90, 0.072), (1.00, 0.090)]
    tube, info = _sweep_tube('Squid_Funnel', spine, wa, wb, collection,
                             mats['fin'], root, n_per_seg=8, n_sides=28,
                             w0=(1.0, 0.0, 0.0), phase=1.3, mod=0.016,
                             cap_ext=(0.45, 0.02))
    tube.location = (0.0, 0.0, 0.0)
    tube.parent = body
    tube['part'] = 'funnel'
    # dark opening patch seated at the flared distal tip
    P = info['chain'][-1]
    T = info['tangents'][-1]
    W = info['Ws'][-1]
    N = info['Ns'][-1]
    ru, rv = 0.054, 0.057
    n_r, n_th = 6, 28
    verts, faces = [], []
    out = T
    verts.append(tuple(P + out * 0.010))
    for i in range(1, n_r + 1):
        r = i / n_r
        h = 0.010 - 0.020 * (r ** 2)
        for j in range(n_th):
            th = 2.0 * math.pi * j / n_th
            p = P + out * h + W * (math.cos(th) * ru * r) + N * (math.sin(th) * rv * r)
            verts.append(tuple(p))
    back_c = len(verts)
    verts.append(tuple(P - out * 0.016))
    for j in range(n_th):
        faces.append((0, 1 + j, 1 + (j + 1) % n_th))
    for i in range(n_r - 1):
        a0 = 1 + i * n_th
        b0 = 1 + (i + 1) * n_th
        for j in range(n_th):
            jn = (j + 1) % n_th
            faces.append((a0 + j, b0 + j, b0 + jn, a0 + jn))
    last = 1 + (n_r - 1) * n_th
    for j in range(n_th):
        faces.append((back_c, last + (j + 1) % n_th, last + j))
    me = bpy.data.meshes.new('Squid_FunnelOpening_mesh')
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(mats['funnel_inner'])
    for poly in me.polygons:
        poly.use_smooth = True
    opening = bpy.data.objects.new('Squid_FunnelOpening', me)
    collection.objects.link(opening)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    opening.parent = body
    opening['part'] = 'funnel_opening'
    return tube, opening


def _build_mandible(name, centers, hw_keys, hd_keys, collection, material, root, body, n_sub=8, n_sides=20):
    ctrl = [Vector(p) for p in centers]
    chain = catmull_chain(ctrl, n_sub)
    ss, _ = _chain_s(chain)
    ctrl_ss, _ = _chain_s(ctrl)
    def prof(keys, s):
        n = len(ctrl)
        lo, hi = 0, n - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ctrl_ss[mid] <= s:
                lo = mid
            else:
                hi = mid
        f = 0.0 if ctrl_ss[hi] == ctrl_ss[lo] else (s - ctrl_ss[lo]) / (ctrl_ss[hi] - ctrl_ss[lo])
        return hermite_keys(keys, (lo + f) / (n - 1), monotone=False)[0]
    n = len(chain)
    verts, faces = [], []
    for i in range(n):
        hw = max(0.003, prof(hw_keys, ss[i]))
        hd = max(0.003, prof(hd_keys, ss[i]))
        for j in range(n_sides):
            a = 2.0 * math.pi * j / n_sides
            p = chain[i] + Vector((math.cos(a) * hw, math.sin(a) * hd, 0.0))
            verts.append(tuple(p))
    for i in range(n - 1):
        for j in range(n_sides):
            jn = (j + 1) % n_sides
            faces.append((i * n_sides + j, i * n_sides + jn,
                          (i + 1) * n_sides + jn, (i + 1) * n_sides + j))
    c0 = len(verts)
    verts.append(tuple(chain[0] + Vector((0.0, 0.0, 0.004))))
    for j in range(n_sides):
        faces.append((c0, (j + 1) % n_sides, j))
    c1 = len(verts)
    verts.append(tuple(chain[-1] + Vector((0.0, 0.0, -0.004))))
    bse = (n - 1) * n_sides
    for j in range(n_sides):
        faces.append((c1, bse + j, bse + (j + 1) % n_sides))
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(material)
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    obj.parent = body
    obj['part'] = 'beak'
    return obj


def build_beak(collection, material, root, body):
    """Tiny chitin parrot-beak under the arm crown (upper + lower mandible)."""
    up_c = [(0.0, -0.385, 0.752), (0.0, -0.410, 0.735), (0.0, -0.436, 0.714),
            (0.0, -0.460, 0.692), (0.0, -0.478, 0.674), (0.0, -0.488, 0.660)]
    up_w = [(0.0, 0.076), (0.3, 0.066), (0.55, 0.052), (0.78, 0.034), (1.0, 0.008)]
    up_d = [(0.0, 0.034), (0.3, 0.036), (0.55, 0.033), (0.78, 0.024), (1.0, 0.006)]
    lo_c = [(0.0, -0.383, 0.688), (0.0, -0.404, 0.699), (0.0, -0.425, 0.708),
            (0.0, -0.444, 0.715), (0.0, -0.460, 0.721), (0.0, -0.466, 0.724)]
    lo_w = [(0.0, 0.056), (0.3, 0.048), (0.55, 0.038), (0.78, 0.024), (1.0, 0.006)]
    lo_d = [(0.0, 0.026), (0.3, 0.028), (0.55, 0.025), (0.78, 0.017), (1.0, 0.004)]
    up = _build_mandible('Squid_Beak_Upper', up_c, up_w, up_d, collection, material, root, body)
    lo = _build_mandible('Squid_Beak_Lower', lo_c, lo_w, lo_d, collection, material, root, body, n_sub=6)
    return up, lo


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
    a, b = 0.150, 0.188
    thickness, rim, back = 0.062, 0.006, 0.040
    lens = EyeLens(cx, cz, a, b, thickness, rim)
    eye = build_body_lens(f'Squid_Eye_{side}', cx, cz, a, b, thickness, rim, back,
                          collection, materials['eye'], center_fn=body_front_surface,
                          power=0.62, n_r=18, n_theta=64)
    eye.parent = root
    eye['part'] = 'eye'

    # Catchlights: pressed warm-white clay dots on the eye dome.  Both eyes get
    # their main glint toward the viewer's upper-left, so the light reads as one key.
    glint_specs = [
        (-0.043, 0.064, 0.036, 0.047, 26.0),
        (0.052, -0.052, 0.017, 0.020, -18.0),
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
        gobj = cs.mesh_object(f'Squid_Glint_{side}_{gi + 1}', gverts, gfaces,
                              collection, materials['glint'])
        gobj.parent = root
        gobj['part'] = 'eye_glint'
        glint_objs.append(gobj)
    return eye, glint_objs


def build_blush(cx, cz, side, collection, materials, root):
    obj = build_body_lens(f'Squid_Blush_{side}', cx, cz, 0.086, 0.052,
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
    """Swept clay appendage with suckers.

    `kind='arm'`: shorter, tapering arm with 2 staggered sucker rows for most
    of its underside and a single row near the tip.
    `kind='tentacle'`: long feeding tentacle -- slender round stalk with NO
    suckers, then a flattened lanceolate club bearing 4 rows of small suckers.
    """
    kind = spec.get('kind', 'arm')
    n_per_seg = 20
    # 1) control polygon -> smooth centreline via Catmull-Rom
    if spec.get('points') is not None:
        pts = [tuple(p) for p in spec['points']]
    else:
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

    # cross-section axis ratios (underside D, lateral S); the feeding-tentacle
    # club flattens and widens toward its distal end
    club_start = spec.get('club_start', 0.76)

    def ratios(sv):
        if kind == 'tentacle':
            b = smoothstep(club_start - 0.05, club_start + 0.03, sv)
            return (lerp(spec.get('rd_stalk', 0.92), spec.get('rd_club', 0.66), b),
                    lerp(spec.get('rw_stalk', 1.04), spec.get('rw_club', 1.22), b))
        return spec.get('rd', 0.935), spec.get('rw', 1.055)

    # 3) radii from the taper / club profile, with gentle hand-rolled variation
    rad_keys = spec.get('rad_keys', RAD_KEYS)
    radii = []
    for i, s_ in enumerate(ss):
        r = hermite_keys(rad_keys, s_, monotone=(kind != 'tentacle'))[0]
        r = max(0.014, r) * spec['scale']
        var = 1.0 + 0.020 * math.sin(s_ * 17.0 + spec['seed'] * 2.1) + 0.010 * math.sin(s_ * 41.0 + 1.3)
        radii.append(r * var)

    # 4) whisper of lateral hand wobble (zero at root and tip)
    centers = []
    for i, p in enumerate(chain):
        s_ = ss[i]
        fade = math.sin(math.pi * s_) ** 1.4
        wob_amp = 0.024 if kind == 'arm' else 0.016
        wob = Vector((fbm((s_ * 3.2, 0.3, spec['seed']), 2, 1.0) * wob_amp,
                      fbm((s_ * 3.2, 5.1, spec['seed'] + 2.0), 2, 1.0) * wob_amp,
                      0.0)) * fade
        centers.append(p + wob)

    # 5) keep every grounded section resting on z=0 without sinking
    for i in range(n):
        floor = radii[i] * ratios(ss[i])[0] + 0.010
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

    # 6b) optional gentle roll of the sucker side along the arm / club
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
        s_ = ss[i]
        mod = 1.0
        mod += 0.024 * math.sin(2.0 * a + phase * 1.3 + s_ * 4.6)
        mod += 0.018 * math.sin(3.0 * a - 0.6 + phase + s_ * 7.0)
        # soft skin papillae: only on the upper half (cos a < 0 means away from underside D)
        top = max(0.0, -math.cos(a)) ** 1.6
        if top > 0.0:
            pv = fbm((s_ * 17.0 + phase, 2.4 * math.cos(a) + 3.0 * math.sin(a),
                      phase * 0.7 + 1.3 * math.sin(a * 2.0)), octaves=2, freq=1.0, offset=4.0)
            mod += (0.060 if kind == 'arm' else 0.040) * top * max(0.0, pv + 0.15)
        return mod

    def section_point(i, a):
        r = radii[i]
        rd_k, rw_k = ratios(ss[i])
        rd = r * rd_k
        rw = r * rw_k
        m = section_mod(i, a)
        D = Ds[i]
        S = tangents[i].cross(D).normalized()
        c, s_ = math.cos(a), math.sin(a)
        return centers[i] + D * (c * rd * m) + S * (s_ * rw * m)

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
    # base cap (hidden inside the head)
    rd0, rw0 = ratios(0.0)
    cb = len(verts)
    verts.append(tuple(centers[0] - tangents[0] * radii[0] * rd0 * 0.30))
    for j in range(n_sides):
        faces.append((cb, (j + 1) % n_sides, j))
        fmat.append(0)
    # rounded tip cap
    rd1, rw1 = ratios(1.0)
    ct = len(verts)
    verts.append(tuple(centers[-1] + tangents[-1] * radii[-1] * max(rd1, 0.9) * 0.95))
    base = (n - 1) * n_sides
    for j in range(n_sides):
        faces.append((ct, base + j, base + (j + 1) % n_sides))
        fmat.append(0)

    # 7) Suckers
    def frame_at(sv):
        sv = clamp(sv, 0.0, 1.0)
        lo, hi = 0, n - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ss[mid] <= sv:
                lo = mid
            else:
                hi = mid
        f = 0.0 if ss[hi] == ss[lo] else (sv - ss[lo]) / (ss[hi] - ss[lo])
        P = centers[lo].lerp(centers[hi], f)
        T = tangents[lo].lerp(tangents[hi], f).normalized()
        D = Ds[lo].lerp(Ds[hi], f)
        D = (D - T * D.dot(T)).normalized()
        r = lerp(radii[lo], radii[hi], f)
        return P, T, D, r

    sucker_count = 0
    # Optional fixed arc-length normaliser: lets alternative poses of the same
    # appendage keep an identical sucker grid / vertex count (used by shape keys).
    arc_total = norm_total if norm_total else total

    def place_sucker(sv, phi, R) -> None:
        nonlocal sucker_count
        P, T, D, r = frame_at(sv)
        S = T.cross(D).normalized()
        c, sn = math.cos(phi), math.sin(phi)
        # direction around the elliptical section; phi=0 is the underside
        U = (D * c + S * sn).normalized()
        rd_k, rw_k = ratios(sv)
        r_surf = r * math.sqrt((rd_k * c) ** 2 + (rw_k * sn) ** 2)
        # average the local rope modulation so the cup skirt is fully seated
        a_sec = phi if phi >= 0 else phi + 2.0 * math.pi
        r_surf *= section_mod_for_frame(sv, a_sec, phase)
        N = (D * (c / rd_k) + S * (sn / rw_k))
        N = (N - T * N.dot(T)).normalized()
        Q = P + U * r_surf
        # local frame: x along arm, y across, z outward
        ex = (T - N * T.dot(N)).normalized()
        ey = N.cross(ex).normalized()
        Rj = R * (0.96 + 0.08 * fbm((sv * 31.0 + phase, 2.1, 0.7), 2, 1.0))
        sv_, sf = build_sucker_local(Rj, n_seg=12, phase=phase * 0.37 + sv * 9.0)
        base_idx = len(verts)
        for lx, ly, lz in sv_:
            p = Q + ex * lx + ey * ly + N * lz
            verts.append(tuple(p))
        for f in sf:
            faces.append(tuple(base_idx + k for k in f))
            fmat.append(1)
        sucker_count += 1

    # helper matching the tube's section modulation at an arbitrary s
    def section_mod_for_frame(sv, a, ph):
        mod = 1.0
        mod += 0.024 * math.sin(2.0 * a + ph * 1.3 + sv * 4.6)
        mod += 0.018 * math.sin(3.0 * a - 0.6 + ph + sv * 7.0)
        top = max(0.0, -math.cos(a)) ** 1.6
        if top > 0.0:
            pv = fbm((sv * 17.0 + ph, 2.4 * math.cos(a) + 3.0 * math.sin(a),
                      ph * 0.7 + 1.3 * math.sin(a * 2.0)), octaves=2, freq=1.0, offset=4.0)
            mod += (0.060 if kind == 'arm' else 0.040) * top * max(0.0, pv + 0.15)
        return mod

    sucker_scale = spec.get('sucker_scale', 0.445)
    sucker_min = spec.get('sucker_min', 0.0100)
    sucker_max = spec.get('sucker_max', 0.086)

    def sucker_R(sv, r):
        return clamp(sucker_scale * r, sucker_min, sucker_max)

    # Optional shared sucker plan: when rebuilding the same appendage in other
    # poses the caller passes the same list so every pose gets an identical
    # sucker grid (s, phi, R) and therefore an identical vertex count.
    if sucker_plan is None:
        sucker_plan = []
    if not sucker_plan:
        layout = spec.get('sucker_layout', 'arm')
        if layout == 'club':
            # four rows of small suckers on the flattened club only
            cs0 = spec.get('club_start', 0.76)
            rows = spec.get('club_rows', (-0.58, -0.19, 0.19, 0.58))
            for ri, phi in enumerate(rows):
                s_ = cs0 + (0.012 if ri % 2 else 0.0)
                while s_ < 0.975:
                    _, _, _, r = frame_at(s_)
                    R = sucker_R(s_, r)
                    sucker_plan.append((s_, phi, R))
                    s_ += max(0.004, (1.95 * R) / arc_total)
        else:
            # arms: two staggered rows for most of the underside, then one row
            s_ = 0.135
            row = -1.0
            row_phi = math.radians(21.0)
            while s_ < 0.800:
                _, _, _, r = frame_at(s_)
                R = sucker_R(s_, r) * 0.97
                sucker_plan.append((s_, row * row_phi, R))
                s_ += (2.10 * R) / arc_total
                row = -row
            s_ = 0.835
            while s_ < 0.960:
                _, _, _, r = frame_at(s_)
                R = sucker_R(s_, r) * 0.93
                if R < sucker_min * 1.02:
                    break
                sucker_plan.append((s_, 0.0, R))
                s_ += (2.00 * R) / arc_total
    for s_pl, phi_pl, R_pl in sucker_plan:
        place_sucker(s_pl, phi_pl, R_pl)

    # 8) mesh + materials + normals
    a = Vector(pts[0])  # origin at the buried root control point
    me = bpy.data.meshes.new(f'Squid_Tentacle_{spec["label"]}_mesh')
    local_verts = [(v[0] - a.x, v[1] - a.y, v[2] - a.z) for v in verts]
    me.from_pydata(local_verts, [], faces)
    me.update()
    me.materials.append(materials['tentacle'])
    me.materials.append(materials['sucker'])
    for poly, mi in zip(me.polygons, fmat):
        poly.material_index = mi
        poly.use_smooth = True
    obj = bpy.data.objects.new(f'Squid_Tentacle_{spec["label"]}', me)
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
    obj['appendage_kind'] = kind
    obj['index'] = index
    obj['base_angle_deg'] = spec['theta']
    obj['arc_length'] = round(total, 4)
    obj['base_radius'] = round(radii[0], 4)
    obj['tip_radius'] = round(radii[-1], 4)
    obj['sucker_count'] = sucker_count
    if kind == 'tentacle':
        obj['sucker_layout'] = '4 rows on tentacular club only (smooth stalk)'
        obj['club_start'] = round(club_start, 3)
    else:
        obj['sucker_layout'] = '2 staggered rows -> 1 row at tip, underside'
    return obj, total, sucker_count


# ---------------------------------------------------------------------------
# Character assembly
# ---------------------------------------------------------------------------

def build_character(scene):
    root_coll = cs.new_collection('char_squid', scene)
    root = bpy.data.objects.new('Squid_Root', None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.6
    root_coll.objects.link(root)
    root['character'] = 'Coda the clay squid'
    root['species'] = 'squid (Decabranchia: 8 arms + 2 feeding tentacles = 10 appendages)'
    root['style'] = 'cute hand-sculpted butter-yellow clay, piano-ready'
    root['appendages'] = 10
    root['arms'] = 8
    root['feeding_tentacles'] = 2
    root['appendage_layout'] = 'each appendage is a separate mesh with its own origin; 01-08 arms, 09-10 feeding tentacles'
    root['sucker_layout'] = 'arms: 2 staggered rows -> 1 row at tip; feeding tentacles: 4 rows on tentacular clubs only'
    root['squid_parts'] = 'head, collar, mantle, paired fins, ventral funnel/siphon, chitin beak, chromatophores'
    root['units'] = 'Blender units (1 BU = 10 cm)'

    mats = make_materials()
    body = build_body(root_coll, mats['body'], root)
    objects = {'body': body}
    glints = []

    eye_specs = {'R': (-0.242, 0.955), 'L': (0.242, 0.955)}  # L = character's left (+X)
    for side, (cx, cz) in eye_specs.items():
        eye, gs = build_eye(cx, cz, side, root_coll, mats, root)
        objects[f'eye_{side}'] = eye
        glints.extend(gs)
    objects['glints'] = glints
    objects['blush_L'] = build_blush(0.352, 0.905, 'L', root_coll, mats, root)
    objects['blush_R'] = build_blush(-0.352, 0.905, 'R', root_coll, mats, root)

    # squid-specific anatomy, all riding on the body object (so when the body
    # sways in the piano demo the fins, collar, funnel and beak follow)
    objects['fin_L'] = build_fin('L', root_coll, mats['fin'], root, body)
    objects['fin_R'] = build_fin('R', root_coll, mats['fin'], root, body)
    objects['collar'] = build_collar(root_coll, mats['fin'], root, body)
    objects['funnel'], objects['funnel_opening'] = build_funnel(root_coll, mats, root, body)
    objects['beak_upper'], objects['beak_lower'] = build_beak(root_coll, mats['beak'], root, body)

    # 10 appendages in anatomy order: 8 shorter arms (01-08), then the 2 long
    # feeding tentacles with 4-row clubs (09-10)
    tentacles, arc_lens, sucker_counts = [], [], []
    for idx, spec in enumerate(APPENDAGES, start=1):
        ob, total, sc = build_tentacle(spec, idx, root_coll, mats, root)
        tentacles.append(ob)
        arc_lens.append(total)
        sucker_counts.append(sc)
    objects['tentacles'] = tentacles
    objects['arms'] = tentacles[:len(ARMS)]
    objects['feeding_tentacles'] = tentacles[len(ARMS):]
    objects['root'] = root
    objects['materials'] = mats

    # everything that is not already parented (body parts are children of body)
    for ob in root_coll.all_objects:
        if ob.type != 'MESH' or ob.parent is not None:
            continue
        if ob is body or ob in tentacles or ob in glints \
                or ob in (objects['blush_L'], objects['blush_R']) \
                or ob in (objects['eye_L'], objects['eye_R']):
            ob.parent = root
    print(f'[squid] appendages: {len(tentacles)} (8 arms + 2 feeding tentacles), arc lengths '
          f'{["%.2f" % v for v in arc_lens]}, suckers {sucker_counts} '
          f'(total {sum(sucker_counts)})')
    arm_sc = sucker_counts[:len(ARMS)]
    ten_sc = sucker_counts[len(ARMS):]
    print(f'[squid] arm suckers {sum(arm_sc)}, club suckers {sum(ten_sc)}')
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
        'Light_Key', (-5.0, -6.6, 7.6), (0.05, -0.25, 1.55), coll,
        energy=1550.0, color=(1.0, 0.92, 0.82), size=5.0)
    lights['fill'] = cs.add_area_light(
        'Light_Fill', (6.4, -4.4, 4.1), (0.25, -0.20, 1.55), coll,
        energy=430.0, color=(0.70, 0.84, 1.0), size=6.0)
    lights['rim'] = cs.add_area_light(
        'Light_Rim', (2.6, 6.0, 6.8), (0.0, 0.10, 1.80), coll,
        energy=1550.0, color=(1.0, 0.83, 0.64), size=4.2)
    lights['rim2'] = cs.add_area_light(
        'Light_RimLeft', (-5.4, 4.4, 4.8), (-0.15, 0.10, 1.65), coll,
        energy=640.0, color=(0.72, 0.85, 1.0), size=4.0)
    lights['top'] = cs.add_area_light(
        'Light_TopSoft', (-0.5, -1.4, 8.8), (0.0, -0.20, 1.65), coll,
        energy=320.0, color=(1.0, 0.95, 0.88), size=5.8)

    cams = {}
    cams['hero'] = cs.make_camera(
        'Cam_Hero', (4.55, -9.00, 3.50), (0.00, -0.12, 1.63), coll,
        lens=58.0, fstop=8.0)
    # Turnaround cameras: slightly elevated so the seamless floor fills the
    # lower frame in orthographic projection (no black band under the horizon).
    cams['front'] = cs.make_camera(
        'Cam_Front', (0.0, -7.4, 2.95), (0.0, 0.0, 1.66), coll,
        ortho=True, ortho_scale=5.7)
    cams['side'] = cs.make_camera(
        'Cam_Side', (7.4, 0.0, 2.95), (0.0, 0.0, 1.66), coll,
        ortho=True, ortho_scale=5.7)
    cams['back'] = cs.make_camera(
        'Cam_Back', (0.0, 7.4, 2.95), (0.0, 0.0, 1.66), coll,
        ortho=True, ortho_scale=5.7)
    cams['top'] = cs.make_camera(
        'Cam_Top', (0.0, 0.0, 10.0), (0.0, 0.0, 0.0), coll,
        ortho=True, ortho_scale=5.6)
    cams['top'].rotation_euler = (0.0, 0.0, 0.0)
    # traditional 3/4 turnaround view, hide in final .blend (kept for sheets)
    cams['threequarter'] = cs.make_camera(
        'Cam_ThreeQuarter', (6.2, -9.3, 4.15), (0.02, -0.05, 1.74), coll,
        ortho=True, ortho_scale=5.7)
    # detail view: head + face + front arms + the rolled-up sucker "piano hand"
    cams['closeup'] = cs.make_camera(
        'Cam_TentacleCloseup', (4.80, -4.65, 1.90), (0.60, -0.78, 0.96), coll,
        lens=70.0, fstop=7.1)
    # macro on a feeding-tentacle club: flattened paddle + four rows of cups
    cams['suckers'] = cs.make_camera(
        'Cam_SuckersMacro', (3.95, -3.10, 1.66), (2.02, -0.56, 1.12), coll,
        lens=82.0, fstop=7.1)
    # face / eyes / collar / beak closeup
    cams['face'] = cs.make_camera(
        'Cam_Face', (1.50, -4.65, 1.72), (0.0, -0.42, 0.96), coll,
        lens=84.0, fstop=8.0)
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
    scene.name = 'Squid_Studio'

    coll, root, objects = build_character(scene)
    cams, lights = build_studio(scene, objects['materials'])
    cs.setup_render(scene, samples=144, res=(1500, 1200), exposure=0.42,
                    look='None')
    try:
        scene.view_settings.view_transform = 'Khronos PBR Neutral'
    except Exception:
        pass

    scene['character'] = 'Coda the clay squid'
    scene['project'] = 'clay-snails'
    scene['species'] = 'squid (8 arms + 2 feeding tentacles = 10 appendages)'
    scene['notes'] = ('Cute hand-sculpted butter-yellow clay squid: head with large eyes + chitin beak, '
                      'collar rim, ventral funnel/siphon, long muscular mantle with paired fins, '
                      '8 sucker-row arms and 2 feeding tentacles with 4-row clubs, chromatophore dots.')
    # copyright / IP metadata (same convention as the other clay-snails models)
    cn.stamp_scene(scene, asset_id='Squid')
    cn.stamp_root(root, asset_id='Squid')
    cn.stamp_collection(coll, 'Squid')
    # metadata on the object and materials
    for m in objects['materials'].values():
        if m.name.startswith('Clay_'):
            m['finish'] = 'hand-worked matte polymer clay'

    bpy.context.view_layer.update()
    meshes = [o for o in coll.all_objects if o.type == 'MESH']
    print(f'[squid] built in {time.time() - t0:.1f}s: {len(meshes)} meshes, '
          f'{sum(len(o.data.vertices) for o in meshes)} verts, '
          f'{sum(len(o.data.polygons) for o in meshes)} faces')
    zs = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    print('[squid] bounds x[%.2f, %.2f] y[%.2f, %.2f] z[%.2f, %.2f]' % (
        min(v.x for v in zs), max(v.x for v in zs),
        min(v.y for v in zs), max(v.y for v in zs),
        min(v.z for v in zs), max(v.z for v in zs)))

    if opts['save']:
        blend_path = opts['out'] or os.path.join(ROOT, 'Squid.blend')
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f'[squid] saved {blend_path}')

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
        path = os.path.join(renders, f'{prefix}squid_{view}.png')
        cs.render_view(scene, cams[cam_key], path, res=res, samples=samples)
        print(f'[squid] rendered {view} -> {path}')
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
        bpy.ops.wm.save_as_mainfile(filepath=opts['out'] or os.path.join(ROOT, 'Squid.blend'))


if __name__ == '__main__':
    main()
