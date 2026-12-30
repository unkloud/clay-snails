"""Procedural armature rig for the clay snowman + his independent hat and scarf.

Character space: +X = snowman's left (viewer's right), -Y = front (camera),
+Z = up; the root empty is at the origin and the rounded base of the snowball
body rests on z = 0.

Bones (17 total on the cute Snowman, 15 on Shadow):

  body                                   snowball body (root bone)
    head                                 snowball head + face features
      nose                               orange carrot nose
      eye_L, eye_R                       half-embedded obsidian marble eyes
      hat                                red Santa-hat cone + rolled white brim
        hat_pom                          white pom-pom (and the cone's floppy tip)
    scarf                                wrap loop (independent prop root)
      scarf_tail_01 -> 02 -> 03 -> 04 -> 05   long front tail chain
      scarf_end_01  -> 02  -> 03  -> 04       free side/back tail chain

The hat and scarf meshes are separate rigid/weighted pieces, never fused into
the snowball, so hiding `Snowman_Hat*` removes the whole hat and hiding
`Snowman_Scarf_*` reveals the bare neck.  Shadow has no hat bones.
"""
import bpy
import math
from mathutils import Vector

from rig_snails import _assign_groups


def _rigid_pairs(obj):
    return [(v.index, 1.0) for v in obj.data.vertices]


def build_rig(spec, coll, root, asset_id):
    import rig_scarf
    name = spec['name']
    by_name = {o.name: o for o in coll.objects if o.type == 'MESH'}

    def want(obj_name):
        obj = by_name.get(obj_name)
        if obj is None:
            raise RuntimeError(f'[snowman rig] missing mesh object {obj_name!r}')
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

    # ---- body -> head -> nose / eyes (marble domes or button pairs) ----------
    add_bone('body', (0.0, 0.0, 0.14), (0.0, 0.0, 1.40))
    add_bone('head', (0.0, 0.0, 1.40), (0.0, 0.0, 2.62), 'body', True)

    nose = want(f'{name}_Nose')
    add_bone('nose', tuple(nose['nose_root']), tuple(nose['nose_tip']), 'head')

    eye_style = spec.get('eye_style', 'marble')
    eye_objs = {}
    for side in ('L', 'R'):
        eye = want(f'{name}_Eye_{side}' if eye_style == 'marble' else f'{name}_EyeButton_{side}')
        eye_objs[side] = eye
        pivot = Vector(eye['pivot'])
        axis = Vector(eye['axis']).normalized()
        add_bone(f'eye_{side}', tuple(pivot), tuple(pivot + axis * 0.24), 'head')

    # ---- optional independent Santa hat rig (cute Snowman only) --------------
    hat_objs = {}
    if spec.get('hat'):
        hat = want(f'{name}_Hat')
        brim = want(f'{name}_HatBrim')
        pom = want(f'{name}_HatPom')
        spine = spec['hat']['spine']
        add_bone('hat', tuple(spine[0][:3]), tuple(spine[5][:3]), 'head')
        add_bone('hat_pom', tuple(spine[-1][:3]), tuple(spec['hat']['pom']['center']), 'hat')
        hat_objs = {'cone': hat, 'brim': brim, 'pom': pom}

    # ---- independent scarf prop rig (cute / lowered dark placement) ----------
    placement = spec.get('scarf_placement', 'worn')
    rig_scarf.add_scarf_bones(add_bone, placement, parent='body')

    bpy.ops.object.mode_set(mode='OBJECT')
    arm['rig_type'] = 'snowman'
    arm['asset_id'] = asset_id
    arm['character'] = name
    arm['variant'] = spec.get('variant', 'cute')
    arm['scarf_prefix'] = f'{name}_Scarf'
    arm['scarf_prop'] = 'prop_scarf'
    arm['hat_prefix'] = f'{name}_Hat' if hat_objs else ''

    # ---- vertex groups + armature modifiers ---------------------------------
    def bind(obj, pairs):
        _assign_groups(obj, pairs)
        mod = obj.modifiers.new('Armature', 'ARMATURE')
        mod.object = arm
        mod.use_vertex_groups = True

    def bind_rigid(obj, bone):
        bind(obj, {bone: _rigid_pairs(obj)})

    bind_rigid(want(f'{name}_Body'), 'body')
    bind_rigid(want(f'{name}_Head'), 'head')
    bind_rigid(want(f'{name}_Nose'), 'nose')
    for side in ('L', 'R'):
        if eye_style == 'marble':
            bind_rigid(eye_objs[side], f'eye_{side}')
        else:
            bind_rigid(eye_objs[side], f'eye_{side}')
            bind_rigid(want(f'{name}_EyeThread_{side}'), f'eye_{side}')
    if f'{name}_Mouth' in by_name:
        bind_rigid(want(f'{name}_Mouth'), 'head')

    if hat_objs:
        # cone follows `hat` from the brim down to the bend, then smoothly hands
        # over to `hat_pom` at the floppy tip; brim is rigid to `hat`; pom is rigid
        cone = hat_objs['cone']
        t_attr = cone.data.attributes.get('hat_t')
        pairs_hat, pairs_pom = [], []
        for v in cone.data.vertices:
            t = t_attr.data[v.index].value if t_attr is not None else 0.0
            u = max(0.0, min(1.0, (t - 0.56) / (0.98 - 0.56)))
            wp = u * u * (3.0 - 2.0 * u)
            pairs_pom.append((v.index, wp))
            pairs_hat.append((v.index, 1.0 - wp))
        bind(cone, {'hat': pairs_hat, 'hat_pom': pairs_pom})
        bind_rigid(hat_objs['brim'], 'hat')
        bind_rigid(hat_objs['pom'], 'hat_pom')

    rig_scarf.bind_scarf_char(coll, arm, f'{name}_Scarf', placement)

    for obj in coll.objects:
        if obj.type == 'MESH' and not any(m.type == 'ARMATURE' for m in obj.modifiers):
            raise RuntimeError(f'[snowman rig] mesh was not bound to the rig: {obj.name}')
    return arm


# ---------------------------------------------------------------------------
# Preview / pose helpers (kept in sync with the `snowman_breeze` clip)
# ---------------------------------------------------------------------------

BREEZE_DEFAULTS = {
    'amount': 1.0,
    'cycles': 2.0,
    'phase': 0.0,
    'wind': 0.85,
    'direction': 1.0,
}


def _reset_pose(arm):
    from mathutils import Quaternion
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def breeze_rotations(arm, t, params=None):
    """Character-space rotation tables for the snowman's breeze pose."""
    import rig_scarf
    q = dict(BREEZE_DEFAULTS)
    if params:
        q.update({k: v for k, v in params.items() if k in BREEZE_DEFAULTS})
    A = float(q['amount'])
    cyc = float(q['cycles'])
    ph = float(q['phase'])
    wind = float(q['wind'])
    direction = 1.0 if float(q['direction']) >= 0.0 else -1.0
    ang = 2.0 * math.pi * (cyc * t + ph)
    gust = 0.55 + 0.45 * math.sin(ang - 0.55)      # 0.10 .. 1.00

    rot = {}
    rot['body'] = (0.9 * A * math.sin(ang - 0.2),
                   1.6 * A * math.sin(ang + 0.1),
                   0.6 * A * math.sin(ang + 0.7))
    rot['head'] = (-1.1 * A * math.sin(ang - 0.2) + 0.6 * A * gust,
                   -2.8 * A * math.sin(ang + 0.25) * (0.6 + 0.4 * gust),
                   2.4 * A * math.sin(ang + 0.85))
    rot['nose'] = (2.2 * A * math.sin(2.0 * ang + 0.4),
                   1.4 * A * math.sin(ang + 1.4),
                   2.8 * A * math.sin(ang + 0.9))
    rot['eye_L'] = (0.9 * A * math.sin(ang + 0.6), 0.0, 0.0)
    rot['eye_R'] = (0.9 * A * math.sin(ang + 0.6), 0.0, 0.0)

    # red Santa hat: tiny delayed sway from the head, floppy pom lagging behind
    if arm is not None and arm.data.bones.get('hat') is not None:
        rot['hat'] = (1.1 * A * math.sin(ang - 0.65),
                      1.5 * A * math.sin(ang + 0.15),
                      0.9 * A * math.sin(ang + 0.30))
        if arm.data.bones.get('hat_pom') is not None:
            rot['hat_pom'] = (2.8 * A * math.sin(ang - 1.25),
                              3.4 * A * math.sin(ang - 0.95),
                              0.0)

    wp = dict(rig_scarf.WIND_DEFAULTS)
    wp.update({'amount': wind * (0.55 + 0.45 * gust),
               'cycles': cyc, 'phase': ph, 'direction': direction,
               'lift': 0.55 + 0.45 * gust})
    rot.update(rig_scarf.scarf_wind_rotations(t, wp))
    return rot


def apply_pose(arm, name='rest', t=0.0, params=None, frame=None, key=False):
    """Directly pose the snowman for previews: 'rest' or 'breeze'."""
    import rig_scarf
    _reset_pose(arm)
    if name == 'rest':
        return
    if name != 'breeze':
        raise SystemExit(f'unknown snowman pose {name!r}')
    rot = breeze_rotations(arm, t, params)
    touched = []
    for bn, (rx, ry, rz) in rot.items():
        pb = arm.pose.bones.get(bn)
        if pb is None:
            continue
        pb.rotation_quaternion = rig_scarf.char_q(arm, bn, rx, ry, rz)
        touched.append(pb)
    bpy.context.view_layer.update()
    if key and touched:
        f = 1 if frame is None else frame
        for pb in touched:
            pb.keyframe_insert('rotation_quaternion', frame=f)
