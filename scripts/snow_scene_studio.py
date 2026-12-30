"""Simple hand-sculpted winter set for the Snowman wind tests (set_snow_scene).

A soft snow blanket over an icy-blue cyclorama, a handful of clay snow drifts and
five stylised clay spruce trees with thick snow caps -- enough scenery to sell a
snowy breeze without competing with the snowman and his scarf.

Built by scripts/build_assets.py as a normal reusable 'set' asset:

  * `Snow_Cyclorama`   icy-blue cove backdrop / sky
  * `Snow_Ground`      gentle snow-blanket heightfield (flat around the actors)
  * `Snow_Drift_*`     soft half-buried snow mounds in the mid/foreground
  * `Tree_01..05_*`    clay spruce trees: trunk + four green tiers + snow caps

The falling snow itself is animated per shot by scripts/snow_fx.py.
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
import copyright_notice as cn


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def make_snow_scene_materials():
    return {
        'snow': cs.make_clay_material(
            'Set_Snow_Blanket', base_hex='#F0F5FA', dark_hex='#C2D5E6',
            light_hex='#FFFFFF', roughness=0.90, spec=0.20, sheen=0.16,
            coarse_bump=(3.6, 5.0, 0.48, 0.030),
            fine_bump=(140.0, 3.0, 0.42, 0.008),
            color_noise_scale=1.6, fine_color_scale=26.0,
            ramp_positions=(0.28, 0.50, 0.72), seed_offset=601.0),
        'backdrop': cs.make_clay_material(
            'Set_Snow_Cyclorama', base_hex='#BCD5E8', dark_hex='#93B2CE',
            light_hex='#E0EEF8', roughness=0.86, spec=0.16, sheen=0.10,
            coarse_bump=(2.4, 4.5, 0.25, 0.020),
            fine_bump=(100.0, 2.6, 0.22, 0.005),
            color_noise_scale=1.2, fine_color_scale=18.0,
            ramp_positions=(0.30, 0.50, 0.70), seed_offset=611.0),
        'spruce': cs.make_clay_material(
            'Set_Pine_Spruce', base_hex='#18413F', dark_hex='#0C282B',
            light_hex='#2A6259', roughness=0.88, spec=0.24, sheen=0.12,
            coarse_bump=(7.0, 5.2, 0.62, 0.024),
            fine_bump=(150.0, 3.0, 0.50, 0.006),
            color_noise_scale=3.6, fine_color_scale=30.0,
            ramp_positions=(0.32, 0.50, 0.68), seed_offset=621.0),
        'trunk': cs.make_clay_material(
            'Set_Pine_Trunk', base_hex='#5B4030', dark_hex='#3A261C',
            light_hex='#7D5B45', roughness=0.90, spec=0.20, sheen=0.10,
            coarse_bump=(7.0, 5.0, 0.55, 0.020),
            fine_bump=(140.0, 2.8, 0.45, 0.006),
            color_noise_scale=3.8, fine_color_scale=30.0,
            ramp_positions=(0.33, 0.50, 0.67), seed_offset=631.0),
    }


# ---------------------------------------------------------------------------
# Snow blanket heightfield
# ---------------------------------------------------------------------------

def _sstep(a, b, x):
    return cs.smoothstep(a, b, x)


def ground_height(x, y):
    """Gentle snow-blanket height: flat around the actors, rolling drifts outside."""
    ex = (x - 0.55) / 4.3
    ey = (y + 0.10) / 2.5
    d = math.hypot(ex, ey)
    blend = _sstep(0.80, 1.38, d)
    n1 = cs.fbm((x * 0.34, y * 0.34, 0.0), octaves=3, freq=1.0, gain=0.5, offset=3.1)
    n2 = cs.fbm((x * 0.95, y * 0.95, 4.0), octaves=2, freq=1.0, gain=0.5, offset=5.7)
    back = _sstep(2.3, 8.2, y)
    sides = _sstep(4.8, 9.8, abs(x - 0.4))
    h = 0.006 + blend * (0.085 + 0.20 * (0.5 + 0.5 * n1) + 0.14 * n2
                         + 0.26 * back * (0.6 + 0.4 * n1)
                         + 0.14 * sides * (0.5 + 0.5 * n2))
    fade = 1.0 - _sstep(8.9, 11.0, max(abs(x), abs(y)))
    return 0.004 + (h - 0.004) * fade


def _build_ground(name, coll, mat, n=121, extent=11.5):
    verts = []
    for j in range(n):
        y = -extent + 2.0 * extent * j / (n - 1)
        for i in range(n):
            x = -extent + 2.0 * extent * i / (n - 1)
            verts.append((x, y, ground_height(x, y)))
    faces = []
    for j in range(n - 1):
        for i in range(n - 1):
            a = j * n + i
            b = a + 1
            c = a + n + 1
            d = a + n
            faces.append((a, b, c, d))
    return cs.mesh_object(name, verts, faces, coll, mat)


# ---------------------------------------------------------------------------
# Snow drifts
# ---------------------------------------------------------------------------

def _build_drift(name, x, y, rx, ry, rz, rot_deg, seed, coll, mat):
    gz = ground_height(x, y)
    return cs.build_eye_ball(
        name, (x, y, gz + 0.010), (rx, ry, rz),
        (0.0, 0.0, math.radians(rot_deg)), coll, mat,
        segments=64, rings=32, seed=seed, noise_low=0.030, noise_fine=0.008, lump=0.055)


# ---------------------------------------------------------------------------
# Clay spruce trees
# ---------------------------------------------------------------------------

def _build_tier(name, cx, cy, z_top, z_skirt, R, seed, coll, mat,
                n_theta=44, n_rings=7, lobes=7, wave=0.10, droop=0.08,
                underside=0.10, phase=0.0):
    """One soft ruffled spruce tier: apex + skirt + tucked underside."""
    verts = []
    faces = []
    verts.append((cx + 0.01 * math.sin(seed * 1.3), cy + 0.01 * math.cos(seed * 1.7), z_top))
    ring_start = []

    def skirt_mod(th):
        return 1.0 + wave * (0.70 * math.sin(lobes * th + phase)
                             + 0.30 * math.sin(2.0 * lobes * th + 0.6 + phase * 1.4))

    def skirt_drop(th, t):
        return droop * (t ** 2.2) * (0.55 + 0.45 * math.sin(lobes * th + phase + 0.7))

    for k in range(1, n_rings + 1):
        t = k / n_rings
        ring_start.append(len(verts))
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            rr = R * (t ** 0.88) * skirt_mod(th)
            zc = z_top + (z_skirt - z_top) * (t ** 1.02) - skirt_drop(th, t)
            # tiny hand-pressed wobble around the cone
            rr *= 1.0 + 0.035 * math.sin(3.0 * th + seed + 4.0 * t)
            verts.append((cx + rr * math.cos(th), cy + rr * math.sin(th), zc))
    # underside rings curling up into the tier
    skirt_ring = ring_start[-1]
    under_starts = []
    for k in range(1, 3):
        s = 1.0 - 0.30 * k
        z_lift = underside * k / 3.0
        ring = len(verts)
        under_starts.append(ring)
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            rr = R * s * skirt_mod(th)
            zc = verts[skirt_ring + j][2] + z_lift
            verts.append((cx + rr * math.cos(th), cy + rr * math.sin(th), zc))
    # connect skirt -> under_1 -> under_2 -> bottom cap centre
    prev = skirt_ring
    for ring in under_starts:
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            faces.append((prev + j, prev + jn, ring + jn, ring + j))
        prev = ring
    cidx = len(verts)
    verts.append((cx, cy, z_skirt + underside + 0.03))
    for j in range(n_theta):
        jn = (j + 1) % n_theta
        faces.append((cidx, prev + jn, prev + j))
    # side rings
    first = ring_start[0]
    for j in range(n_theta):
        jn = (j + 1) % n_theta
        faces.append((0, first + j, first + jn))
    for k in range(n_rings - 1):
        a0 = ring_start[k]
        b0 = ring_start[k + 1]
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            faces.append((a0 + j, b0 + j, b0 + jn, a0 + jn))
    obj = cs.mesh_object(name, verts, faces, coll, mat)
    cs.add_surface_noise(obj, amp_low=0.014, freq_low=4.0, amp_fine=0.005,
                         freq_fine=11.0, seed=seed)
    return obj


def _build_pine(idx, x, y, H, seed, coll, mats):
    base_z = ground_height(x, y) - 0.06
    objs = []
    # trunk (tapered, slightly crooked)
    tx = x + 0.02 * H * math.sin(seed)
    ty = y + 0.02 * H * math.cos(seed * 1.3)
    trunk = cs.build_stalk(
        f'Tree_{idx:02d}_Trunk',
        [(tx, ty, base_z - 0.05, 0.070 * H),
         (tx + 0.008 * H, ty, base_z + 0.12 * H, 0.058 * H),
         (tx - 0.006 * H, ty + 0.006 * H, base_z + 0.33 * H, 0.040 * H)],
        coll, mats['trunk'], n_per_seg=7, n_sides=18, seed=seed + 1.0,
        wobble=0.045, noise_low=0.010, noise_fine=0.004)
    objs.append((trunk, 0))
    # (z_top frac, z_skirt frac, R frac) bottom -> top
    tiers = [(0.46, 0.150, 0.545), (0.64, 0.305, 0.448),
             (0.82, 0.480, 0.350), (0.995, 0.665, 0.252)]
    for ti, (zt, zs, rf) in enumerate(tiers):
        dx = 0.018 * H * math.sin(seed + ti * 1.9)
        dy = 0.018 * H * math.cos(seed * 1.2 + ti * 1.4)
        z_top = base_z + zt * H
        z_skirt = base_z + zs * H
        R = rf * H
        phase = seed * 0.7 + ti * 1.1
        tier = _build_tier(
            f'Tree_{idx:02d}_Tier_{ti}', tx + dx, ty + dy, z_top, z_skirt, R,
            seed + ti * 2.3, coll, mats['spruce'], n_theta=44, n_rings=7,
            lobes=7, wave=0.105, droop=0.045 * H * 0.55, underside=0.085,
            phase=phase)
        objs.append((tier, ti))
        # thick snow cap draped over the upper ~60% of the tier
        frac = 0.60
        zs_snow = z_top + (z_skirt - z_top) * frac
        R_snow = R * (frac ** 0.88) * 1.28 + 0.03 * H
        cap = _build_tier(
            f'Tree_{idx:02d}_Snow_{ti}', tx + dx, ty + dy, z_top + 0.050 * H,
            zs_snow + 0.015 * H, R_snow, seed + 11.0 + ti * 1.7, coll, mats['snow'],
            n_theta=44, n_rings=5, lobes=6, wave=0.115,
            droop=0.045 * H, underside=0.060, phase=phase + 0.6)
        objs.append((cap, 10 + ti))
    for obj, tag in objs:
        obj['tree'] = idx
        obj['layer'] = tag
    return objs


# ---------------------------------------------------------------------------
# Asset builder hook
# ---------------------------------------------------------------------------

TREES = [
    # (x, y, height, seed) -- a loose tree line well behind the actors, with sky gaps
    (-5.05, 6.30, 3.30, 701.0),
    (-2.65, 7.70, 2.65, 703.0),
    (1.95, 7.85, 3.05, 705.0),
    (5.05, 6.20, 3.45, 707.0),
]

DRIFTS = [
    # (x, y, rx, ry, rz, rot_deg, seed)
    (-4.05, -0.95, 1.55, 0.90, 0.32, 14.0, 651.0),
    (4.45, -1.55, 1.35, 0.85, 0.30, -18.0, 653.0),
    (-2.85, 2.35, 1.40, 0.82, 0.34, 8.0, 655.0),
    (4.15, 2.05, 1.20, 0.78, 0.30, -12.0, 657.0),
    (-5.55, 3.40, 1.30, 0.90, 0.32, 21.0, 661.0),
    (1.30, 5.15, 1.75, 0.95, 0.36, 4.0, 659.0),
]


def build_set_asset(cfg, scene, coll=None):
    if coll is None:
        coll = cs.new_collection(cfg['collection'], scene)
    mats = make_snow_scene_materials()
    cyc = cs.build_cyclorama(coll, mats['backdrop'], floor_r=14.0, cove_r=4.6, height=24.0)
    cyc.name = 'Snow_Cyclorama'
    _build_ground('Snow_Ground', coll, mats['snow'], n=121, extent=11.5)
    for i, (x, y, rx, ry, rz, rot, seed) in enumerate(DRIFTS, 1):
        _build_drift(f'Snow_Drift_{i:02d}', x, y, rx, ry, rz, rot, seed, coll, mats['snow'])
    for i, (x, y, H, seed) in enumerate(TREES, 1):
        _build_pine(i, x, y, H, seed, coll, mats)
    cn.stamp_collection(coll, cfg.get('id'))
    return {'collection': coll, 'root': None, 'armature': None}
