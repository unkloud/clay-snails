"""Procedural armature rig + pose presets for Pip the round clay penguin.

Character space: +X = character's left (viewer's right), -Y = front (camera
side), +Z = up; root empty at the origin with the orange foot soles on z = 0.

Bones (rest pose = standing; `apply_pose(arm, 'sit')` gives the photo's sitting
pose while keeping the armature rest clean for `walk_ik.py`):

  hips -> spine -> chest -> neck -> head          torso + face chain
    head -> beak -> jaw                            short orange beak / chirp
    head -> eye_L -> iris_L -> (glints), lid_L, brow_L
    head -> eye_R -> iris_R -> (glints), lid_R, brow_R
  chest -> flipper_L_upper -> flipper_L_lower      fused hanging flippers
  chest -> flipper_R_upper -> flipper_R_lower
  hips -> leg_L -> foot_L, leg_R -> foot_R         separate legs + orange feet
  hips -> tail                                     tiny three-lobe tail

`eye_*` / `iris_*` / `lid_*` bones point forward (-Y), so their local Z is
world +Z: scaling local Z squashes an eye vertically for a clay blink; rotating
`iris_*` shifts the dark iris + glints for cute eye contact without deforming
the white sclera.
"""
import bpy
import math
from mathutils import Vector, Euler, Quaternion, Matrix

from rig_snails import _assign_groups, _smoothstep, _clamp
from rig_wobble import _assign_groups_fine, _spline5

TORSO_BONES = ('hips', 'spine', 'chest', 'neck', 'head')
# smooth Z cut points for Pip's squatter body
TORSO_CUTS = ((0.74, 0.22), (1.12, 0.22), (1.56, 0.20), (1.78, 0.16))


def _torso_ws(z):
    cuts = [_smoothstep(b - hw, b + hw, z) for b, hw in TORSO_CUTS]
    ws, prev = [], 1.0
    for c in cuts:
        ws.append(prev * (1.0 - c))
        prev *= c
    ws.append(prev)
    return ws


def _torso_pairs(obj):
    buckets = {b: [] for b in TORSO_BONES}
    for v in obj.data.vertices:
        q = [round(w, 3) for w in _torso_ws(v.co.z)]
        total = sum(q)
        if total <= 0.0:
            q = [1.0, 0.0, 0.0, 0.0, 0.0]
            total = 1.0
        for b, w in zip(TORSO_BONES, q):
            if w > 0.0:
                buckets[b].append((v.index, w / total))
    return buckets


def _flipper_paths(spec):
    paths = {}
    for side in ('L', 'R'):
        chain = _spline5(spec['flippers'][side], 6)
        centers = [Vector(p[:3]) for p in chain]
        radii = [max(0.03, p[3], p[4]) for p in chain]
        us = [0.0]
        for i in range(1, len(centers)):
            us.append(us[-1] + (centers[i] - centers[i - 1]).length)
        paths[side] = (centers, radii, us, max(1e-6, us[-1]))
    return paths


def _body_pairs(obj, spec):
    """Fine-bucket weights for the fused body + flippers skin."""
    paths = _flipper_paths(spec)
    flipper_bones = ('flipper_L_upper', 'flipper_L_lower',
                     'flipper_R_upper', 'flipper_R_lower')
    buckets = {b: [] for b in list(TORSO_BONES) + list(flipper_bones) + ['tail']}
    for v in obj.data.vertices:
        p = v.co
        tw = _torso_ws(p.z)
        arms = {}
        for side, sgn in (('L', 1.0), ('R', -1.0)):
            if p.x * sgn < 0.20 or p.z < 0.35 or p.z > 1.90:
                continue
            centers, radii, us, total = paths[side]
            best = None
            for k in range(len(centers) - 1):
                a, b = centers[k], centers[k + 1]
                ab = b - a
                L2 = ab.length_squared
                if L2 < 1e-12:
                    continue
                t = _clamp((p - a).dot(ab) / L2)
                q = a + ab * t
                d2 = (p - q).length_squared
                if best is None or d2 < best[0]:
                    r = radii[k] * (1.0 - t) + radii[k + 1] * t
                    best = (d2, us[k] + t * (us[k + 1] - us[k]), r)
            if best is None:
                continue
            d2, u, r = best
            d = math.sqrt(max(0.0, d2))
            near = 1.0 - _smoothstep(r * 1.30, r * 2.45, d)
            if near <= 0.0:
                continue
            w_arm = near * _smoothstep(-0.12, 0.34, u)
            if w_arm <= 0.001:
                continue
            frac = _clamp(u / total)
            w_lo = _smoothstep(0.28, 0.64, frac)
            arms[side] = (w_arm * (1.0 - w_lo), w_arm * w_lo)
        arm_total = sum(a + b for a, b in arms.values())
        if arm_total > 1.0:
            sc = 1.0 / arm_total
            arms = {sd: (a * sc, b * sc) for sd, (a, b) in arms.items()}
            arm_total = 1.0
        # fused tail: smoothly hand off from the hips/torso across the lower back
        w_tail = 0.0
        if p.y > 0.50 and 0.20 < p.z < 0.72 and abs(p.x) < 0.34:
            u = (p.y - 0.560) / (0.930 - 0.560)
            w_tail = _smoothstep(0.10, 0.72, u) * (1.0 - _smoothstep(0.24, 0.34, abs(p.x)))
        non_tail = max(0.0, 1.0 - w_tail)
        torso_scale = non_tail * (1.0 - arm_total)
        float_ws = {b: torso_scale * tw[i] for i, b in enumerate(TORSO_BONES)}
        for side, (wu, wl) in arms.items():
            float_ws[f'flipper_{side}_upper'] = non_tail * wu
            float_ws[f'flipper_{side}_lower'] = non_tail * wl
        if w_tail > 0.0005:
            float_ws['tail'] = w_tail
        items = [(b, w) for b, w in float_ws.items() if w > 0.0005]
        total_w = sum(w for _, w in items)
        if total_w <= 0.0:
            items = [('hips', 1.0)]
            total_w = 1.0
        for b, w in items:
            buckets[b].append((v.index, w / total_w))
    return buckets


def _rigid_pairs(obj):
    return [(v.index, 1.0) for v in obj.data.vertices]


def build_rig(spec, coll, root, asset_id):
    """Create Pip's armature and vertex-group binding."""
    name = spec['name']
    by_name = {o.name: o for o in coll.objects if o.type == 'MESH'}

    def want(obj_name):
        obj = by_name.get(obj_name)
        if obj is None:
            raise RuntimeError(f'[pip rig] missing mesh object {obj_name!r}')
        return obj

    arm_data = bpy.data.armatures.new(f'{asset_id}_rig_data')
    arm = bpy.data.objects.new(f'{asset_id}_rig', arm_data)
    coll.objects.link(arm)
    arm.parent = root
    arm.show_in_front = True

    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def add_bone(bname, head, tail, parent=None, connect=False):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.roll = 0.0
        if parent is not None:
            b.parent = eb[parent]
            b.use_connect = connect
        return b

    # ---- torso chain ---------------------------------------------------------
    add_bone('hips', (0.0, 0.0, 0.36), (0.0, 0.0, 0.74))
    add_bone('spine', (0.0, 0.0, 0.74), (0.0, 0.0, 1.12), 'hips', True)
    add_bone('chest', (0.0, 0.0, 1.12), (0.0, 0.0, 1.56), 'spine', True)
    add_bone('neck', (0.0, 0.0, 1.56), (0.0, 0.0, 1.78), 'chest', True)
    add_bone('head', (0.0, 0.0, 1.78), (0.0, 0.0, 2.48), 'neck', True)

    # ---- face: beak, eyes, irises, lids, brows ------------------------------
    beak = want(f'{name}_Beak')
    add_bone('beak', spec['beak_keys'][0][:3], tuple(beak['beak_tail']), 'head')
    lower = want(f'{name}_BeakLower')
    add_bone('jaw', tuple(lower['jaw_hinge']), tuple(lower['jaw_tail']), 'beak')

    for side, sgn in (('L', 1.0), ('R', -1.0)):
        eye = want(f'{name}_Eye_{side}')
        c = Vector(eye['pivot'])
        add_bone(f'eye_{side}', c, c + Vector((0.0, -0.24, 0.0)), 'head')
        add_bone(f'iris_{side}', c, c + Vector((0.0, -0.20, 0.0)), f'eye_{side}')
        add_bone(f'lid_{side}', c, c + Vector((0.0, 0.0, 0.20)), f'eye_{side}')
        brow = want(f'{name}_Brow_{side}')
        bp = Vector(brow['pivot'])
        add_bone(f'brow_{side}', bp, bp + Vector((0.16 * sgn, 0.0, 0.02)), 'head')

    # ---- flippers (fused into the body), legs, separate feet, tail -----------
    for side in ('L', 'R'):
        keys = spec['flippers'][side]
        sh = Vector(keys[0][:3])
        elbow = Vector(keys[2][:3])
        tip = Vector(keys[-1][:3])
        add_bone(f'flipper_{side}_upper', sh, elbow, 'chest')
        add_bone(f'flipper_{side}_lower', elbow, tip, f'flipper_{side}_upper', True)

        foot = spec['feet'][side]
        ankle = Vector((foot['x'], foot['y'], foot['z']))
        hip = Vector((spec['legs'][side]['x'], 0.060, 0.550))
        add_bone(f'leg_{side}', hip, ankle, 'hips')
        yaw = math.radians(foot['yaw_deg'])
        toe = Matrix.Rotation(yaw, 3, 'Z') @ Vector((0.0, -0.42 * foot['scale'], -0.015))
        add_bone(f'foot_{side}', ankle, ankle + toe, f'leg_{side}', True)

    add_bone('tail', (0.0, 0.560, 0.400), (0.0, 0.930, 0.505), 'hips')

    bpy.ops.object.mode_set(mode='OBJECT')
    arm['rig_type'] = 'penguin_pip'
    arm['asset_id'] = asset_id
    arm['character'] = name

    # ---- vertex groups + armature modifiers ---------------------------------
    def bind(obj, pairs):
        _assign_groups(obj, pairs)
        mod = obj.modifiers.new('Armature', 'ARMATURE')
        mod.object = arm
        mod.use_vertex_groups = True

    def bind_rigid(obj, bone):
        bind(obj, {bone: _rigid_pairs(obj)})

    body_obj = want(f'{name}_Body')
    _assign_groups_fine(body_obj, _body_pairs(body_obj, spec), step=0.002)
    mod_body = body_obj.modifiers.new('Armature', 'ARMATURE')
    mod_body.object = arm
    mod_body.use_vertex_groups = True
    mod_body.use_deform_preserve_volume = True
    belly_obj = want(f'{name}_Belly')
    bind(belly_obj, _torso_pairs(belly_obj))

    bind_rigid(want(f'{name}_FaceMask'), 'head')
    for side in ('L', 'R'):
        bind_rigid(want(f'{name}_Eye_{side}'), f'eye_{side}')
        for gi in (1, 2):
            bind_rigid(want(f'{name}_Glint{gi}_{side}'), f'iris_{side}')
        bind_rigid(want(f'{name}_Iris_{side}'), f'iris_{side}')
        bind_rigid(want(f'{name}_Eyelid_{side}'), f'lid_{side}')
        bind_rigid(want(f'{name}_Brow_{side}'), f'brow_{side}')
        bind_rigid(want(f'{name}_Leg_{side}'), f'leg_{side}')
        bind_rigid(want(f'{name}_Foot_{side}'), f'foot_{side}')
    bind_rigid(want(f'{name}_Beak'), 'beak')
    for part in ('BeakLower', 'Mouth'):
        bind_rigid(want(f'{name}_{part}'), 'jaw')

    for obj in coll.objects:
        if obj.type == 'MESH' and not any(m.type == 'ARMATURE' for m in obj.modifiers):
            raise RuntimeError(f'[pip rig] mesh was not bound to the rig: {obj.name}')
    return arm


# ---------------------------------------------------------------------------
# Pose presets (character-space rotation in degrees)
# ---------------------------------------------------------------------------

def _char_q(arm, bn, rx=0.0, ry=0.0, rz=0.0):
    """Character-space rotation expressed in the pose bone's local frame."""
    R = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), 'XYZ').to_matrix()
    rest = arm.data.bones[bn].matrix_local.to_3x3()
    return (rest.inverted() @ R @ rest).to_quaternion()


def _pose_specs():
    """Named pose dictionaries consumed by `apply_pose`."""
    sit = {
        'hips_loc': (0.0, 0.0, -0.060),
        # slide the short orange legs forward out of the lower belly so the
        # plump feet sit proud of it (the long stub tops stay embedded inside)
        'leg_loc': (0.0, -0.340, 0.060),
        'bones': {
            'leg_L': (-8.0, 0.0, 0.0), 'leg_R': (-8.0, 0.0, 0.0),
            'foot_L': (-37.0, 0.0, 0.0), 'foot_R': (-37.0, 0.0, 0.0),
            'flipper_L_upper': (0.0, 4.0, -4.0), 'flipper_L_lower': (0.0, -3.0, 0.0),
            'flipper_R_upper': (0.0, -4.0, 4.0), 'flipper_R_lower': (0.0, 3.0, 0.0),
            'head': (2.0, 0.0, 0.0),
        },
    }

    def derive(base, brow_loc=(0.0, 0.0), **overrides):
        """Inherit a base pose and add character-space rotations / brow lifts."""
        out = {'hips_loc': base['hips_loc'], 'leg_loc': base.get('leg_loc', (0, 0, 0)),
               'brow_loc_L': (0.0, 0.0, brow_loc[0]),
               'brow_loc_R': (0.0, 0.0, brow_loc[1]),
               'bones': dict(base['bones'])}
        for bn, rot in overrides.items():
            cur = out['bones'].get(bn, (0.0, 0.0, 0.0))
            out['bones'][bn] = (cur[0] + rot[0], cur[1] + rot[1], cur[2] + rot[2])
        return out

    return {
        'stand': {'hips_loc': (0.0, 0.0, 0.0), 'leg_loc': (0.0, 0.0, 0.0),
                  'brow_loc_L': (0.0, 0.0, 0.0), 'brow_loc_R': (0.0, 0.0, 0.0),
                  'bones': {}},
        'sit': derive(sit, brow_loc=(0.012, 0.012),
                      brow_L=(-2.0, 0.0, 0.0), brow_R=(2.0, 0.0, 0.0)),
        'waddle_mid': {
            'hips_loc': (0.0, 0.0, -0.025), 'leg_loc': (0.0, 0.0, 0.0),
            'brow_loc_L': (0.0, 0.0, 0.030), 'brow_loc_R': (0.0, 0.0, 0.018),
            'bones': {
                'hips': (0.0, 4.0, 4.0), 'spine': (0.0, -3.0, -3.0),
                'chest': (0.0, 2.0, 2.0), 'head': (1.0, -6.0, -4.0),
                'leg_L': (-20.0, 0.0, 0.0), 'leg_R': (16.0, 0.0, 0.0),
                'foot_L': (20.0, 0.0, 0.0), 'foot_R': (-16.0, 0.0, 0.0),
                'flipper_L_upper': (0.0, -16.0, 6.0), 'flipper_L_lower': (0.0, 6.0, 0.0),
                'flipper_R_upper': (0.0, 18.0, -6.0), 'flipper_R_lower': (0.0, -6.0, 0.0),
                'tail': (0.0, 0.0, 8.0),
                'iris_L': (0.0, 0.0, 5.0), 'iris_R': (0.0, 0.0, 5.0),
                'brow_L': (-6.0, 0.0, 0.0), 'brow_R': (6.0, 0.0, 0.0),
            },
        },
        'happy': derive(sit, brow_loc=(0.032, 0.032),
                        head=(-8.0, 0.0, 5.0),
                        jaw=(16.0, 0.0, 0.0),
                        flipper_L_upper=(0.0, -30.0, 8.0),
                        flipper_R_upper=(0.0, 30.0, -8.0),
                        brow_L=(-7.0, 0.0, 0.0), brow_R=(7.0, 0.0, 0.0),
                        tail=(0.0, 0.0, 12.0)),
        'shy': derive(sit, brow_loc=(0.022, 0.022),
                      head=(14.0, -6.0, -10.0),
                      flipper_L_upper=(0.0, 12.0, -8.0),
                      flipper_R_upper=(0.0, -12.0, 8.0),
                      iris_L=(10.0, 0.0, 0.0), iris_R=(10.0, 0.0, 0.0),
                      brow_L=(8.0, 0.0, 0.0), brow_R=(-8.0, 0.0, 0.0)),
        'surprised': derive(sit, brow_loc=(0.036, 0.036),
                            head=(-12.0, 0.0, 0.0),
                            jaw=(22.0, 0.0, 0.0),
                            flipper_L_upper=(0.0, -24.0, 0.0),
                            flipper_R_upper=(0.0, 24.0, 0.0),
                            brow_L=(-9.0, 0.0, 0.0), brow_R=(9.0, 0.0, 0.0)),
        'sleepy': derive(sit, brow_loc=(-0.014, -0.014),
                         head=(16.0, 5.0, 0.0),
                         lid_L=(42.0, 0.0, 0.0), lid_R=(42.0, 0.0, 0.0),
                         brow_L=(5.0, 0.0, 0.0), brow_R=(-5.0, 0.0, 0.0),
                         iris_L=(8.0, 0.0, 0.0), iris_R=(8.0, 0.0, 0.0)),
        'curious': derive(sit, brow_loc=(0.032, 0.008),
                          head=(-4.0, -6.0, 12.0),
                          iris_L=(-5.0, 0.0, 8.0), iris_R=(-5.0, 0.0, 8.0),
                          brow_L=(-7.0, 0.0, 0.0), brow_R=(4.0, 0.0, 0.0),
                          flipper_L_upper=(0.0, -8.0, 0.0)),
        'determined': derive(sit, brow_loc=(-0.010, -0.010),
                             head=(4.0, 0.0, 0.0),
                             jaw=(-4.0, 0.0, 0.0),
                             flipper_L_upper=(0.0, -18.0, 0.0),
                             flipper_R_upper=(0.0, 18.0, 0.0),
                             brow_L=(12.0, 0.0, 0.0), brow_R=(-12.0, 0.0, 0.0)),
    }


def _set_bone_world_offset(arm, bn, offset):
    """Set a pose bone's local `location` from an armature-space XYZ offset."""
    pb = arm.pose.bones[bn]
    rest = pb.bone.matrix_local.to_3x3()
    pb.location = rest.inverted() @ Vector(offset)


def set_location_offsets(arm, name, frame=None, key=True):
    """Apply only a named pose's hips/leg location offsets (for animation clips)."""
    spec = _pose_specs()[name]
    _set_bone_world_offset(arm, 'hips', spec.get('hips_loc', (0.0, 0.0, 0.0)))
    leg_off = spec.get('leg_loc', (0.0, 0.0, 0.0))
    for side in ('L', 'R'):
        _set_bone_world_offset(arm, f'leg_{side}', leg_off)
    if key:
        f = 1 if frame is None else frame
        arm.pose.bones['hips'].keyframe_insert('location', frame=f)
        for side in ('L', 'R'):
            arm.pose.bones[f'leg_{side}'].keyframe_insert('location', frame=f)


def set_brow_offsets(arm, dz_l, dz_r, frame=None, key=True):
    """Raise/lower each clay brow in armature-space Z for an expression pose."""
    _set_bone_world_offset(arm, 'brow_L', (0.0, 0.0, dz_l))
    _set_bone_world_offset(arm, 'brow_R', (0.0, 0.0, dz_r))
    if key:
        f = 1 if frame is None else frame
        arm.pose.bones['brow_L'].keyframe_insert('location', frame=f)
        arm.pose.bones['brow_R'].keyframe_insert('location', frame=f)


def apply_pose(arm, name, frame=None, key=False):
    """Apply a named pose to Pip's rig; optionally bake CONSTANT keys on `frame`."""
    poses = _pose_specs()
    if name not in poses:
        raise SystemExit(f'Unknown Pip pose {name!r}; choose from {sorted(poses)}')
    spec = poses[name]

    # reset everything cleanly first
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = Vector((1.0, 1.0, 1.0))
        pb.location = Vector((0.0, 0.0, 0.0))

    set_location_offsets(arm, name, frame=None, key=False)
    set_brow_offsets(arm, spec.get('brow_loc_L', (0, 0, 0))[2],
                     spec.get('brow_loc_R', (0, 0, 0))[2], frame=None, key=False)
    for bn, (rx, ry, rz) in spec['bones'].items():
        if bn in arm.pose.bones:
            arm.pose.bones[bn].rotation_quaternion = _char_q(arm, bn, rx, ry, rz)
    bpy.context.view_layer.update()

    if key:
        f = 1 if frame is None else frame
        for pb in arm.pose.bones:
            pb.keyframe_insert('rotation_quaternion', frame=f)
            pb.keyframe_insert('scale', frame=f)
            pb.keyframe_insert('location', frame=f)
        from anim_lib import force_constant_interpolation
        force_constant_interpolation(arm, f'Pip_{name}')
