"""Procedural armature rig for Wobble the clay penguin.

Bones (character space: +X = character's left / viewer's right, -Y = front,
+Z = up; root rests at the origin with the clog soles on z = 0):

  hips -> spine -> chest -> neck -> head      torso + face plate chain
  head children:
    tuft                                      three-curl cowlick
    beak                                      dark hooked upper mandible (with the fish)
      jaw                                     lower mandible + mouth lining + tongue
    glasses                                   separate clay sunglasses prop (worn)
    brow_L, brow_R                            asymmetric clay eyebrows
    eye_L -> lid_L, eye_R -> lid_R            googly eyes (scale eye for blinks)
  chest children:
    flipper_L_upper -> flipper_L_lower       fused akimbo flipper paddle (no hands)
    flipper_R_upper -> flipper_R_lower       (body + flippers are one fused skin)
  hips children:
    tail                                      three-feather tail fan
    leg_L -> foot_L, leg_R -> foot_R          stubby legs + rigid clogs

`eye_L/eye_R` bones point forward (-Y): their local Z is world +Z, so scaling
local Z squashes an eye vertically for a clay blink while local X widens it.
"""
import bpy
import math
from mathutils import Vector, Matrix

from rig_snails import _assign_groups, _smoothstep, _clamp


TORSO_BONES = ('hips', 'spine', 'chest', 'neck', 'head')
TORSO_CUTS = ((1.12, 0.26), (1.62, 0.26), (2.12, 0.22), (2.38, 0.18))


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
        q = [round(w, 2) for w in _torso_ws(v.co.z)]
        total = sum(q)
        if total <= 0.0:
            q = [1.0, 0.0, 0.0, 0.0, 0.0]
            total = 1.0
        for b, w in zip(TORSO_BONES, q):
            if w > 0.0:
                buckets[b].append((v.index, w / total))
    return buckets


def _spline5(keys, n_per_seg):
    out = []
    pts = [tuple(k) for k in keys]
    for i in range(len(pts) - 1):
        p0, p1 = pts[max(i - 1, 0)], pts[i]
        p2, p3 = pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for s_i in range(n_per_seg):
            t = s_i / n_per_seg
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2.0 * p1[k]) + (-p0[k] + p2[k]) * t +
                       (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2 +
                       (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3)
                for k in range(5)))
    out.append(pts[-1])
    return out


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
    """Weights for the fused body + flippers mesh.

    Torso weights follow Z as before.  Near each fused shoulder the weight
    blends smoothly from the torso chain into `flipper_*_upper`, and along the
    flipper from upper to lower around the elbow.  This lets the one-piece clay
    skin stretch and bend at the shoulder with no seam or gap.
    """
    paths = _flipper_paths(spec)
    flipper_bones = ('flipper_L_upper', 'flipper_L_lower',
                     'flipper_R_upper', 'flipper_R_lower')
    buckets = {b: [] for b in list(TORSO_BONES) + list(flipper_bones)}
    for v in obj.data.vertices:
        p = v.co
        tw = _torso_ws(p.z)
        arms = {}
        for side, sgn in (('L', 1.0), ('R', -1.0)):
            if p.x * sgn < 0.24 or p.z < 0.95 or p.z > 2.50:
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
            near = 1.0 - _smoothstep(r * 1.45, r * 2.30, d)
            if near <= 0.0:
                continue
            w_arm = near * _smoothstep(-0.08, 0.28, u)
            if w_arm <= 0.001:
                continue
            frac = _clamp(u / total)
            w_lo = _smoothstep(0.27, 0.63, frac)
            arms[side] = (w_arm * (1.0 - w_lo), w_arm * w_lo)
        arm_total = sum(a + b for a, b in arms.values())
        if arm_total > 1.0:
            sc = 1.0 / arm_total
            arms = {sd: (a * sc, b * sc) for sd, (a, b) in arms.items()}
            arm_total = 1.0
        torso_scale = 1.0 - arm_total
        float_ws = {b: torso_scale * tw[i] for i, b in enumerate(TORSO_BONES)}
        for side, (wu, wl) in arms.items():
            float_ws[f'flipper_{side}_upper'] = wu
            float_ws[f'flipper_{side}_lower'] = wl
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


def _assign_groups_fine(obj, buckets, step=0.002):
    """Like rig_snails._assign_groups, but with 0.002 buckets for dense fused meshes.

    Coarse 0.01 weight buckets make dense voxel-remeshed shoulders crease in
    visible bands while the flipper rotates; 0.002 keeps the blend smooth.
    """
    for bone, pairs in buckets.items():
        vg = obj.vertex_groups.new(name=bone)
        grouped = {}
        for idx, w in pairs:
            q = round(w / step) * step
            if q <= 0.0:
                continue
            grouped.setdefault(round(q, 3), []).append(idx)
        for q, idxs in grouped.items():
            vg.add(idxs, min(1.0, q), 'REPLACE')


def build_wobble_rig(spec, coll, root, asset_id):
    """Create the armature and vertex-group binding for a built Wobble character."""
    name = spec['name']
    by_name = {o.name: o for o in coll.objects if o.type == 'MESH'}

    def want(obj_name):
        obj = by_name.get(obj_name)
        if obj is None:
            raise RuntimeError(f'[wobble rig] missing mesh object {obj_name!r}')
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
    add_bone('hips', (0.0, 0.0, 0.78), (0.0, 0.0, 1.12))
    add_bone('spine', (0.0, 0.0, 1.12), (0.0, 0.0, 1.62), 'hips', True)
    add_bone('chest', (0.0, 0.0, 1.62), (0.0, 0.0, 2.12), 'spine', True)
    add_bone('neck', (0.0, 0.0, 2.12), (0.0, 0.0, 2.40), 'chest', True)
    add_bone('head', (0.0, 0.0, 2.40), (0.0, 0.0, 3.10), 'neck', True)

    # ---- head accessories ----------------------------------------------------
    add_bone('tuft', (0.0, 0.04, 3.06), (0.03, 0.01, 3.36), 'head')
    beak_obj = want(f'{name}_Beak')
    add_bone('beak', spec['beak_keys'][0][:3], tuple(beak_obj['beak_tail']), 'head')
    lower_obj = want(f'{name}_BeakLower')
    add_bone('jaw', tuple(lower_obj['jaw_hinge']), tuple(lower_obj['jaw_tail']), 'beak')

    for side, sgn in (('L', 1.0), ('R', -1.0)):
        eye = want(f'{name}_Eye_{side}')
        c = Vector(eye['pivot'])
        add_bone(f'eye_{side}', c, c + Vector((0.0, -0.24, 0.0)), 'head')
        add_bone(f'lid_{side}', c, c + Vector((0.0, 0.0, 0.20)), f'eye_{side}')
        brow = want(f'{name}_Brow_{side}')
        bp = Vector(brow['pivot'])
        add_bone(f'brow_{side}', bp, bp + Vector((0.16 * sgn, 0.0, 0.02)), 'head')

    fish = spec['fish']
    fc = Vector(fish['body_center'])
    add_bone('fish', fc, fc + Vector((-0.18, 0.0, 0.09)), 'beak')

    # Wobble's sunglasses: a separate prop assembly rigidly following this bone
    from sunglasses_studio import SUNGLASSES
    g0 = Vector(SUNGLASSES['wear_origin'])
    add_bone('glasses', g0, g0 + Vector((0.26, 0.0, 0.0)), 'head')

    # ---- flippers, legs, feet -------------------------------------------------
    for side, sgn in (('L', 1.0), ('R', -1.0)):
        keys = spec['flippers'][side]
        sh = Vector(keys[0][:3])
        elbow = Vector(keys[2][:3])
        tip = Vector(keys[-1][:3])
        add_bone(f'flipper_{side}_upper', sh, elbow, 'chest')
        add_bone(f'flipper_{side}_lower', elbow, tip, f'flipper_{side}_upper', True)

        leg_top = Vector((spec['legs'][side]['x'], 0.035, 0.620))
        ankle = Vector((spec['legs'][side]['x'], 0.040, 0.260))
        add_bone(f'leg_{side}', leg_top, ankle, 'hips')
        foot = spec['feet'][side]
        yaw = math.radians(foot['yaw_deg'])
        toe = Matrix.Rotation(yaw, 3, 'Z') @ Vector((0.0, -0.34 * foot['scale'], -0.14))
        add_bone(f'foot_{side}', ankle, ankle + toe, f'leg_{side}', True)

    add_bone('tail', (0.0, 0.40, 0.66), (0.0, 0.82, 0.86), 'hips')

    bpy.ops.object.mode_set(mode='OBJECT')
    arm['rig_type'] = 'penguin'
    arm['asset_id'] = asset_id
    arm['character'] = name

    # ---- vertex groups + armature modifiers ----------------------------------
    def bind(obj, pairs):
        _assign_groups(obj, pairs)
        mod = obj.modifiers.new('Armature', 'ARMATURE')
        mod.object = arm
        mod.use_vertex_groups = True

    def bind_rigid(obj, bone):
        bind(obj, {bone: _rigid_pairs(obj)})

    # torso + fused flippers: one continuous skin; the two belly panels stay torso-only
    body_obj = want(f'{name}_Body')
    _assign_groups_fine(body_obj, _body_pairs(body_obj, spec))
    mod_body = body_obj.modifiers.new('Armature', 'ARMATURE')
    mod_body.object = arm
    mod_body.use_vertex_groups = True
    mod_body.use_deform_preserve_volume = True
    for obj_name in (f'{name}_Belly_L', f'{name}_Belly_R'):
        bind(want(obj_name), _torso_pairs(want(obj_name)))

    # rigid face plate parts
    bind_rigid(want(f'{name}_FaceMask'), 'head')
    for side in ('L', 'R'):
        for part in ('Eye', 'Pupil', 'Glint'):
            bind_rigid(want(f'{name}_{part}_{side}'), f'eye_{side}')
        bind_rigid(want(f'{name}_Eyelid_{side}'), f'lid_{side}')
        bind_rigid(want(f'{name}_Brow_{side}'), f'brow_{side}')
    for ti in range(len(spec['tufts'])):
        bind_rigid(want(f'{name}_Tuft_{ti + 1}'), 'tuft')
    bind_rigid(want(f'{name}_Beak'), 'beak')
    for part in ('BeakLower', 'Mouth', 'Tongue'):
        bind_rigid(want(f'{name}_{part}'), 'jaw')
    for suffix in ('Body', 'TailUpper', 'TailLower', 'Eye', 'Pupil'):
        bind_rigid(want(f'{name}_Fish_{suffix}'), 'fish')

    for obj in coll.objects:
        if obj.type != 'MESH':
            continue
        n = obj.name
        if n.startswith(f'{name}_Sunglasses'):
            bind_rigid(obj, 'glasses')
        elif n.startswith(f'{name}_Clog'):
            side = 'L' if '_L' in n else 'R'
            bind_rigid(obj, f'foot_{side}')
        elif n.startswith(f'{name}_Leg_'):
            side = 'L' if n.endswith('_L') else 'R'
            bind_rigid(obj, f'leg_{side}')
        elif n.startswith(f'{name}_Tail_'):
            bind_rigid(obj, 'tail')

    # Every mesh must have been bound; catch spelling drift early.
    for obj in coll.objects:
        if obj.type == 'MESH' and not any(m.type == 'ARMATURE' for m in obj.modifiers):
            raise RuntimeError(f'[wobble rig] mesh was not bound to the rig: {obj.name}')
    return arm
