"""Procedural clay 'swear glyph' burst for the Wobble rant shot.

Each glyph is a hand-worked clay 3D character (# @ ! % & * ...) that:

  1. pops out of Wobble's beak,
  2. wobbles and makes exactly one full turn along a rising helix around his
     head (reading the live head transform at every stop-motion pose),
  3. shoots out of frame along the helix's outward normal direction at the
     release point (perpendicular to the helix tangent, plus a little lift
     along the helix axis so it clears the frame).

The helix axis is tilted towards the camera so the loop reads as a clear circle
above the head in a frontal shot instead of collapsing into a horizontal line.
Every channel is keyed CONSTANT on the shot's pose frames ("on twos"), matching
anim_lib / build_shot.py.  Geometry, materials and trajectories are generated
deterministically from shot.yaml's `glyphs:` section.
"""
import bpy
import math
import os
from mathutils import Vector, Euler

import clay_studio as cs
import anim_lib

TAU = 2.0 * math.pi

DEFAULTS = {
    'actor': 'wobble',
    'chars': ['#', '@', '!', '%', '&', '*', '#', '!'],
    'colors': ['#F0563A', '#F6B83D', '#7BD3A8', '#5FA8E8',
               '#F06FA0', '#F58C32', '#B98BE8', '#E85A5A'],
    'emit_times': [0.50, 0.92, 1.34, 1.76, 2.18, 2.60, 3.02, 3.44],
    'font': '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    'size': 0.82,
    'extrude': 0.075,
    'bevel': 0.024,
    'burst': 0.14,
    'orbit': 0.86,
    'eject': 0.52,
    'radius_start': 1.06,
    'radius_end': 1.18,
    'axis_tilt_deg': 38.0,
    'orbit_pitch': 0.90,
    'start_angle_deg': -90.0,
    'angle_step_deg': 14.0,
    'lift_axis': 0.80,
    'eject_speed': 7.5,
    'eject_accel': 18.0,
    'wobble_amount': 1.0,
}


def _shade(hex_color, scale):
    """Scale an sRGB hex colour for the clay material's dark/light ramp."""
    h = hex_color.lstrip('#')
    rgb = [min(255, max(0, int(int(h[i:i + 2], 16) * scale))) for i in (0, 2, 4)]
    return '#%02X%02X%02X' % tuple(rgb)


def _make_glyph_object(char, name, material, cfg, seed, collection):
    """Build a clay-textured 3D character mesh (converted from bold font)."""
    cu = bpy.data.curves.new(name + '_font', 'FONT')
    cu.body = char
    cu.size = float(cfg['size'])
    cu.extrude = float(cfg['extrude'])
    cu.bevel_depth = float(cfg['bevel'])
    cu.bevel_resolution = 2
    cu.resolution_u = 6
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    font_path = cfg.get('font')
    if font_path and os.path.exists(font_path):
        cu.font = bpy.data.fonts.load(font_path, check_existing=True)

    obj = bpy.data.objects.new(name, cu)
    collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.active_object
    obj.data.materials.append(material)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    cs.add_surface_noise(obj, amp_low=0.008, freq_low=3.0,
                         amp_fine=0.003, freq_fine=11.0, seed=seed)
    return obj


def _head_local_points(arm):
    """Convert character-space head centre / mouth point into head-bone space."""
    pb = arm.pose.bones['head']
    inv = pb.bone.matrix_local.inverted()
    return (inv @ Vector((0.0, -0.10, 2.92)),
            inv @ Vector((0.02, -1.18, 2.40)))


def _helix_basis(cfg):
    """Helix axis tilted toward the camera (-Y) from vertical (+Z), plus the
    orthonormal radial basis (e1, e2) spanning the normal plane."""
    tilt = math.radians(float(cfg['axis_tilt_deg']))
    axis = Vector((0.0, -math.sin(tilt), math.cos(tilt)))
    e1 = Vector((1.0, 0.0, 0.0))
    e2 = axis.cross(e1).normalized()  # (0, cos(tilt), sin(tilt)): mostly up
    return axis, e1, e2


def _helix_center(head_c, axis):
    """Place the helix so its start point (theta=-90 deg) sits at the mouth."""
    return head_c + Vector((0.0, -0.21, 0.16))


def _helix_point(center, axis, e1, e2, theta, radius, advance):
    return (center + axis * advance +
            radius * (math.cos(theta) * e1 + math.sin(theta) * e2))


def _wobble_offset(u, idx, amount):
    """Stop-motion wobble of the orbiting glyph (small positional jitter)."""
    return Vector((
        0.045 * amount * math.sin(TAU * 3.0 * u + 1.7 * idx),
        0.045 * amount * math.cos(TAU * 2.0 * u + 1.1 * idx),
        0.040 * amount * math.sin(TAU * 4.0 * u + 0.9 * idx),
    ))


def _glyph_pose(age, cfg, idx, count, mouth_w, head_c):
    """Return (location, euler_xyz, scale) for one glyph at `age` seconds."""
    t_burst = float(cfg['burst'])
    t_orbit = float(cfg['orbit'])
    t_eject = float(cfg['eject'])
    life = t_burst + t_orbit + t_eject

    axis, e1, e2 = _helix_basis(cfg)
    center = _helix_center(head_c, axis)
    theta0 = math.radians(float(cfg['start_angle_deg']) +
                          (idx - (count - 1) * 0.5) * float(cfg['angle_step_deg']))
    r0, r1 = float(cfg['radius_start']), float(cfg['radius_end'])
    pitch = float(cfg['orbit_pitch'])
    wob = float(cfg['wobble_amount'])
    base_rot = Euler((math.pi * 0.5, 0.0, 0.0), 'XYZ')  # text front faces -Y

    if age < 0.0 or age >= life:
        return mouth_w.copy(), base_rot.copy(), Vector((0.0, 0.0, 0.0))

    # ---- phase 1: pop out of the beak --------------------------------------
    if age < t_burst:
        u = cs.clamp(age / max(1e-6, t_burst))
        e = 1.0 - (1.0 - u) ** 2
        target = _helix_point(center, axis, e1, e2, theta0, r0, 0.0)
        pos = mouth_w.lerp(target, e) + Vector((0.0, -0.12 * (1.0 - u) * u, 0.0))
        s = 0.22 + 0.78 * e
        rot = Euler((base_rot.x + 0.14 * (1.0 - u),
                     0.08 * math.sin(math.pi * u + idx),
                     -0.22 * (1.0 - u)), 'XYZ')
        pop = 1.0 + 0.16 * math.sin(math.pi * u)
        return pos, rot, Vector((s * pop, s, s / pop))

    # ---- phase 2: one full wobbly helix turn around the head ---------------
    if age < t_burst + t_orbit:
        u = cs.clamp((age - t_burst) / max(1e-6, t_orbit))
        theta = theta0 + TAU * u                     # exactly one revolution
        radius = r0 + (r1 - r0) * u
        pos = _helix_point(center, axis, e1, e2, theta, radius, pitch * u)
        pos += _wobble_offset(u, idx, wob)
        # keep the characters mostly readable: gentle clay wobble, no edge-on flip
        rot = Euler((base_rot.x + 0.14 * math.sin(TAU * 2.0 * u + 0.7 * idx),
                     0.16 * math.cos(TAU * 3.0 * u + 0.5 * idx),
                     0.26 * math.sin(TAU * u) + 0.12 * math.sin(TAU * 5.0 * u + idx)),
                    'XYZ')
        squash = 1.0 + 0.09 * wob * math.sin(TAU * 3.0 * u + idx)
        s = 0.95 + 0.18 * u
        return pos, rot, Vector((s * squash, s, s / squash))

    # ---- phase 3: shoot out along the helix normal --------------------------
    v = cs.clamp((age - t_burst - t_orbit) / max(1e-6, t_eject))
    theta_r = theta0 + TAU
    release = (_helix_point(center, axis, e1, e2, theta_r, r1, pitch) +
               _wobble_offset(1.0, idx, wob))
    tangent = (axis * (pitch / TAU) +
               r1 * (-math.sin(theta_r) * e1 + math.cos(theta_r) * e2)).normalized()
    n_out = (math.cos(theta_r) * e1 + math.sin(theta_r) * e2).normalized()
    # n_out is perpendicular to the helix tangent (outward normal direction);
    # a little axis lift sends every glyph cleanly out of frame.
    assert abs(tangent.dot(n_out)) < 1e-6
    direction = (n_out + axis * float(cfg['lift_axis'])).normalized()

    speed, accel = float(cfg['eject_speed']), float(cfg['eject_accel'])
    travel = speed * v + 0.5 * accel * v * v
    pos = release + direction * travel
    rot = Euler((base_rot.x + 0.25 * v * math.sin(2.0 * idx + 1.0),
                 base_rot.y + 0.35 * v * math.cos(1.3 * idx),
                 0.65 * v * (1.0 if idx % 2 == 0 else -1.0)), 'XYZ')
    s = 1.13 * (1.0 + 0.25 * v)
    return pos, rot, Vector((s * (1.0 + 0.18 * v), s, s * (1.0 - 0.10 * v)))


def build_glyphs(scene, actor_built, cfg_in, pose_frames, fps, seed=1):
    """Create the glyph meshes, bake their stop-motion trajectories and return
    the new collection."""
    cfg = dict(DEFAULTS)
    cfg.update(cfg_in or {})
    chars = list(cfg['chars'])
    colors = list(cfg['colors'])
    emit_times = list(cfg['emit_times'])
    count = min(len(chars), len(colors), len(emit_times))
    cfg['chars'] = chars[:count]
    cfg['colors'] = colors[:count]
    cfg['emit_times'] = emit_times[:count]

    actor = next((a for a in actor_built if a['id'] == cfg['actor']), None)
    if actor is None or actor['armature'] is None:
        raise RuntimeError(f"Glyph actor {cfg['actor']!r} has no rigged armature")
    arm = actor['armature']

    coll = cs.new_collection('SwearGlyphs', scene)
    objects = []
    for i in range(count):
        base = cfg['colors'][i]
        mat = cs.make_clay_material(
            f'Glyph_Clay_{i + 1:02d}', base,
            _shade(base, 0.68), _shade(base, 1.16),
            roughness=0.84, spec=0.28, coarse_bump=(4.5, 4.0, 0.16, 0.008),
            seed_offset=3.7 * i)
        obj = _make_glyph_object(cfg['chars'][i], f'Glyph_{i + 1:02d}_{cfg["chars"][i]}',
                                 mat, cfg, seed + 11.3 * i, coll)
        objects.append(obj)

    # Character-space points that follow the head bone's live pose.
    head_center_local, mouth_local = _head_local_points(arm)
    for f in pose_frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        pb_head = arm.pose.bones['head']
        head_c = arm.matrix_world @ (pb_head.matrix @ head_center_local)
        mouth_w = arm.matrix_world @ (pb_head.matrix @ mouth_local)
        age_now = (f - 1) / float(fps)
        for i, obj in enumerate(objects):
            age = age_now - cfg['emit_times'][i]
            pos, rot, sc = _glyph_pose(age, cfg, i, count, mouth_w, head_c)
            obj.location = pos
            obj.rotation_mode = 'XYZ'
            obj.rotation_euler = rot
            obj.scale = sc
            obj.keyframe_insert('location', frame=f)
            obj.keyframe_insert('rotation_euler', frame=f)
            obj.keyframe_insert('scale', frame=f)

    for obj in objects:
        anim_lib.force_constant_interpolation(obj, obj.name)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f'[glyphs] {count} clay glyphs on {len(pose_frames)} poses: '
          f'chars={"".join(cfg["chars"])} orbit=1 turn -> outward helix normal')
    return coll
