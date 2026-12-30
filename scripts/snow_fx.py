"""Procedural falling snow for clay-snails shots (shot.yaml `snowfall:` block).

Creates a `Snowfall` collection of tiny white clay snowflakes that drift with
the wind in +X (same direction as the snowman's scarf), fall gently and spin in
stop-motion steps.  Each flake is keyed on the shot's pose frames with CONSTANT
interpolation so the snow holds on twos just like the characters.
"""
import bpy
import math
import random
from mathutils import Vector, Euler

import clay_studio as cs
import anim_lib


def _snowflake_material():
    mat = bpy.data.materials.new('Snowflake_Clay_White')
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.42
    cs._set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.35)
    cs._set_input(bsdf, ['Emission Color', 'Emission'], (0.92, 0.97, 1.0, 1.0))
    cs._set_input(bsdf, ['Emission Strength'], 0.22)
    return mat


def _snowflake_mesh(name, mat):
    """Six-armed flat star in the XZ plane (faces the camera), thickness along Y."""
    import bmesh
    n = 12
    thick = 0.16
    outline = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        r = 1.0 if i % 2 == 0 else 0.34
        outline.append((r * math.cos(a), r * math.sin(a)))
    verts = []
    faces = []
    verts.append((0.0, -thick * 1.5, 0.0))          # front centre (camera side)
    for x, z in outline:
        verts.append((x, -thick, z))
    verts.append((0.0, thick * 1.5, 0.0))           # back centre
    for x, z in outline:
        verts.append((x, thick, z))
    fc, bc = 0, 1 + n
    for i in range(n):
        j = (i + 1) % n
        faces.append((fc, 1 + i, 1 + j))
        faces.append((bc, bc + 1 + j, bc + 1 + i))
        faces.append((1 + i, bc + 1 + i, bc + 1 + j, 1 + j))
    me = bpy.data.meshes.new(name + '_mesh')
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    me.materials.append(mat)
    return me


def build_snowfall(scene, cfg, pose_frames, fps, seed=0):
    rng = random.Random(int(cfg.get('seed', seed)))
    coll = cs.new_collection('Snowfall', scene)
    mat = _snowflake_material()
    me = _snowflake_mesh('Snowflake', mat)

    count = int(cfg.get('count', 88))
    area = cfg.get('area', {})
    xmin, xmax = area.get('x', [-9.5, 7.8])
    ymin, ymax = area.get('y', [-4.8, 4.3])
    zmin, zmax = area.get('z', [0.35, 5.9])
    wind = cfg.get('wind', [3.0, 0.10, -0.55])
    wx, wy, wz = float(wind[0]), float(wind[1]), float(wind[2])
    size_lo, size_hi = cfg.get('size', [0.022, 0.048])
    boost_n = int(cfg.get('near_count', 10))
    boost_size = cfg.get('near_size', [0.050, 0.080])
    width = xmax - xmin
    duration = (pose_frames[-1] - pose_frames[0]) / float(fps) if len(pose_frames) > 1 else 0.0

    flakes = []
    for i in range(count):
        near = i < boost_n
        if near:
            x0 = rng.uniform(xmin, xmax)
            y0 = rng.uniform(-5.6, -2.3)
            vx = wx * rng.uniform(0.80, 1.15)
            vy = wy * rng.uniform(0.5, 1.5)
            vz = -rng.uniform(0.24, 0.42)
            size = rng.uniform(*boost_size)
            z0_lo = 0.35 - vz * duration + 0.55
            if z0_lo > 4.1:
                z0_lo = 4.1
            z0 = rng.uniform(z0_lo, 4.6)
        else:
            x0 = rng.uniform(xmin, xmax)
            y0 = rng.uniform(ymin, ymax)
            vx = wx * rng.uniform(0.65, 1.30)
            vy = wy * rng.uniform(0.4, 1.8)
            vz = -rng.uniform(0.34, 0.74)
            size = rng.uniform(size_lo, size_hi)
            z0 = rng.uniform(max(zmin, 0.10 - vz * duration), zmax)
        flake = {
            'x0': x0, 'y0': y0, 'z0': z0, 'vx': vx, 'vy': vy, 'vz': vz,
            'size': size,
            'sway_a': rng.uniform(0.06, 0.16),
            'sway_f': rng.uniform(0.7, 1.8),
            'sway_p': rng.uniform(0.0, 6.28),
            'tilt_x': rng.uniform(-0.55, 0.55),
            'tilt_z': rng.uniform(-0.45, 0.45),
            'spin0': rng.uniform(0.0, 6.28),
            'spin_v': rng.uniform(-1.6, 1.6),
            'obj': None,
        }
        obj = bpy.data.objects.new(f'Snowflake_{i:02d}', me)
        coll.objects.link(obj)
        obj.scale = (size, size, size)
        obj.rotation_mode = 'XYZ'
        flake['obj'] = obj
        flakes.append(flake)

    for f in pose_frames:
        t = (f - 1) / float(fps)
        for fl in flakes:
            x = fl['x0'] + fl['vx'] * t + fl['sway_a'] * math.sin(6.28 * fl['sway_f'] * t + fl['sway_p'])
            if x > xmax:
                x -= width
            elif x < xmin:
                x += width
            y = fl['y0'] + fl['vy'] * t + fl['sway_a'] * 0.7 * math.cos(6.28 * fl['sway_f'] * 0.8 * t + fl['sway_p'])
            z = max(0.06, fl['z0'] + fl['vz'] * t + 0.05 * math.sin(6.28 * 0.9 * t + fl['sway_p'] * 1.7))
            o = fl['obj']
            o.location = (x, y, z)
            o.rotation_euler = (fl['tilt_x'], fl['spin0'] + fl['spin_v'] * t, fl['tilt_z'])
            o.keyframe_insert('location', frame=f)
            o.keyframe_insert('rotation_euler', frame=f)

    for fl in flakes:
        anim_lib.force_constant_interpolation(fl['obj'], fl['obj'].name)
    print(f'[snowfall] {count} flakes over {len(pose_frames)} poses '
          f'({boost_n} near-camera + {count - boost_n} mid/far); wind=({wx}, {wy}, {wz})')
    return coll
