"""Procedural armature rigs for the clay snails Terry and Pedro.

Bones (same names for every snail so animation clips stay reusable):
  body_rear -> body_mid -> body_head          horizontal spine along +X
  shell                                        rigid shell, child of body_rear
  stalk_L_1 -> stalk_L_2 -> eye_L              left eye stalk chain (+Y side)
  stalk_R_1 -> stalk_R_2 -> eye_R              right eye stalk chain (-Y side)

Semantic axes (character space): +X forward, +Y left, +Z up, front is -Y.
  * body bones: local X rotation lifts (+ = head up), local Z turns (+ = toward +Y).
  * stalk bones: `bone_char` rotations rx = lean toward camera (-Y), ry = reach
    forward (+X), rz = twist.
  * eye bones point straight up, so local Y scale squashes the eyeball vertically
    (used for clay-style blinks).
"""
import bpy
import math
from mathutils import Vector


def _clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def _smoothstep(a, b, x):
    if a == b:
        return 0.0 if x < a else 1.0
    t = _clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def _assign_groups(obj, group_pairs):
    """group_pairs: {bone_name: [(vertex_index, weight), ...]} -> vertex groups.

    Weights are quantised to 0.01 and batched so assigning 10k+ verts is fast.
    """
    for bone, pairs in group_pairs.items():
        vg = obj.vertex_groups.new(name=bone)
        buckets = {}
        for idx, w in pairs:
            if w <= 1e-4:
                continue
            q = round(w, 2)
            if q <= 0.0:
                continue
            buckets.setdefault(q, []).append(idx)
        for q, idxs in buckets.items():
            vg.add(idxs, q, 'REPLACE')


def build_snail_rig(spec, coll, root, asset_id):
    """Create and bind the armature for a built Terry/Pedro character."""
    name = spec['name']
    keys = spec['body_keys']
    xmin = keys[0][0]
    xmax = keys[-1][0]
    pivot_z = 0.5 * max(k[3] for k in keys)

    # Joints along the body: rear -> mid -> head (pivots for lean / lift / turn).
    x_head = xmax - 0.56
    x_mid = x_head - 0.72
    x_rear = max(xmin + 0.15, x_mid - 0.85)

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

    add_bone('body_rear', (x_rear, 0.0, pivot_z), (x_mid, 0.0, pivot_z))
    add_bone('body_mid', (x_mid, 0.0, pivot_z), (x_head, 0.0, pivot_z), 'body_rear', True)
    add_bone('body_head', (x_head, 0.0, pivot_z), (xmax, 0.0, pivot_z), 'body_mid', True)

    sh = spec['shell']
    add_bone('shell', (sh['cx'], 0.0, sh['cz']), (sh['cx'], 0.0, sh['cz'] + 0.35), 'body_rear', False)

    stalk_info = {}
    for st in spec['stalks']:
        suffix = st['name'].split('_')[-1]  # 'L' or 'R'
        pts = st['keys']
        mid = len(pts) // 2
        base = Vector(pts[0][:3])
        joint = Vector(pts[mid][:3])
        bcen = Vector(st['ball']['center'])
        add_bone(f'stalk_{suffix}_1', base, joint, 'body_head', False)
        add_bone(f'stalk_{suffix}_2', joint, bcen, f'stalk_{suffix}_1', True)
        add_bone(f'eye_{suffix}', bcen, bcen + Vector((0.0, 0.0, 0.24)), f'stalk_{suffix}_2', False)
        stalk_info[suffix] = (base, bcen)
    bpy.ops.object.mode_set(mode='OBJECT')
    arm['rig_type'] = 'snail'
    arm['asset_id'] = asset_id
    arm['character'] = name

    # ---- body weights: three smooth bands along X ---------------------------
    body = bpy.data.objects[f'{name}_Body']
    pairs = {'body_rear': [], 'body_mid': [], 'body_head': []}
    for v in body.data.vertices:
        x = v.co.x
        w_rear = round(1.0 - _smoothstep(x_mid - 0.28, x_mid + 0.28, x), 2)
        w_head = round(_smoothstep(x_head - 0.30, x_head + 0.30, x), 2)
        w_mid = round(max(0.0, 1.0 - w_rear - w_head), 2)
        # renormalise after quantisation so the weights always sum to 1
        total = w_rear + w_mid + w_head
        if total <= 0.0:
            total = 1.0
        if w_rear > 0:
            pairs['body_rear'].append((v.index, w_rear / total))
        if w_mid > 0:
            pairs['body_mid'].append((v.index, w_mid / total))
        if w_head > 0:
            pairs['body_head'].append((v.index, w_head / total))
    _assign_groups(body, pairs)

    # ---- shell: rigid, follows body_rear ------------------------------------
    shell = bpy.data.objects[f'{name}_Shell']
    _assign_groups(shell, {'shell': [(v.index, 1.0) for v in shell.data.vertices]})

    # ---- stalks and eyeballs -------------------------------------------------
    for suffix, (base, tip) in stalk_info.items():
        stalk = bpy.data.objects[f'{name}_EyeStalk_{suffix}']
        d = tip - base
        l2 = max(1e-9, d.length_squared)
        p1, p2 = [], []
        for v in stalk.data.vertices:
            t = _clamp((v.co - base).dot(d) / l2)
            w2 = round(_smoothstep(0.30, 0.68, t), 2)
            w1 = round(1.0 - w2, 2)
            if w1 > 0:
                p1.append((v.index, w1))
            if w2 > 0:
                p2.append((v.index, w2))
        _assign_groups(stalk, {f'stalk_{suffix}_1': p1, f'stalk_{suffix}_2': p2})

        ball = bpy.data.objects[f'{name}_EyeBall_{suffix}']
        _assign_groups(ball, {f'eye_{suffix}': [(v.index, 1.0) for v in ball.data.vertices]})

    # ---- armature modifiers on every deforming mesh --------------------------
    for obj_name in (f'{name}_Body', f'{name}_Shell', f'{name}_EyeStalk_L',
                     f'{name}_EyeStalk_R', f'{name}_EyeBall_L', f'{name}_EyeBall_R'):
        obj = bpy.data.objects[obj_name]
        mod = obj.modifiers.new('Armature', 'ARMATURE')
        mod.object = arm
        mod.use_vertex_groups = True
    return arm
