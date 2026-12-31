"""Piano-playing appendage poses and shape-key helpers for Coda the squid.

Coda has ten appendages: eight shorter arms (01-08) and two long feeding
tentacles with four-row clubs (09-10).  For the piano demo we keep the same
geometry recipe (`build_squid.build_tentacle`) and generate a library of
*absolute* poses per appendage:

  * four "hand" arms hover over / press individual keys (08 bass, 01 low
    chord, 02 high chord, 03 melody)
  * the other four arms (04-07) sway and wave expressively
  * the two long feeding tentacles (09-10) curl up beside the mantle like
    dancing streamers, adding the extra pair of squid appendages without
    touching the keyboard

Each appendage gets one Basis pose plus shape keys per alternative pose.
Relative shape keys are linear, so weighting a single key to 1.0 reproduces
that pose exactly, and cross-fading two keys with weights summing to 1.0
interpolates their vertex positions.
"""
import bpy
import math
import os
import sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import build_squid as bo
import piano_studio as ps

# ---------------------------------------------------------------------------
# Layout constants (kept in sync with build_squid_piano.py)
# ---------------------------------------------------------------------------

CODA_POS = (0.28, 0.68, 0.50)
WHITE_PRESS_TIP_Z = 0.832
BLACK_PRESS_TIP_Z = 0.886
HOVER_LIFT = 0.130

# which pitches each playing arm is responsible for (shape keys are only
# generated for these keys, which keeps the .blend light)
ARM_KEYS = {
    '08': ['C4', 'Cs4', 'D4', 'Ds4', 'E4', 'F4', 'Fs4', 'G4'],
    '01': ['Fs4', 'G4', 'Gs4', 'A4', 'As4', 'B4', 'C5', 'Cs5'],
    '02': ['C5', 'Cs5', 'D5', 'Ds5', 'E5', 'F5', 'Fs5'],
    '03': ['F5', 'Fs5', 'G5', 'Gs5', 'A5', 'As5', 'B5'],
}
PLAYING = ('01', '02', '03', '08')
SWAYING = ('04', '05', '06', '07')
FEEDING = ('09', '10')


def _norm_key(name):
    return name.replace('#', 's')


PRESS_ANGLE_WHITE = 0.10
PRESS_ANGLE_BLACK = 0.105


def key_world_target(name, pose='down'):
    """World-space tip target for a key, pressed down or hovering above it.

    When pressed, a key rotates about its hinge; the contact point at the
    front therefore drops by `d * sin(angle)`, and the fingertip follows it.
    """
    info = ps.note_key(_norm_key(name))
    white = info['kind'] == 'white'
    z = WHITE_PRESS_TIP_Z if white else BLACK_PRESS_TIP_Z
    if pose == 'up':
        z += HOVER_LIFT
    else:
        angle = PRESS_ANGLE_WHITE if white else PRESS_ANGLE_BLACK
        z -= abs(info['top_y'] - ps.HINGE_Y) * math.sin(angle)
    return Vector((info['x'], info['top_y'], z))


def _local(world, coda=CODA_POS):
    return Vector((world[0] - coda[0], world[1] - coda[1], world[2] - coda[2]))


# ---------------------------------------------------------------------------
# Playing-arm pose curves (local to Squid_Root)
# ---------------------------------------------------------------------------

def _lift_tail(pts, lift):
    """Add a fingertip lift to points 5..end (hovering above a key)."""
    if lift <= 0.0:
        return [Vector(p) for p in pts]
    w = [0.0, 0.0, 0.0, 0.0, 0.0, 0.22, 0.55, 0.88, 1.0, 1.0, 1.0, 0.96]
    out = []
    for i, p in enumerate(pts):
        q = Vector(p)
        q.z += lift * (w[i] if i < len(w) else 1.0)
        out.append(q)
    return out


def front_arm_points(arm, key, pose='down'):
    """Arm 01 / 02 (front pair): graceful arch over the lid down to a key."""
    base = {'01': (-0.142, -0.352, 0.80), '02': (0.142, -0.352, 0.80)}[arm]
    sx, sy, sz = base
    # x pivot where the arm crosses the lid, then the key target
    hx = sx + 0.16
    t = _local(key_world_target(key, pose))
    tx, ty, tz = t.x, t.y, t.z
    dx = tx - hx
    pts = [
        (sx, sy, 0.80),
        (sx + 0.02, sy - 0.06, 0.885),
        (sx + 0.05 + 0.04 * dx, -0.60, 0.995),
        (hx + 0.02 + 0.20 * dx, -0.84, 1.050),
        (hx + 0.02 + 0.40 * dx, -1.12, 1.020),
        (hx + 0.01 + 0.58 * dx, ty + 0.56, 0.880),
        (hx + 0.01 + 0.73 * dx, ty + 0.34, 0.660),
        (hx + 0.01 + 0.85 * dx, ty + 0.17, 0.475),
        (hx + 0.01 + 0.94 * dx, ty + 0.060, tz + 0.105),
        (tx, ty + 0.022, tz + 0.032),
        (tx, ty, tz),
        (tx, ty - 0.048, tz - 0.004),
    ]
    lift = HOVER_LIFT if pose == 'up' else 0.0
    return _lift_tail(pts, lift)


def side_arm_points(arm, key, pose='down'):
    """Arm 03 (left) / 08 (right): reach in from the sides over the lid."""
    left = arm == '03'
    if left:
        base = (0.365, -0.105, 0.80)
        ex, ey = 0.505, -0.46
        px = 0.55
        sgn = 1.0
    else:
        base = (-0.352, -0.142, 0.80)
        ex, ey = -0.515, -0.47
        px = -0.58
        sgn = -1.0
    sx, sy, sz = base
    t = _local(key_world_target(key, pose))
    tx, ty, tz = t.x, t.y, t.z
    dx = tx - px
    pts = [
        (sx, sy, 0.80),
        (sx + sgn * 0.06, sy - 0.15, 0.895),
        (ex, ey, 0.995),
        (px + 0.25 * dx, -0.82, 1.050),
        (px + 0.52 * dx, -1.11, 1.020),
        (px + 0.78 * dx, ty + 0.56, 0.880),
        (px + 0.92 * dx, ty + 0.34, 0.660),
        (px + 0.975 * dx, ty + 0.17, 0.475),
        (px + 0.995 * dx, ty + 0.060, tz + 0.105),
        (tx, ty + 0.022, tz + 0.032),
        (tx, ty, tz),
        (tx, ty - 0.048, tz - 0.004),
    ]
    lift = HOVER_LIFT if pose == 'up' else 0.0
    return _lift_tail(pts, lift)


def playing_pose(arm, key, pose):
    if arm in ('01', '02'):
        return front_arm_points(arm, key, pose)
    return side_arm_points(arm, key, pose)


# ---------------------------------------------------------------------------
# Expressive non-playing arms: 04 / 07 raised "cheering" arms,
# 05 / 06 curling side arms.
# ---------------------------------------------------------------------------

def _offset(pts, dx=0.0, dy=0.0, dz=0.0, start=2, ramp=None):
    out = []
    n = len(pts)
    for i, p in enumerate(pts):
        if i < start:
            out.append(Vector(p))
            continue
        if ramp is None:
            w = (i - start) / max(1, n - 1 - start)
        else:
            w = ramp[min(i - start, len(ramp) - 1)]
        q = Vector(p)
        q.x += dx * w
        q.y += dy * w
        q.z += dz * w
        out.append(q)
    return out


ARM04_BASE = [
    (0.347, 0.155, 0.80),
    (0.46, 0.24, 0.99),
    (0.64, 0.30, 1.27),
    (0.80, 0.28, 1.57),
    (0.94, 0.20, 1.83),
    (1.05, 0.08, 2.02),
    (1.15, -0.05, 2.13),
    (1.25, -0.15, 2.15),
    (1.34, -0.20, 2.06),
    (1.40, -0.18, 1.94),
    (1.44, -0.12, 1.82),
    (1.46, -0.04, 1.72),
]
ARM07_BASE = [
    (-0.352, 0.142, 0.80),
    (-0.47, 0.24, 0.99),
    (-0.65, 0.31, 1.27),
    (-0.82, 0.31, 1.55),
    (-0.98, 0.25, 1.80),
    (-1.11, 0.14, 1.99),
    (-1.22, 0.02, 2.10),
    (-1.32, -0.10, 2.12),
    (-1.40, -0.18, 2.04),
    (-1.46, -0.20, 1.92),
    (-1.50, -0.15, 1.80),
    (-1.52, -0.07, 1.70),
]
ARM05_BASE = [
    (0.142, 0.352, 0.80),
    (0.28, 0.47, 0.75),
    (0.52, 0.59, 0.58),
    (0.82, 0.65, 0.39),
    (1.12, 0.62, 0.23),
    (1.40, 0.53, 0.15),
    (1.64, 0.41, 0.15),
    (1.84, 0.26, 0.22),
    (1.96, 0.10, 0.34),
    (2.00, -0.05, 0.47),
    (1.96, -0.17, 0.59),
    (1.86, -0.22, 0.68),
]
ARM06_BASE = [
    (-0.142, 0.352, 0.80),
    (-0.29, 0.48, 0.75),
    (-0.54, 0.61, 0.60),
    (-0.84, 0.68, 0.44),
    (-1.14, 0.66, 0.32),
    (-1.40, 0.57, 0.28),
    (-1.62, 0.43, 0.31),
    (-1.78, 0.26, 0.42),
    (-1.85, 0.08, 0.57),
    (-1.82, -0.08, 0.72),
    (-1.72, -0.20, 0.84),
    (-1.58, -0.25, 0.92),
]


def swaying_poses():
    """Return {arm: {pose_name: [local points]}} for the four showy arms."""
    out = {}
    # 04 (raised left/screen-right): neutral, sway outward, sway inward, high cheer
    out['04'] = {
        'sway_out': _offset(ARM04_BASE, dx=0.16, dy=-0.05, dz=0.06, start=3,
                            ramp=[0.05, 0.15, 0.28, 0.42, 0.58, 0.74, 0.88, 0.97, 1.0, 1.0]),
        'sway_in': _offset(ARM04_BASE, dx=-0.10, dy=0.02, dz=-0.05, start=3,
                           ramp=[0.05, 0.16, 0.30, 0.46, 0.62, 0.78, 0.90, 0.98, 1.0, 1.0]),
        'cheer': _offset(ARM04_BASE, dx=0.10, dy=-0.10, dz=0.22, start=3,
                         ramp=[0.08, 0.22, 0.40, 0.58, 0.75, 0.90, 1.0, 1.0, 1.0, 1.0]),
        'tuck': _offset(ARM04_BASE, dx=-0.24, dy=0.18, dz=-0.34, start=3,
                        ramp=[0.08, 0.22, 0.40, 0.58, 0.74, 0.88, 0.95, 1.0, 1.0, 1.0]),
    }
    out['07'] = {
        'sway_out': _offset(ARM07_BASE, dx=-0.15, dy=-0.04, dz=0.05, start=3,
                            ramp=[0.05, 0.15, 0.28, 0.42, 0.58, 0.74, 0.88, 0.97, 1.0, 1.0]),
        'sway_in': _offset(ARM07_BASE, dx=0.10, dy=0.02, dz=-0.05, start=3,
                           ramp=[0.05, 0.16, 0.30, 0.46, 0.62, 0.78, 0.90, 0.98, 1.0, 1.0]),
        'cheer': _offset(ARM07_BASE, dx=-0.10, dy=-0.10, dz=0.22, start=3,
                         ramp=[0.08, 0.22, 0.40, 0.58, 0.75, 0.90, 1.0, 1.0, 1.0, 1.0]),
        'tuck': _offset(ARM07_BASE, dx=0.22, dy=0.18, dz=-0.34, start=3,
                        ramp=[0.08, 0.22, 0.40, 0.58, 0.74, 0.88, 0.95, 1.0, 1.0, 1.0]),
    }
    out['05'] = {
        'sway_out': _offset(ARM05_BASE, dx=0.16, dy=-0.06, dz=0.10, start=2,
                            ramp=[0.04, 0.12, 0.24, 0.38, 0.54, 0.70, 0.84, 0.95, 1.0, 1.0]),
        'sway_in': _offset(ARM05_BASE, dx=-0.10, dy=0.04, dz=0.03, start=2,
                           ramp=[0.04, 0.12, 0.24, 0.38, 0.54, 0.70, 0.84, 0.95, 1.0, 1.0]),
        'cheer': _offset(ARM05_BASE, dx=0.06, dy=-0.10, dz=0.30, start=2,
                         ramp=[0.04, 0.14, 0.28, 0.44, 0.62, 0.80, 0.93, 1.0, 1.0, 1.0]),
        'tuck': _offset(ARM05_BASE, dx=-0.22, dy=0.10, dz=-0.08, start=2,
                        ramp=[0.05, 0.16, 0.30, 0.46, 0.62, 0.78, 0.90, 0.98, 1.0, 1.0]),
    }
    out['06'] = {
        'sway_out': _offset(ARM06_BASE, dx=-0.16, dy=-0.06, dz=0.10, start=2,
                            ramp=[0.04, 0.12, 0.24, 0.38, 0.54, 0.70, 0.84, 0.95, 1.0, 1.0]),
        'sway_in': _offset(ARM06_BASE, dx=0.10, dy=0.04, dz=0.03, start=2,
                           ramp=[0.04, 0.12, 0.24, 0.38, 0.54, 0.70, 0.84, 0.95, 1.0, 1.0]),
        'cheer': _offset(ARM06_BASE, dx=-0.05, dy=-0.08, dz=0.42, start=2,
                         ramp=[0.04, 0.14, 0.30, 0.48, 0.66, 0.84, 0.95, 1.0, 1.0, 1.0]),
        'tuck': _offset(ARM06_BASE, dx=0.22, dy=0.10, dz=-0.08, start=2,
                        ramp=[0.05, 0.16, 0.30, 0.46, 0.62, 0.78, 0.90, 0.98, 1.0, 1.0]),
    }
    return out


# ---------------------------------------------------------------------------
# Feeding tentacles (09 / 10): long expressive streamers that curl up beside
# the mantle.  Base poses are root-local coordinates (Coda sits at CODA_POS).
# ---------------------------------------------------------------------------

F09_BASE = [
    (0.338, 0.036, 0.740),
    (0.480, 0.030, 0.800),
    (0.660, 0.010, 0.960),
    (0.840, -0.020, 1.190),
    (1.000, -0.050, 1.470),
    (1.140, -0.070, 1.760),
    (1.270, -0.060, 2.020),
    (1.400, -0.030, 2.230),
    (1.550, 0.000, 2.360),
    (1.740, 0.020, 2.400),
    (1.890, 0.020, 2.340),
    (1.950, 0.000, 2.210),
    (1.930, -0.030, 2.070),
    (1.850, -0.060, 1.960),
]
F10_BASE = [
    (-0.338, 0.036, 0.740),
    (-0.490, 0.030, 0.790),
    (-0.680, 0.010, 0.950),
    (-0.870, -0.020, 1.180),
    (-1.040, -0.050, 1.460),
    (-1.190, -0.070, 1.750),
    (-1.320, -0.060, 2.010),
    (-1.460, -0.030, 2.210),
    (-1.620, 0.000, 2.330),
    (-1.800, 0.020, 2.360),
    (-1.940, 0.020, 2.290),
    (-2.000, 0.000, 2.160),
    (-1.980, -0.030, 2.020),
    (-1.900, -0.060, 1.910),
]
FEEDING_BASE = {'09': F09_BASE, '10': F10_BASE}


def feeding_poses():
    """Return {arm: {pose_name: [local points]}} for the two feeding tentacles."""
    out = {}
    out['09'] = {
        'sway_out': _offset(F09_BASE, dx=0.24, dy=-0.06, dz=0.08, start=3,
                            ramp=[0.04, 0.10, 0.20, 0.32, 0.46, 0.60, 0.72, 0.82, 0.90, 0.95, 0.98, 1.0]),
        'sway_in': _offset(F09_BASE, dx=-0.16, dy=0.06, dz=-0.08, start=3,
                           ramp=[0.04, 0.10, 0.20, 0.32, 0.46, 0.60, 0.72, 0.82, 0.90, 0.95, 0.98, 1.0]),
        'cheer': _offset(F09_BASE, dx=0.10, dy=-0.14, dz=0.34, start=3,
                         ramp=[0.05, 0.12, 0.24, 0.38, 0.52, 0.66, 0.78, 0.87, 0.93, 0.97, 1.0, 1.0]),
        'tuck': _offset(F09_BASE, dx=-0.28, dy=0.16, dz=-0.42, start=3,
                        ramp=[0.05, 0.12, 0.24, 0.38, 0.52, 0.66, 0.78, 0.87, 0.93, 0.97, 1.0, 1.0]),
    }
    out['10'] = {
        'sway_out': _offset(F10_BASE, dx=-0.24, dy=-0.06, dz=0.08, start=3,
                            ramp=[0.04, 0.10, 0.20, 0.32, 0.46, 0.60, 0.72, 0.82, 0.90, 0.95, 0.98, 1.0]),
        'sway_in': _offset(F10_BASE, dx=0.16, dy=0.06, dz=-0.08, start=3,
                           ramp=[0.04, 0.10, 0.20, 0.32, 0.46, 0.60, 0.72, 0.82, 0.90, 0.95, 0.98, 1.0]),
        'cheer': _offset(F10_BASE, dx=-0.10, dy=-0.14, dz=0.34, start=3,
                         ramp=[0.05, 0.12, 0.24, 0.38, 0.52, 0.66, 0.78, 0.87, 0.93, 0.97, 1.0, 1.0]),
        'tuck': _offset(F10_BASE, dx=0.28, dy=0.16, dz=-0.42, start=3,
                        ramp=[0.05, 0.12, 0.24, 0.38, 0.52, 0.66, 0.78, 0.87, 0.93, 0.97, 1.0, 1.0]),
    }
    return out


# ---------------------------------------------------------------------------
# Shape-key construction
# ---------------------------------------------------------------------------

def _synthetic_spec(spec, points, theta=0.0):
    out = dict(spec)
    out.pop('twist', None)
    out.pop('points', None)
    rs, aas, zs = [], [], []
    for p in points:
        x, y, z = float(p[0]), float(p[1]), float(p[2])
        rs.append(math.hypot(x, y))
        aas.append(math.degrees(math.atan2(y, x)))
        zs.append(z)
    out.update(theta=theta, r=rs, a=aas, z=zs)
    return out


def _geometry(spec, index, points, coll, mats, root, theta=0.0, norm_total=None,
              sucker_plan=None):
    syn = _synthetic_spec(spec, points, theta=theta)
    obj, total, suckers = bo.build_tentacle(syn, index, coll, mats, root,
                                            norm_total=norm_total,
                                            sucker_plan=sucker_plan)
    return obj, total, suckers


def build_posed_tentacles(scene, root_coll, root, mats, specs, tentacle_specs=None,
                         arm_keys=None):
    """Replace Coda's rest appendages with poseable shape-key versions.

    `specs` are the 8 arm specs (arms 01-08); `tentacle_specs` are the 2
    feeding-tentacle specs (appendages 09-10).  Returns
    {arm: {'obj', 'keys', 'mid_key', 'total', 'suckers', 'kind'}}.  The
    object's Basis is the neutral pose and every further absolute pose is
    stored as a shape key.
    """
    arm_keys = arm_keys or ARM_KEYS
    sway = swaying_poses()
    feed = feeding_poses()
    temp_coll = bpy.data.collections.new('_tentacle_pose_tmp')
    scene.collection.children.link(temp_coll)
    out = {}
    jobs = [(spec, i + 1) for i, spec in enumerate(specs)]
    for j, spec in enumerate(tentacle_specs or []):
        jobs.append((spec, len(specs) + 1 + j))
    for spec, index in jobs:
        arm = f'{index:02d}'
        label = spec['label']
        obj_name = f'Squid_Tentacle_{label}'
        old = bpy.data.objects.get(obj_name)
        old_mesh = old.data if old is not None else None
        if old is not None:
            bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh is not None and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

        # ---- absolute pose library for this arm ------------------------------
        if arm in PLAYING:
            keys = list(arm_keys[arm])
            mid_key = keys[len(keys) // 2]
            abs_poses = [(f'__basis__', playing_pose(arm, mid_key, 'up'))]
            for k in keys:
                abs_poses.append((f'{k}_up', playing_pose(arm, k, 'up')))
                abs_poses.append((f'{k}_down', playing_pose(arm, k, 'down')))
        elif arm in FEEDING:
            keys, mid_key = [], None
            base = FEEDING_BASE[arm]
            abs_poses = [('__basis__', [Vector(p) for p in base])]
            for pname, pts in feed[arm].items():
                abs_poses.append((pname, pts))
        else:
            keys, mid_key = [], None
            base = {'04': ARM04_BASE, '07': ARM07_BASE,
                    '05': ARM05_BASE, '06': ARM06_BASE}[arm]
            abs_poses = [('__basis__', [Vector(p) for p in base])]
            for pname, pts in sway[arm].items():
                abs_poses.append((pname, pts))

        # ---- build each pose with the real tentacle generator ---------------
        actual = None
        alt_coords = {}
        origin0 = None
        norm_total = None
        sucker_plan = []
        meta = {}
        for pi, (pname, pts) in enumerate(abs_poses):
            tob, total, suckers = _geometry(spec, index, pts, temp_coll, mats, root,
                                            norm_total=norm_total,
                                            sucker_plan=sucker_plan)
            coords = [v.co.copy() for v in tob.data.vertices]
            if pi == 0:
                actual = tob
                origin0 = tob.location.copy()
                norm_total = total
                meta = {'total': total, 'suckers': suckers}
            else:
                assert (tob.location - origin0).length < 1e-5, f'{arm} {pname} origin drift'
                assert len(coords) == len(actual.data.vertices), \
                    f'{arm} {pname} vertex count mismatch'
                alt_coords[pname] = coords
                me = tob.data
                bpy.data.objects.remove(tob, do_unlink=True)
                if me.users == 0:
                    bpy.data.meshes.remove(me)

        # ---- move actual mesh into the character collection, rename ---------
        for c in list(actual.users_collection):
            c.objects.unlink(actual)
        root_coll.objects.link(actual)
        actual.name = obj_name
        actual.data.name = obj_name + '_mesh'
        actual.parent = root
        actual.location = origin0

        actual.shape_key_add(name='Basis')
        for pname, coords in alt_coords.items():
            kb = actual.shape_key_add(name=pname)
            for i, co in enumerate(coords):
                kb.data[i].co = co
            kb.value = 0.0
        actual.data.shape_keys.key_blocks['Basis'].value = 0.0
        actual['playable_keys'] = ','.join(keys)
        actual['mid_key'] = mid_key or ''
        actual['piano_rig'] = 'shape-key pose library'
        actual['appendage_kind'] = spec.get('kind', 'arm')

        out[arm] = {'obj': actual, 'keys': keys, 'mid_key': mid_key,
                    'total': meta['total'], 'suckers': meta['suckers'],
                    'kind': spec.get('kind', 'arm')}

    # remove the temporary collection (it should be empty by now)
    leftover = list(temp_coll.objects)
    for ob in leftover:
        me = ob.data if ob.type == 'MESH' else None
        bpy.data.objects.remove(ob, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(temp_coll)
    for arm, info in out.items():
        ob = info['obj']
        print(f'[rig] {arm} ({info["kind"]}) {ob.name}: '
              f'{len(ob.data.shape_keys.key_blocks) - 1} shape keys, '
              f'{len(ob.data.vertices)} verts, {info["suckers"]} suckers')
    return out
