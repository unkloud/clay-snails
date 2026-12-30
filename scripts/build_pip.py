"""Build Pip -- a small, round, extra-cute clay penguin -- as a standalone model and asset.

Based on the author's hand-sculpted clay penguin photos: a squat charcoal-black
body with the head flowing straight into the plump belly (no neck), a rounded
white face mask and white belly slab, two black paddle flippers hanging at the
sides, a short blunt orange beak tilted downward, a tiny black tail nub, and two
oversized tangerine-orange webbed feet.

Differences from the reference photos / from Wobble:
  * Eyes are proper clay eyeballs: an eggshell-white sclera bead with a large,
    very dark espresso iris pressed onto its front, a tiny white glint, a subtle
    charcoal lid rim and expressive brows -- much cuter and poseable (separate
    `eye_*`, `iris_*`, `lid_*` and `brow_*` bones).
  * Feet are modelled as **separate** orange paddle meshes with soft three-toe
    lobes, each bound to its own `leg_* -> foot_*` bone chain.  The rig's rest
    pose is standing; `rig_pip.apply_pose(arm, 'sit')` drops the hips, swings
    the legs forward and tips the feet up into the photo's sitting pose, and
    `walk_ik` can bake a foot-locked wobbly walk with zero sliding.
  * Body + flippers + soft shoulder fillets are voxel-fused into one seamless
    clay skin (same technique as Wobble), so shoulders never show a plug-in seam.

Usage (inside Blender, from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_pip.py -- --render all
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_pip.py -- --render none
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_pip.py -- --render hero --test

Options after `--`:
  --render none|hero|all   (default: hero)   --test (quick low-res previews)
  --no-save                (do not write Pip.blend)
  --out PATH               (override .blend path; relative to clay-snails/)
"""
import bpy
import os
import sys
import math
import time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import copyright_notice as cn
import build_wobble as bw


# ---------------------------------------------------------------------------
# Materials (same hand-worked clay family as Wobble / Terry / Snanta)
# ---------------------------------------------------------------------------

def make_pip_materials():
    return {
        'body': cs.make_clay_material(
            'Clay_Body_Pip_Charcoal', base_hex='#252A30', dark_hex='#121519',
            light_hex='#394048', roughness=0.91, spec=0.27, sheen=0.22,
            coarse_bump=(4.8, 5.2, 0.56, 0.020),
            fine_bump=(125.0, 3.0, 0.46, 0.0065),
            color_noise_scale=3.2, fine_color_scale=26.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=41.3),
        'white': cs.make_clay_material(
            'Clay_Belly_Pip_Snow', base_hex='#EDE8DD', dark_hex='#C7BFB0',
            light_hex='#FCF9F2', roughness=0.91, spec=0.23, sheen=0.22,
            coarse_bump=(6.4, 5.2, 0.58, 0.020),
            fine_bump=(150.0, 3.0, 0.48, 0.0060),
            color_noise_scale=3.4, fine_color_scale=28.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=45.7),
        'orange': cs.make_clay_material(
            'Clay_Feet_Pip_Tangerine', base_hex='#F3891E', dark_hex='#C9600C',
            light_hex='#FFAE42', roughness=0.72, spec=0.36, sheen=0.14,
            coarse_bump=(6.2, 5.0, 0.44, 0.015),
            fine_bump=(135.0, 2.8, 0.50, 0.0050),
            color_noise_scale=3.6, fine_color_scale=30.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=49.1),
        'beak': cs.make_clay_material(
            'Clay_Beak_Pip_Orange', base_hex='#F79A24', dark_hex='#CE7312',
            light_hex='#FFC153', roughness=0.64, spec=0.40, sheen=0.16,
            coarse_bump=(6.0, 5.0, 0.42, 0.014),
            fine_bump=(135.0, 2.8, 0.50, 0.0052),
            color_noise_scale=3.6, fine_color_scale=30.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=52.6),
        'beak_lower': cs.make_clay_material(
            'Clay_Beak_Pip_Apricot', base_hex='#E87D18', dark_hex='#BC5E0C',
            light_hex='#FFA63A', roughness=0.66, spec=0.38, sheen=0.14,
            coarse_bump=(6.0, 5.0, 0.40, 0.013),
            fine_bump=(135.0, 2.8, 0.48, 0.0050),
            color_noise_scale=3.6, fine_color_scale=30.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=55.0),
        'mouth': cs.make_clay_material(
            'Clay_Mouth_Pip_Maroon', base_hex='#3B161A', dark_hex='#1F0A0D',
            light_hex='#5C262A', roughness=0.66, spec=0.28, sheen=0.10,
            coarse_bump=(8.0, 4.2, 0.34, 0.012),
            fine_bump=(135.0, 3.0, 0.42, 0.0050),
            color_noise_scale=3.8, fine_color_scale=30.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=57.8),
        'eye_white': cs.make_clay_material(
            'Clay_Eyes_Pip_Eggshell', base_hex='#F6F3EB', dark_hex='#D8D2C5',
            light_hex='#FFFFFF', roughness=0.56, spec=0.40, sheen=0.10,
            coarse_bump=(8.0, 4.5, 0.22, 0.007),
            fine_bump=(150.0, 2.8, 0.30, 0.0035),
            color_noise_scale=5.0, fine_color_scale=44.0,
            ramp_positions=(0.36, 0.50, 0.64), seed_offset=60.2),
        'iris': cs.make_clay_material(
            'Clay_Iris_Pip_Espresso', base_hex='#141115', dark_hex='#080609',
            light_hex='#261F24', roughness=0.48, spec=0.46, sheen=0.06,
            coarse_bump=(9.0, 4.0, 0.16, 0.005),
            fine_bump=(130.0, 2.8, 0.24, 0.0028),
            color_noise_scale=6.0, fine_color_scale=52.0,
            ramp_positions=(0.36, 0.50, 0.64), seed_offset=63.6),
        'glint': cs.make_clay_material(
            'Clay_Glints_Pip_White', base_hex='#FFFFFF', dark_hex='#EAE8E2',
            light_hex='#FFFFFF', roughness=0.40, spec=0.55, sheen=0.05,
            coarse_bump=(10.0, 3.0, 0.08, 0.003),
            fine_bump=(150.0, 2.0, 0.10, 0.0015),
            color_noise_scale=6.0, fine_color_scale=60.0,
            ramp_positions=(0.38, 0.50, 0.62), seed_offset=66.0),
        'brow': cs.make_clay_material(
            'Clay_Brows_Pip_Slate', base_hex='#4B535E', dark_hex='#2E343C',
            light_hex='#6C7580', roughness=0.88, spec=0.30, sheen=0.18,
            coarse_bump=(8.0, 4.6, 0.42, 0.011),
            fine_bump=(135.0, 3.0, 0.42, 0.0045),
            color_noise_scale=4.0, fine_color_scale=30.0,
            ramp_positions=(0.34, 0.50, 0.66), seed_offset=68.4),
    }


# ---------------------------------------------------------------------------
# Character spec (rest pose = standing; feet flat on z = 0)
# ---------------------------------------------------------------------------

PIP = {
    'name': 'Pip',
    # (z, half-width X, half-depth Y, centre Y) -- round head flowing into a
    # plump belly, no neck; bottom sits just above the ground in standing rest.
    'body_keys': [
        (0.140, 0.16, 0.16, 0.02),
        (0.200, 0.42, 0.39, 0.01),
        (0.340, 0.64, 0.57, 0.00),
        (0.560, 0.78, 0.68, -0.01),
        (0.840, 0.86, 0.74, -0.01),
        (1.100, 0.85, 0.73, -0.01),
        (1.360, 0.78, 0.67, 0.00),
        (1.560, 0.70, 0.61, 0.00),
        (1.720, 0.66, 0.59, 0.00),
        (1.920, 0.69, 0.61, 0.00),
        (2.120, 0.68, 0.60, 0.00),
        (2.280, 0.60, 0.53, 0.00),
        (2.400, 0.44, 0.40, 0.00),
        (2.470, 0.22, 0.21, 0.00),
        (2.500, 0.08, 0.08, 0.00),
    ],
    'body_exp': 2.16,
    'body_res': (148, 88),
    'body_noise': (0.017, 1.50, 0.0058),
    'body_seed': 71.3,
    # white rounded face mask, gently heart-notched at the top like the photo
    'face_mask': {'cx': 0.0, 'cz': 2.030, 'half_w': 0.475, 'half_h': 0.430,
                  'thickness': 0.075, 'base_offset': 0.012, 'edge_frac': 0.30,
                  'seed': 81.0},
    # big white belly patch, slightly wider at the bottom
    'belly': {'cx': 0.0, 'cz': 0.930, 'half_w': 0.585, 'half_h': 0.680,
              'thickness': 0.085, 'base_offset': 0.012, 'edge_frac': 0.30,
              'bottom_widen': 0.10, 'top_narrow': 0.08, 'seed': 83.0},
    # big cute eyes: eggshell-white sclera bead + oversized very dark iris
    'eyes': {
        'L': {'center': (0.225, None, 2.055), 'radii': (0.158, 0.128, 0.168),
              'embed': 0.052, 'iris_off': (0.010, 0.010),
              'iris_radii': (0.110, 0.034, 0.118),
              'glint_off': (-0.038, 0.044), 'glint_radii': (0.023, 0.010, 0.025),
              'glint2_off': (0.042, -0.034), 'glint2_radii': (0.012, 0.006, 0.013),
              'seed': 91.0},
        'R': {'center': (-0.225, None, 2.055), 'radii': (0.158, 0.128, 0.168),
              'embed': 0.052, 'iris_off': (-0.010, 0.010),
              'iris_radii': (0.110, 0.034, 0.118),
              'glint_off': (-0.038, 0.044), 'glint_radii': (0.023, 0.010, 0.025),
              'glint2_off': (0.042, -0.034), 'glint2_radii': (0.012, 0.006, 0.013),
              'seed': 93.0},
    },
    # thin charcoal lid rim (nearly invisible in neutral, folds down on blink)
    'lids': {
        'L': {'tilt_deg': 52.0, 'coverage_deg': 11.0, 'yaw_deg': 2.0, 'seed': 95.0},
        'R': {'tilt_deg': 52.0, 'coverage_deg': 11.0, 'yaw_deg': -2.0, 'seed': 97.0},
    },
    # soft, gently arched clay brows sitting on the white face: friendly and
    # lively in neutral (no angry V), with their own bones for expression lifts
    'brows': {
        'L': [(0.100, 2.285, 0.018, 0.017), (0.185, 2.320, 0.030, 0.027),
              (0.275, 2.330, 0.032, 0.029), (0.355, 2.305, 0.021, 0.020),
              (0.395, 2.282, 0.012, 0.011)],
        'R': [(-0.395, 2.282, 0.012, 0.011), (-0.355, 2.305, 0.021, 0.020),
              (-0.275, 2.330, 0.032, 0.029), (-0.185, 2.320, 0.030, 0.027),
              (-0.100, 2.285, 0.018, 0.017)],
    },
    # short blunt orange beak pointing forward and down (like the photos)
    'beak_keys': [
        (0.000, -0.545, 1.880, 0.115, 0.165),
        (0.000, -0.660, 1.855, 0.135, 0.180),
        (0.004, -0.780, 1.805, 0.122, 0.158),
        (0.008, -0.890, 1.745, 0.100, 0.128),
        (0.010, -0.970, 1.685, 0.080, 0.098),
        (0.010, -1.000, 1.645, 0.058, 0.068),
        (0.008, -0.995, 1.625, 0.036, 0.042),
    ],
    'beak_lower_keys': [
        (0.000, -0.545, 1.785, 0.070, 0.140),
        (0.002, -0.655, 1.770, 0.076, 0.150),
        (0.006, -0.775, 1.738, 0.068, 0.130),
        (0.008, -0.880, 1.692, 0.052, 0.100),
        (0.010, -0.950, 1.650, 0.034, 0.064),
        (0.008, -0.975, 1.628, 0.016, 0.028),
    ],
    'mouth_keys': [
        (0.000, -0.545, 1.832, 0.060, 0.135),
        (0.004, -0.700, 1.812, 0.060, 0.135),
        (0.008, -0.855, 1.765, 0.050, 0.112),
        (0.010, -0.965, 1.690, 0.030, 0.068),
    ],
    'jaw_hinge': (0.0, -0.550, 1.790),
    # two black paddle flippers hanging down at the sides (voxel-fused to body)
    'flippers': {
        'L': [(0.610, -0.010, 1.480, 0.115, 0.165),
              (0.790, -0.045, 1.290, 0.115, 0.185),
              (0.885, -0.080, 1.040, 0.105, 0.175),
              (0.890, -0.120, 0.780, 0.088, 0.145),
              (0.855, -0.155, 0.550, 0.060, 0.100),
              (0.825, -0.175, 0.410, 0.025, 0.042)],
        'R': [(-0.610, -0.010, 1.480, 0.115, 0.165),
              (-0.790, -0.045, 1.290, 0.115, 0.185),
              (-0.885, -0.080, 1.040, 0.105, 0.175),
              (-0.890, -0.120, 0.780, 0.088, 0.145),
              (-0.855, -0.155, 0.550, 0.060, 0.100),
              (-0.825, -0.175, 0.410, 0.025, 0.042)],
    },
    # orange leg stubs: top embedded in body, bottom ends at the foot ankle
    'legs': {
        'L': {'x': 0.310, 'seed': 111.0},
        'R': {'x': -0.310, 'seed': 113.0},
    },
    # separate orange feet: ankle pivot y, z, foot dimensions and toe splay
    'feet': {
        'L': {'x': 0.310, 'y': -0.020, 'z': 0.150, 'yaw_deg': 10.0, 'scale': 1.00},
        'R': {'x': -0.310, 'y': -0.020, 'z': 0.150, 'yaw_deg': -10.0, 'scale': 0.98},
    },
    'foot_shape': {
        'heel_y': 0.075, 'toe_y': -0.690, 'half_w_heel': 0.155,
        'half_w_ball': 0.320, 'half_w_toe': 0.255,
        'sole_z': -0.150, 'top_z': 0.100, 'toe_lift': 0.020,
        'lobe_depth': 0.078, 'groove_depth': 0.018, 'end_taper': 0.38,
    },
    # little three-lobe tail fan, fused straight into Pip_Body (no plug-in seam)
    # (x, y, z, radius_X, radius_Z) along a +Y curve
    'tail': [
        [(0.000, 0.500, 0.390, 0.135, 0.115),
         (0.000, 0.680, 0.430, 0.115, 0.100),
         (0.000, 0.830, 0.475, 0.075, 0.068),
         (0.000, 0.930, 0.505, 0.030, 0.028)],
        [(0.080, 0.500, 0.380, 0.095, 0.090),
         (0.130, 0.660, 0.420, 0.082, 0.076),
         (0.165, 0.790, 0.460, 0.048, 0.045),
         (0.180, 0.865, 0.485, 0.020, 0.020)],
        [(-0.080, 0.500, 0.380, 0.095, 0.090),
         (-0.130, 0.660, 0.420, 0.082, 0.076),
         (-0.165, 0.790, 0.460, 0.048, 0.045),
         (-0.180, 0.865, 0.485, 0.020, 0.020)],
    ],
    'tail_base': {'center': (0.0, 0.610, 0.415), 'radii': (0.215, 0.205, 0.155)},
    'materials': make_pip_materials,
}


# ---------------------------------------------------------------------------
# Shape helpers
# ---------------------------------------------------------------------------

def pip_face_shape(th):
    """Rounded white face patch with a very gentle top notch (hand-pinched)."""
    notch = 0.085 * math.exp(-(cs.wrap_pi(th - math.pi / 2.0) / 0.34) ** 2)
    chin = 0.030 * math.exp(-(cs.wrap_pi(th + math.pi / 2.0) / 0.55) ** 2)
    wob = 0.010 * math.sin(3.0 * th + 0.5) + 0.006 * math.sin(5.0 * th + 1.1)
    return 1.0 - notch + chin + wob


def pip_belly_shape(th):
    return bw.superellipse_shape(2.35, [(3, 0.014, 0.7), (5, 0.008, 1.9)])(th)


def build_pip_foot(name, foot, shape, coll, material, seed=0.0):
    """One separately rigged chubby orange webbed foot with 3 soft toe lobes.

    Coordinates are authored in world space for the standing rest pose; the
    ankle pivot is at (foot['x'], foot['y'], foot['z']) and the sole rests at
    z = 0.  The front rim has two shallow hand-pinched grooves splitting the
    paddle into three rounded toes (visible in the front sitting pose).
    """
    ax, ay, az = foot['x'], foot['y'], foot['z']
    yaw = math.radians(foot['yaw_deg'])
    sc = foot['scale']
    cy, sy = math.cos(yaw), math.sin(yaw)

    def to_world(lx, ly, lz):
        # scale & yaw around the ankle pivot, then lift to ankle height
        lx, ly, lz = lx * sc, ly * sc, lz * sc
        wx = ax + lx * cy - ly * sy
        wy = ay + lx * sy + ly * cy
        return (wx, wy, az + lz)

    n_y = 26
    n_a = 44
    hy, ty = shape['heel_y'], shape['toe_y']
    verts, faces = [], []
    for i in range(n_y):
        t = i / (n_y - 1)                       # 0 = heel, 1 = toe
        y = cs.lerp(hy, ty, t)
        # plump paddle width: narrow heel -> wide ball -> slightly narrower toe
        if t < 0.62:
            u = t / 0.62
            hw = cs.lerp(shape['half_w_heel'], shape['half_w_ball'],
                         math.sin(0.5 * math.pi * u) ** 0.75)
        else:
            u = (t - 0.62) / 0.38
            hw = cs.lerp(shape['half_w_ball'], shape['half_w_toe'], u ** 1.5)
        sole = (shape['sole_z']
                + shape['toe_lift'] * (max(0.0, t - 0.65) / 0.35) ** 2
                + 0.014 * (max(0.0, 0.16 - t) / 0.16) ** 2)
        # plump through the ball of the foot, softly rounding down to a thin
        # paddle lip at BOTH the toe edge and the heel (never a chopped slab)
        mid_thick = shape['top_z'] - shape['sole_z']
        rim = max(0.0, math.sin(math.pi * t)) ** 0.45
        hz = 0.5 * mid_thick * (shape['end_taper'] + (1.0 - shape['end_taper']) * rim)
        zc = sole + hz
        for j in range(n_a):
            a = 2.0 * math.pi * j / n_a
            ca, sa = math.cos(a), math.sin(a)
            # flat-ish sole, softly domed top (superellipse cross-section)
            e = 2.0 / 2.45
            lx = hw * math.copysign(abs(ca) ** e, ca)
            lz = zc + hz * math.copysign(abs(sa) ** e, sa)
            ly = y
            # three rounded toe lobes separated by two soft pinched valleys
            if t > 0.55:
                w = (t - 0.55) / 0.45
                u = lx / max(1e-6, hw)
                toe_arch = 0.5 + 0.5 * math.cos(3.0 * math.pi * u)
                valley = math.exp(-((abs(u) - 0.33) / 0.075) ** 2)
                ly -= shape['lobe_depth'] * w * (toe_arch - 0.35 * valley)
                # shallow toe grooves on both faces (sitting shows the sole,
                # standing shows the top)
                lz -= shape['groove_depth'] * w * valley * (abs(sa) ** 1.2)
            verts.append(to_world(lx, ly, lz))
    for i in range(n_y - 1):
        for j in range(n_a):
            a = i * n_a + j
            b = i * n_a + (j + 1) % n_a
            c = (i + 1) * n_a + (j + 1) % n_a
            d = (i + 1) * n_a + j
            faces.append((a, b, c, d))
    c0 = len(verts)
    verts.append(to_world(0.0, hy + 0.016, shape['sole_z'] + 0.035))
    for j in range(n_a):
        faces.append((c0, (j + 1) % n_a, j))
    c1 = len(verts)
    verts.append(to_world(0.0, ty - shape['lobe_depth'] * 0.45,
                          shape['sole_z'] + shape['toe_lift'] + 0.030))
    base = (n_y - 1) * n_a
    for j in range(n_a):
        faces.append((c1, base + j, base + (j + 1) % n_a))
    obj = cs.mesh_object(name, verts, faces, coll, material)
    cs.add_surface_noise(obj, amp_low=0.008, freq_low=2.4, amp_fine=0.0030,
                         freq_fine=7.0, seed=seed, protect_ground=True,
                         ground_soft=0.08)
    # keep the sole cleanly on the floor in the standing rest pose
    for v in obj.data.vertices:
        if v.co.z < 0.0:
            v.co.z = 0.0
    obj.data.update()
    obj['pivot'] = (ax, ay, az)
    return obj


# ---------------------------------------------------------------------------
# Character builder
# ---------------------------------------------------------------------------

def _mask_surface_y(face_cfg, prof, x, z, extra=0.0):
    dx = (x - face_cfg['cx']) / face_cfg['half_w']
    dz = (z - face_cfg['cz']) / face_cfg['half_h']
    rho = min(0.97, math.hypot(dx, dz))
    return (prof.front_y(x, z) - face_cfg['base_offset']
            - face_cfg['thickness'] * ((1.0 - rho * rho) ** 0.62) - extra)


def build_character(spec, scene, coll_name=None, root_name=None):
    name = spec['name']
    prof = bw.BodyProfile(spec['body_keys'], exp=spec['body_exp'])
    coll = cs.new_collection(coll_name or name, scene)
    root = bpy.data.objects.new(root_name or name, None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.4
    coll.objects.link(root)
    mats = spec['materials']()

    def adopt(obj):
        obj.parent = root
        return obj

    # ---- seamless charcoal body + hanging flippers + shoulder fillets --------
    n_z, n_phi = spec['body_res']
    body = bw.build_body(f'{name}_Body', prof, coll, mats['body'], n_z, n_phi,
                         spec['body_exp'], noise=spec['body_noise'],
                         seed=spec['body_seed'])
    adopt(body)
    for side, seed in (('L', 131.0), ('R', 135.0)):
        flip = bw.build_sweep_ellipse(f'{name}_FlipperTmp_{side}',
                                      spec['flippers'][side], coll, mats['body'],
                                      n_ref=(0.0, 1.0, 0.0), n_per_seg=14,
                                      n_sides=28, wobble=0.032, seed=seed,
                                      noise_low=0.008, noise_fine=0.0035, freq=2.3)
        bw._append_mesh(body, flip, 0)
        me = flip.data
        bpy.data.objects.remove(flip, do_unlink=True)
        bpy.data.meshes.remove(me)
    for side, sgn, seed in (('L', 1.0, 201.0), ('R', -1.0, 203.0)):
        fill = cs.build_eye_ball(f'{name}_ShoulderFillTmp_{side}',
                                 (sgn * 0.655, -0.020, 1.460),
                                 (0.225, 0.195, 0.225), (0.0, sgn * 0.25, 0.0),
                                 coll, mats['body'], segments=32, rings=16,
                                 seed=seed, noise_low=0.0, noise_fine=0.0, lump=0.0)
        bw._append_mesh(body, fill, 0)
        me = fill.data
        bpy.data.objects.remove(fill, do_unlink=True)
        bpy.data.meshes.remove(me)
    # the little tail fan is fused into the body too, with a soft base fillet
    # bridging the lower back so there is never a plug-in seam or gap
    tb = spec['tail_base']
    tail_fill = cs.build_eye_ball(f'{name}_TailBaseTmp', tuple(tb['center']),
                                  tuple(tb['radii']), (0.0, 0.0, 0.0),
                                  coll, mats['body'], segments=32, rings=16,
                                  seed=207.0, noise_low=0.0, noise_fine=0.0, lump=0.0)
    bw._append_mesh(body, tail_fill, 0)
    me = tail_fill.data
    bpy.data.objects.remove(tail_fill, do_unlink=True)
    bpy.data.meshes.remove(me)
    for ti, keys in enumerate(spec['tail']):
        lobe = bw.build_sweep_ellipse(f'{name}_TailTmp_{ti}', keys, coll,
                                      mats['body'], n_ref=(1.0, 0.0, 0.0),
                                      n_per_seg=10, n_sides=20, wobble=0.035,
                                      seed=151.0 + ti * 2.3,
                                      noise_low=0.006, noise_fine=0.0026)
        bw._append_mesh(body, lobe, 0)
        me = lobe.data
        bpy.data.objects.remove(lobe, do_unlink=True)
        bpy.data.meshes.remove(me)
    body.data.update()
    bw._voxel_fuse(body, voxel_size=0.015)
    cs.add_surface_noise(body, amp_low=0.0035, freq_low=2.1, amp_fine=0.0015,
                         freq_fine=7.0, seed=222.0)

    # ---- white puffy belly & face patches, conforming to the body ------------
    bp = spec['belly']

    def belly_deform(u, v):
        s = 1.0 + bp['bottom_widen'] * max(0.0, -v) - bp['top_narrow'] * max(0.0, v) ** 2
        return u * s, v

    belly = bw.build_body_patch(
        f'{name}_Belly', prof, cx=bp['cx'], cz=bp['cz'],
        half_w=bp['half_w'], half_h=bp['half_h'], thickness=bp['thickness'],
        base_offset=bp['base_offset'], shape_fn=pip_belly_shape,
        collection=coll, material=mats['white'], n_r=22, n_theta=112,
        edge_frac=bp['edge_frac'], deform=belly_deform, seed=bp['seed'],
        noise_low=0.007, noise_fine=0.0030)
    adopt(belly)

    fm = spec['face_mask']
    face = bw.build_body_patch(
        f'{name}_FaceMask', prof, cx=fm['cx'], cz=fm['cz'],
        half_w=fm['half_w'], half_h=fm['half_h'], thickness=fm['thickness'],
        base_offset=fm['base_offset'], shape_fn=pip_face_shape,
        collection=coll, material=mats['white'], n_r=20, n_theta=112,
        edge_frac=fm['edge_frac'], seed=fm['seed'],
        noise_low=0.006, noise_fine=0.0028)
    adopt(face)

    # ---- cute white-sclera / dark-iris eyes ----------------------------------
    for side in ('L', 'R'):
        e = spec['eyes'][side]
        ex, _, ez = e['center']
        rx, ry, rz = e['radii']
        ey = _mask_surface_y(fm, prof, ex, ez) + e['embed']
        center = (ex, ey, ez)
        eye = cs.build_eye_ball(f'{name}_Eye_{side}', center, (rx, ry, rz),
                                (0.0, 0.0, 0.0), coll, mats['eye_white'],
                                segments=56, rings=28, seed=e['seed'],
                                noise_low=0.0045, noise_fine=0.0018, lump=0.025)
        eye['pivot'] = center
        adopt(eye)

        # dark iris: flattened clay disc pressed onto the front of the sclera
        ix, iz = e['iris_off']
        irx, iry, irz = e['iris_radii']
        surf = ry * math.sqrt(max(0.10, 1.0 - (ix / rx) ** 2 - (iz / rz) ** 2))
        ic = (ex + ix, ey - surf + 0.010, ez + iz)
        iris = cs.build_eye_ball(f'{name}_Iris_{side}', ic, (irx, iry, irz),
                                 (0.0, 0.0, 0.0), coll, mats['iris'],
                                 segments=48, rings=24, seed=e['seed'] + 1.0,
                                 noise_low=0.0025, noise_fine=0.0012, lump=0.018)
        iris['pivot'] = center
        adopt(iris)

        # main white glint + tiny secondary sparkle
        for gi, (off_key, rad_key) in enumerate((('glint_off', 'glint_radii'),
                                                 ('glint2_off', 'glint2_radii'))):
            gx, gz = e[off_key]
            gc = (ic[0] + gx, ic[1] - iry + 0.004, ic[2] + gz)
            glint = cs.build_eye_ball(f'{name}_Glint{gi + 1}_{side}', gc,
                                      e[rad_key], (0.0, 0.0, 0.0), coll,
                                      mats['glint'], segments=20, rings=10,
                                      seed=e['seed'] + 2.0 + gi,
                                      noise_low=0.0008, noise_fine=0.0004, lump=0.01)
            adopt(glint)

        ld = spec['lids'][side]
        lid = bw.build_eyelid_cap(f'{name}_Eyelid_{side}', center, (rx, ry, rz),
                                  ld['tilt_deg'], ld['coverage_deg'], ld['yaw_deg'],
                                  coll, mats['body'], seed=ld['seed'])
        adopt(lid)

    # ---- soft clay brows (subtle in neutral, expressive when posed) ----------
    for side in ('L', 'R'):
        keys = []
        for (x, z, r_in, r_th) in spec['brows'][side]:
            y = _mask_surface_y(fm, prof, x, z, extra=0.008)
            keys.append((x, y, z, r_th, r_in))
        brow = bw.build_sweep_ellipse(f'{name}_Brow_{side}', keys, coll,
                                      mats['brow'], n_ref=(0.0, 1.0, 0.0),
                                      n_per_seg=10, n_sides=18, wobble=0.03,
                                      seed=121.0 if side == 'L' else 123.0,
                                      noise_low=0.003, noise_fine=0.0015)
        mid = keys[len(keys) // 2]
        brow['pivot'] = (mid[0], mid[1], mid[2])
        adopt(brow)

    # ---- short blunt orange beak + hinged lower mandible --------------------
    beak = bw.build_sweep_ellipse(f'{name}_Beak', spec['beak_keys'], coll,
                                  mats['beak'], n_ref=(1.0, 0.0, 0.0),
                                  n_per_seg=12, n_sides=36, wobble=0.025,
                                  seed=131.0, noise_low=0.006, noise_fine=0.0028,
                                  freq=2.5, bulge_top=0.06, bottom_squash=0.94)
    adopt(beak)
    beak['beak_tail'] = tuple(spec['beak_keys'][4][:3])
    lower = bw.build_sweep_ellipse(f'{name}_BeakLower', spec['beak_lower_keys'],
                                   coll, mats['beak_lower'], n_ref=(1.0, 0.0, 0.0),
                                   n_per_seg=10, n_sides=30, wobble=0.025,
                                   seed=133.0, noise_low=0.005, noise_fine=0.0025,
                                   freq=2.6, bottom_squash=0.95)
    mouth = bw.build_sweep_ellipse(f'{name}_Mouth', spec['mouth_keys'], coll,
                                   mats['mouth'], n_ref=(1.0, 0.0, 0.0),
                                   n_per_seg=8, n_sides=24, wobble=0.02,
                                   seed=135.0, noise_low=0.003, noise_fine=0.0018)
    for ob in (lower, mouth):
        adopt(ob)
    lower['jaw_hinge'] = tuple(spec['jaw_hinge'])
    lower['jaw_tail'] = tuple(spec['beak_lower_keys'][4][:3])

    # ---- separate orange legs + separately modelled webbed feet -------------
    for side in ('L', 'R'):
        lx = spec['legs'][side]['x']
        leg = cs.build_stalk(f'{name}_Leg_{side}',
                             [(lx, 0.120, 0.580, 0.155),
                              (lx, 0.060, 0.460, 0.160),
                              (lx, 0.010, 0.320, 0.155),
                              (lx, -0.020, 0.155, 0.145)],
                             coll, mats['orange'], n_per_seg=8, n_sides=24,
                             seed=spec['legs'][side]['seed'], wobble=0.028,
                             noise_low=0.006, noise_fine=0.0026)
        adopt(leg)
        build_pip_foot(f'{name}_Foot_{side}', spec['feet'][side],
                       spec['foot_shape'], coll, mats['orange'],
                       seed=141.0 if side == 'L' else 143.0)
        foot = coll.objects[f'{name}_Foot_{side}']
        adopt(foot)

    # (the three-lobe tail is fused into Pip_Body above, with smooth tail weights)

    return root, coll


# ---------------------------------------------------------------------------
# Studio, cameras, lighting, render
# ---------------------------------------------------------------------------

def build_studio(scene):
    coll = cs.new_collection('Studio', scene)
    stage_mat = cs.make_studio_material()
    cs.build_cyclorama(coll, stage_mat, floor_r=9.2, cove_r=4.4, height=24.0)
    cs.setup_world(scene, color=(0.012, 0.010, 0.009), strength=0.60)

    key = cs.add_area_light('Light_Key', (-4.6, -6.4, 6.2), (0.0, -0.25, 1.35), coll,
                            energy=1140.0, color=(1.0, 0.87, 0.74), size=5.2)
    fill = cs.add_area_light('Light_Fill', (5.8, -4.8, 3.6), (0.15, -0.3, 1.25), coll,
                             energy=330.0, color=(0.72, 0.83, 1.0), size=5.8)
    rim = cs.add_area_light('Light_Rim', (2.0, 5.8, 5.8), (0.0, 0.0, 1.45), coll,
                            energy=1240.0, color=(1.0, 0.80, 0.62), size=4.2)
    rim2 = cs.add_area_light('Light_RimLeft', (-4.8, 3.8, 4.2), (-0.35, 0.0, 1.25), coll,
                             energy=500.0, color=(0.78, 0.86, 1.0), size=3.6)
    top = cs.add_area_light('Light_TopSoft', (-0.4, -1.4, 8.2), (0.0, -0.25, 1.35), coll,
                            energy=230.0, color=(1.0, 0.94, 0.86), size=5.6)
    lights = {'key': key, 'fill': fill, 'rim': rim, 'rim2': rim2, 'top': top}

    cams = {}
    cams['hero'] = cs.make_camera('Cam_Hero', (3.55, -6.65, 2.55), (0.0, -0.30, 1.28),
                                  coll, lens=62.0, dof_target=(0.0, -0.55, 1.65), fstop=7.1)
    cams['front'] = cs.make_camera('Cam_Front', (0.0, -8.5, 1.28), (0.0, -0.2, 1.28), coll,
                                   ortho=True, ortho_scale=3.85)
    cams['threequarter'] = cs.make_camera('Cam_ThreeQuarter', (5.0, -6.6, 2.70),
                                          (0.0, -0.22, 1.28), coll, ortho=True,
                                          ortho_scale=3.85)
    cams['side'] = cs.make_camera('Cam_Side', (8.5, -0.30, 1.28), (0.0, -0.30, 1.28), coll,
                                  ortho=True, ortho_scale=3.85)
    cams['top'] = cs.make_camera('Cam_Top', (0.0, -0.30, 10.0), (0.0, -0.30, 1.28), coll,
                                 ortho=True, ortho_scale=3.85)
    cams['back'] = cs.make_camera('Cam_Back', (0.0, 8.5, 1.28), (0.0, 0.0, 1.28), coll,
                                  ortho=True, ortho_scale=3.85)
    scene.camera = cams['hero']
    return cams, lights


def build_pip_scene(scene, coll_name=None, root_name=None, asset_id='Pip'):
    """Build Pip (with rig) in an existing scene and stamp copyright metadata."""
    import rig_pip
    root, coll = build_character(PIP, scene, coll_name=coll_name, root_name=root_name)
    arm = rig_pip.build_rig(PIP, coll, root, asset_id)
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
    import rig_pip
    opts = parse_args(sys.argv)
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Pip_Studio'

    root, coll, arm = build_pip_scene(scene)
    cams, lights = build_studio(scene)
    cs.setup_render(scene, samples=128, res=(1500, 1200), exposure=0.18)

    cn.stamp_scene(scene, asset_id='Pip')
    scene['character'] = 'Pip'
    scene['project'] = 'clay-snails'
    scene['license_notice'] = 'See COPYRIGHT.md; commercial use requires prior written permission.'

    # Standalone hero pose is the photo's sitting pose; rig rest stays standing.
    rig_pip.apply_pose(arm, 'sit', frame=1, key=True)

    bpy.context.view_layer.update()
    meshes = [o for o in coll.all_objects if o.type == 'MESH']
    print(f'[pip] built in {time.time() - t0:.1f}s; root={root.name}, '
          f'objects={len(coll.all_objects)}, meshes={len(meshes)}, '
          f'verts={sum(len(o.data.vertices) for o in meshes)}')

    if opts['save']:
        out_blend = opts['out'] or os.path.join(ROOT, 'Pip.blend')
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)
        print(f'[pip] saved {out_blend}')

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

    if render_mode == 'hero':
        cs.render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}pip_hero.png'),
                       res=hero_res, samples=spp_hero)
    else:
        cs.render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}pip_hero.png'),
                       res=hero_res, samples=spp_hero)
        for key in ('front', 'threequarter', 'side', 'top', 'back'):
            cs.render_view(scene, cams[key], os.path.join(renders, f'{prefix}pip_{key}.png'),
                           res=ortho_res, samples=spp_ortho)
        # pose & expression showcase: standing, wobbly mid-step, happy, shy
        poses = [
            ('stand', 'stand', cams['threequarter']),
            ('waddle', 'waddle_mid', cams['hero']),
            ('happy', 'happy', cams['hero']),
            ('shy', 'shy', cams['hero']),
            ('curious', 'curious', cams['hero']),
            ('surprised', 'surprised', cams['hero']),
            ('sleepy', 'sleepy', cams['hero']),
            ('determined', 'determined', cams['hero']),
        ]
        for label, pose_name, cam in poses:
            rig_pip.apply_pose(arm, pose_name, frame=1, key=True)
            cs.render_view(scene, cam, os.path.join(renders, f'{prefix}pip_pose_{label}.png'),
                           res=ortho_res, samples=spp_ortho)
        # restore the sitting hero pose
        rig_pip.apply_pose(arm, 'sit', frame=1, key=True)
    scene.camera = cams['hero']
    print(f'[pip] done in {time.time() - t0:.1f}s')


if __name__ == '__main__':
    main()
