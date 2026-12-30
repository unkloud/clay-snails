"""Foot-locked walk baking for Wobble (no sliding, real lift-swing-plant steps).

Runs after the procedural clip has keyed the root, torso, head, flippers and
face at every stop-motion pose.  For each pose it:

  1. computes world-space ankle targets from an alternating step schedule:
     stance = foot planted at a fixed world point (zero drift), swing = smooth
     forward arc with a lifted sole and toe-up pitch;
  2. lowers the `hips` bone just enough that both planted legs can reach their
     targets (which produces a natural down-at-contact / up-at-passing body bob);
  3. solves each `leg_*` rotation so its ankle lands exactly on the target;
  4. counter-rotates each `foot_*` so the clog sole stays flat during stance
     and pitches toe-up during swing.

Everything is baked to CONSTANT pose-bone keys, so the resulting .blend stays
fully editable and needs no IK constraints or external drivers.
"""
import bpy
import math
from mathutils import Vector, Matrix, Euler, Quaternion

import anim_lib

DEFAULTS = {
    'actor': 'wobble',
    'step_period': 0.625,     # seconds per step (one foot)
    'stance_frac': 1.25,      # stance length in units of step_period
    'leg_length': 0.360,      # leg_* bone length (hip -> ankle)
    'ankle_z': 0.260,         # rest ankle height; clog sole sits at z=0
    'step_lift': 0.160,       # swing clearance
    'toe_up_deg': 20.0,       # toe-up pitch during swing
    'max_drop': 0.200,        # pelvis drop limit
    'contact_squash': 0.012,  # tiny extra weight dip at contact
    'lateral': 0.300,         # half stance width in character space
    'stretch_min': 0.55,      # clay squash of the stubby leg (clog compensated)
    'stretch_max': 1.15,
}


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def _foot_schedule(s, cfg, side_idx, speed, duration, root_x0, yaw):
    """Return (target_world, is_stance, swing_w) for one ankle."""
    T = float(cfg['step_period'])
    q_full = s / T - side_idx
    n = math.floor(q_full / 2.0)
    q = q_full - 2.0 * n                       # [0, 2): this foot's gait cycle
    stance_q = float(cfg['stance_frac'])
    stride = speed * T
    plant_s = (2.0 * n + side_idx) * T
    plant_x = root_x0 + speed * plant_s + 0.5 * stance_q * stride

    # lateral foot placement rotated into world space by the root yaw
    sgn = 1.0 if side_idx == 0 else -1.0
    lat = Matrix.Rotation(yaw, 3, 'Z') @ Vector((sgn * float(cfg['lateral']), 0.04, 0.0))
    base_y = lat.y
    lat_x = lat.x

    if q < stance_q:
        return Vector((plant_x + lat_x, base_y, float(cfg['ankle_z']))), True, 0.0
    w = (q - stance_q) / (2.0 - stance_q)
    e = _smooth(w)
    x = plant_x + 2.0 * stride * e
    z = float(cfg['ankle_z']) + float(cfg['step_lift']) * math.sin(math.pi * w)
    return Vector((x + lat_x, base_y, z)), False, w


def _aim_bone(pb, target_arm, stretch):
    """Scale and rotate a pose bone so its tail lands exactly on target_arm."""
    pb.scale = (stretch, stretch, stretch)
    bpy.context.view_layer.update()
    M = pb.matrix.copy()
    head = M.translation
    R_cur = M.to_3x3().normalized()
    desired = (target_arm - head)
    if desired.length < 1e-6:
        return
    desired.normalize()
    local_dir = R_cur.inverted() @ desired
    pb.rotation_quaternion = Vector((0.0, 1.0, 0.0)).rotation_difference(local_dir)


def _level_foot(pb_foot, pb_hips, stretch, swing_w, cfg):
    """Keep the clog flat and unscaled on stance; lift the toe during swing."""
    pb_foot.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
    # cancel the leg's uniform clay squash/stretch so the clog keeps its size
    pb_foot.scale = (1.0 / stretch, 1.0 / stretch, 1.0 / stretch)
    bpy.context.view_layer.update()
    R_foot = pb_foot.matrix.to_3x3().normalized()
    # lock the sole to the armature's rest orientation (world-flat, following
    # only root yaw) so the heel/toe never pivot or skate while planted
    R_des = pb_foot.bone.matrix_local.to_3x3()
    q = (R_foot.inverted() @ R_des).to_quaternion()
    if swing_w > 0.0:
        pitch = math.radians(float(cfg['toe_up_deg'])) * math.sin(math.pi * swing_w)
        q = q @ Euler((-pitch, 0.0, 0.0), 'XYZ').to_quaternion()
    pb_foot.rotation_quaternion = q


def bake_planted_walk(scene, actor_built, cfg_in, pose_frames, fps, duration, travel):
    """Bake foot-locked steps onto the chosen actor's hips/leg/foot bones."""
    cfg = dict(DEFAULTS)
    cfg.update(cfg_in or {})
    actor = next((a for a in actor_built if a['id'] == cfg['actor']), None)
    if actor is None or actor['armature'] is None:
        raise RuntimeError(f"Foot-lock actor {cfg['actor']!r} has no rigged armature")
    arm = actor['armature']
    root = actor['root']
    # the clip parks the root at base_loc - travel/2 at t=0
    root_x0 = actor['base_loc'].x - travel * 0.5
    yaw0 = actor['base_rot'].z
    speed = travel / duration
    arm_inv = arm.matrix_world.inverted()
    L = float(cfg['leg_length'])
    ankle_z = float(cfg['ankle_z'])

    max_err = 0.0
    for f in pose_frames:
        s = (f - 1) / float(fps)
        scene.frame_set(f)
        bpy.context.view_layer.update()

        # world yaw of the root at this pose (base + any clip yaw offset)
        root_yaw = root.rotation_euler.z
        targets = {}
        for side, side_idx in (('L', 0), ('R', 1)):
            targets[side] = _foot_schedule(s, cfg, side_idx, speed, duration,
                                           root_x0, root_yaw)

        # ---- required pelvis drop so both legs can reach their targets ------
        # Driven mainly by the planted foot (keeps it locked), and also by the
        # swinging foot right after toe-off (natural weight shift, no stretch).
        pb_hips = arm.pose.bones['hips']
        pb_hips.location = Vector((0.0, 0.0, 0.0))
        bpy.context.view_layer.update()
        drop = 0.0
        for side in ('L', 'R'):
            tgt, stance, _ = targets[side]
            hip_w = arm.matrix_world @ arm.pose.bones[f'leg_{side}'].head
            dxy = math.hypot(tgt.x - hip_w.x, tgt.y - hip_w.y)
            if dxy >= L * 0.995:
                continue
            need_z = tgt.z + math.sqrt(L * L - dxy * dxy)
            drop = max(drop, hip_w.z - need_z)
        # tiny extra weight dip right after each contact
        T = float(cfg['step_period'])
        contact = max(0.0, 1.0 - abs(((s / T) % 1.0) - 0.06) / 0.12)
        drop = min(float(cfg['max_drop']), max(0.0, drop) +
                   float(cfg['contact_squash']) * contact)
        local_down = pb_hips.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, 0.0, -drop))
        pb_hips.location = local_down
        pb_hips.keyframe_insert('location', frame=f)
        bpy.context.view_layer.update()

        # ---- solve leg + foot bones -----------------------------------------
        arm_inv = arm.matrix_world.inverted()
        for side in ('L', 'R'):
            tgt, stance, w = targets[side]
            pb_leg = arm.pose.bones[f'leg_{side}']
            pb_foot = arm.pose.bones[f'foot_{side}']
            pb_leg.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
            pb_foot.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
            pb_leg.scale = Vector((1.0, 1.0, 1.0))
            pb_foot.scale = Vector((1.0, 1.0, 1.0))
            bpy.context.view_layer.update()
            hip_w = arm.matrix_world @ pb_leg.head
            dist = (tgt - hip_w).length
            stretch = max(float(cfg['stretch_min']),
                          min(float(cfg['stretch_max']), dist / L))
            max_err = max(max_err, abs(dist - L * stretch))
            _aim_bone(pb_leg, arm_inv @ tgt, stretch)
            bpy.context.view_layer.update()
            _level_foot(pb_foot, pb_hips, stretch, 0.0 if stance else w, cfg)
            pb_leg.keyframe_insert('rotation_quaternion', frame=f)
            pb_leg.keyframe_insert('scale', frame=f)
            pb_foot.keyframe_insert('rotation_quaternion', frame=f)
            pb_foot.keyframe_insert('scale', frame=f)

    anim_lib.force_constant_interpolation(arm, f"{cfg['actor']}_FootLock")
    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f'[foot-lock] {len(pose_frames)} poses, step={speed * float(cfg["step_period"]):.3f} BU, '
          f'lift={float(cfg["step_lift"]):.3f} BU, max leg-length compensation={max_err:.4f} BU')
