"""Scarf armature helpers + procedural wind flutter for the Snowman's scarf.

Bone layout (same names on `prop_scarf_rig` and inside `char_snowman_rig`):

  scarf                         wrap loop root (at the neck / loop centre)
    scarf_tail_01 -> 02 -> 03 -> 04 -> 05   long front tail (5 bones, root -> tip)
    scarf_end_01  -> 02  -> 03  -> 04       free hanging side/back tail (4 bones)

The tails are separate clay meshes weighted smoothly along their `scarf_s`
arc-length attribute, so rotating the chain produces a supple travelling wave
instead of a rigid flap.  `scarf_wind_pose()` is the shared wind driver used
both by clips (`scarf_wind`, `snowman_breeze`) and by preview renders.
"""
import bpy
import math
from mathutils import Vector, Euler

from rig_snails import _assign_groups, _smoothstep, _clamp


def char_q(arm, bn, rx=0.0, ry=0.0, rz=0.0):
    """Character/armature-space XYZ rotation (degrees) -> pose-bone quaternion."""
    R = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), 'XYZ').to_matrix()
    rest = arm.data.bones[bn].matrix_local.to_3x3()
    return (rest.inverted() @ R @ rest).to_quaternion()


def add_scarf_bones(add_bone, placement, parent=None):
    """Add the `scarf` root + both tail chains through an edit-bone factory.

    `add_bone(name, head, tail, parent=None, connect=False)`.
    Returns the scarf root bone name ('scarf').
    """
    import scarf_studio as scf
    cfg = scf.SCARF[placement]['wrap']
    centre = Vector((cfg['cx'], cfg['cy'], cfg['cz']))
    add_bone('scarf', tuple(centre), tuple(centre + Vector((0.0, 0.0, 0.28))), parent)

    long_bones = scf.TAIL_LONG_BONES
    joints = scf.tail_joint_positions(placement, 'tail_long')
    for i, bn in enumerate(long_bones):
        add_bone(bn, tuple(joints[i]), tuple(joints[i + 1]),
                 'scarf' if i == 0 else long_bones[i - 1], i > 0)

    back_bones = scf.TAIL_BACK_BONES
    joints = scf.tail_joint_positions(placement, 'tail_back')
    for i, bn in enumerate(back_bones):
        add_bone(bn, tuple(joints[i]), tuple(joints[i + 1]),
                 'scarf' if i == 0 else back_bones[i - 1], i > 0)
    return 'scarf'


def _tail_weights(obj, placement, which, bones, blend=0.040):
    """Smooth partition-of-unity weights along a tail's arc length."""
    import scarf_studio as scf
    cuts = scf.SCARF[placement][which]['cuts']
    attr = obj.data.attributes.get('scarf_s')
    if attr is None:
        raise RuntimeError(f'[scarf rig] {obj.name} has no scarf_s attribute')
    buckets = {bn: [] for bn in bones}
    n = len(bones)
    for v in obj.data.vertices:
        s = attr.data[v.index].value
        # S_0 = 1, S_i = smoothstep at inner cut i, S_n = 0 -> w_i = S_i - S_{i+1}
        S = [1.0] + [_smoothstep(cuts[i] - blend, cuts[i] + blend, s) for i in range(1, n)] + [0.0]
        ws = [max(0.0, S[i] - S[i + 1]) for i in range(n)]
        total = sum(ws)
        if total <= 1e-6:
            ws = [1.0] + [0.0] * (n - 1)
            total = 1.0
        for bn, w in zip(bones, ws):
            w /= total
            if w > 1e-4:
                buckets[bn].append((v.index, w))
    return buckets


def _dynamic_bind(obj, buckets, arm):
    _assign_groups(obj, buckets)
    mod = obj.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm
    mod.use_vertex_groups = True
    mod.use_deform_preserve_volume = True
    return mod


def bind_scarf_char(coll, arm, prefix, placement):
    """Bind the character's scarf pieces to an existing snowman armature."""
    import scarf_studio as scf
    by_name = {o.name: o for o in coll.objects if o.type == 'MESH'}

    def want(name):
        obj = by_name.get(name)
        if obj is None:
            raise RuntimeError(f'[scarf rig] missing mesh {name!r}')
        return obj

    def rigid(obj, bone):
        _dynamic_bind(obj, {bone: [(v.index, 1.0) for v in obj.data.vertices]}, arm)

    for name in (f'{prefix}_Wrap', f'{prefix}_WrapDrape'):
        rigid(want(name), 'scarf')
    tl = want(f'{prefix}_TailLong')
    _dynamic_bind(tl, _tail_weights(tl, placement, 'tail_long', scf.TAIL_LONG_BONES), arm)
    tb = want(f'{prefix}_TailBack')
    _dynamic_bind(tb, _tail_weights(tb, placement, 'tail_back', scf.TAIL_BACK_BONES), arm)


# ---------------------------------------------------------------------------
# Standalone prop rig (prop_scarf_rig)
# ---------------------------------------------------------------------------

def build_prop_rig(coll, root, asset_id='prop_scarf', prefix='Scarf', placement='display'):
    import scarf_studio as scf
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

    add_scarf_bones(add_bone, placement)
    bpy.ops.object.mode_set(mode='OBJECT')
    arm['rig_type'] = 'scarf_prop'
    arm['asset_id'] = asset_id
    arm['placement'] = placement

    by_name = {o.name: o for o in coll.objects if o.type == 'MESH'}

    def want(name):
        obj = by_name.get(name)
        if obj is None:
            raise RuntimeError(f'[scarf rig] missing mesh {name!r}')
        return obj

    def rigid(obj, bone):
        _dynamic_bind(obj, {bone: [(v.index, 1.0) for v in obj.data.vertices]}, arm)

    for name in (f'{prefix}_Wrap', f'{prefix}_WrapDrape'):
        rigid(want(name), 'scarf')
    tl = want(f'{prefix}_TailLong')
    _dynamic_bind(tl, _tail_weights(tl, placement, 'tail_long', scf.TAIL_LONG_BONES), arm)
    tb = want(f'{prefix}_TailBack')
    _dynamic_bind(tb, _tail_weights(tb, placement, 'tail_back', scf.TAIL_BACK_BONES), arm)

    for obj in coll.objects:
        if obj.type == 'MESH' and not any(m.type == 'ARMATURE' for m in obj.modifiers):
            raise RuntimeError(f'[scarf rig] mesh was not bound: {obj.name}')
    return arm


# ---------------------------------------------------------------------------
# Wind flutter kinematics
# ---------------------------------------------------------------------------

WIND_DEFAULTS = {
    'amount': 1.0,
    'cycles': 2.0,
    'phase': 0.0,
    'direction': 1.0,   # +1 = breeze from the snowman's right / front, -1 = opposite
    'lift': 1.0,        # extra whole-tail lift (0 = mostly ripple in place)
    'lag': 1.0,         # phase lag scale between successive bones
}


def scarf_wind_rotations(t, p=None):
    """Return {bone: (rx, ry, rz)} degrees for a gusty, travelling scarf wave."""
    import scarf_studio as scf
    q = dict(WIND_DEFAULTS)
    if p:
        q.update({k: v for k, v in p.items() if k in WIND_DEFAULTS})
    A = float(q['amount'])
    cyc = float(q['cycles'])
    ph = float(q['phase'])
    direction = 1.0 if float(q['direction']) >= 0.0 else -1.0
    lift = float(q['lift'])
    lag = float(q['lag'])
    ang = 2.0 * math.pi * (cyc * t + ph)

    out = {}
    # whole scarf shivers a little on the neck
    out['scarf'] = (0.8 * A * math.sin(2.0 * ang + 0.3),
                    0.7 * A * math.sin(ang + 0.8),
                    0.5 * A * math.sin(ang + 0.1))

    # long front tail (hangs down the belly, +X drift): -ry swings it up toward
    # the snowman's left (+X), -rx peels it forward (-Y) off the belly, rz lashes
    # it sideways.  Lift and peel terms are always non-negative so gusts can only
    # carry the drape up and away, never fold it back through the snowball.
    base = (7.0, 8.0, 9.0, 10.0, 11.0)
    wave = (5.0, 8.0, 11.0, 14.0, 16.0)
    base_x = (2.0, 2.5, 3.0, 3.5, 4.0)
    wave_x = (2.0, 3.0, 4.0, 5.0, 6.0)
    env = 0.72 + 0.28 * math.sin(ang - 1.1)
    for i, bn in enumerate(scf.TAIL_LONG_BONES):
        ph_i = 0.56 * i * lag
        puff = 0.5 + 0.5 * math.sin(ang - ph_i)
        puff_x = 0.5 + 0.5 * math.sin(ang - ph_i - 0.5)
        ry = -(base[i] * lift * env + wave[i] * A * puff)
        rx = -(base_x[i] * lift * env + wave_x[i] * A * puff_x)
        rz = direction * (3.8 + 0.9 * i) * A * math.sin(ang + 0.40 - 0.60 * i * lag)
        out[bn] = (rx, ry, rz)

    # free hanging side/back tail (-X, +Y, drooping): +rx swings it back (+Y),
    # +ry swings it further out to the right (-X); both lift it clear of the body
    base_b = (6.0, 7.0, 8.0, 9.0)
    wave_b = (5.0, 7.5, 9.5, 11.5)
    for i, bn in enumerate(scf.TAIL_BACK_BONES):
        ph_i = 0.54 * i * lag
        puff = 0.5 + 0.5 * math.sin(ang + 0.85 - ph_i)
        rx = base_b[i] * lift * env + wave_b[i] * A * puff
        ry = (4.5 + 0.8 * i) * lift * env + (4.5 + 1.3 * i) * A * (0.5 + 0.5 * math.sin(ang + 0.40 - ph_i))
        rz = -direction * (3.2 + 0.8 * i) * A * math.sin(ang - 0.15 - 0.62 * i * lag)
        out[bn] = (rx, ry, rz)
    return out


def apply_scarf_wind(arm, t, params=None, frame=None, key=False, include_body=False):
    """Pose the scarf bones directly (for previews / standalone scene renders).

    With key=True, inserts rotation keyframes for the scarf bones on `frame`.
    `include_body` is accepted for callers that want to ignore it; snowman body
    motion lives in the clip functions.
    """
    rots = scarf_wind_rotations(t, params)
    touched = []
    for bn, (rx, ry, rz) in rots.items():
        if bn in arm.pose.bones:
            pb = arm.pose.bones[bn]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = char_q(arm, bn, rx, ry, rz)
            touched.append(pb)
    bpy.context.view_layer.update()
    if key and touched:
        f = 1 if frame is None else frame
        for pb in touched:
            pb.keyframe_insert('rotation_quaternion', frame=f)
    return [pb.name for pb in touched]
