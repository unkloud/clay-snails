"""Bake Terry and Pedro into compact game-ready meshes for Three.js.

Build the .blend files first (scripts/build_scene.py), then run:
  blender -b -P scripts/export_game_assets.py
Writes dist/clay-snails-data.js.  To write elsewhere:
  blender -b -P scripts/export_game_assets.py -- --out path/to/clay-snails-data.js
"""
import bpy
import os
import sys
import json
import base64
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_OUT = os.path.join(ROOT, 'dist', 'clay-snails-data.js')


def _output_path():
    argv = sys.argv
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    if '--out' in args:
        i = args.index('--out')
        if i + 1 < len(args):
            return os.path.abspath(args[i + 1])
    return DEFAULT_OUT

CHARACTERS = {
    'terry': {
        'label': 'Terry',
        'blend': 'Terry.blend',
        'parts': {
            'shell': ['Terry_Shell'],
            'body': ['Terry_Body', 'Terry_EyeStalk_L', 'Terry_EyeStalk_R'],
            'eyes': ['Terry_EyeBall_L', 'Terry_EyeBall_R'],
        },
        'targets': {'shell': 6500, 'body': 3200, 'eyes': 1000},
        'part_targets': {'Terry_Body': 3200, 'Terry_EyeStalk_L': 750, 'Terry_EyeStalk_R': 750,
                         'Terry_Shell': 6500, 'Terry_EyeBall_L': 500, 'Terry_EyeBall_R': 500},
    },
    'pedro': {
        'label': 'Pedro',
        'blend': 'Pedro.blend',
        'parts': {
            'shell': ['Pedro_Shell'],
            'body': ['Pedro_Body', 'Pedro_EyeStalk_L', 'Pedro_EyeStalk_R'],
            'eyes': ['Pedro_EyeBall_L', 'Pedro_EyeBall_R'],
        },
        'targets': {'shell': 6500, 'body': 3200, 'eyes': 1000},
        'part_targets': {'Pedro_Body': 3200, 'Pedro_EyeStalk_L': 750, 'Pedro_EyeStalk_R': 750,
                         'Pedro_Shell': 6500, 'Pedro_EyeBall_L': 500, 'Pedro_EyeBall_R': 500},
    },
}


def world_bounds(objs):
    xs, ys, zs = [], [], []
    for o in objs:
        mw = o.matrix_world
        for v in o.data.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def eval_part(obj, target_tris, center_x, center_y, z_min):
    me0 = obj.data
    me0.calc_loop_triangles()
    orig_tris = len(me0.loop_triangles)
    mod = obj.modifiers.new('GameDecimate', 'DECIMATE')
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = min(1.0, max(0.001, target_tris / max(1, orig_tris)))
    mod.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    eo = obj.evaluated_get(dg)
    me = eo.to_mesh()
    me.calc_loop_triangles()
    mw = eo.matrix_world
    used = {}
    pos = []
    idx = []
    for lt in me.loop_triangles:
        for vi in lt.vertices:
            if vi not in used:
                used[vi] = len(used)
                p = mw @ me.vertices[vi].co
                # Blender (x, y, z) -> Three.js (x, z, -y); feet at y=0, xz centred
                pos.extend((p.x - center_x, p.z - z_min, -(p.y - center_y)))
            idx.append(used[vi])
    eo.to_mesh_clear()
    obj.modifiers.remove(mod)
    return pos, idx, orig_tris, len(used), len(idx) // 3


def export_character(key, spec):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, spec['blend']))
    bpy.context.view_layer.update()
    obj_by_name = {o.name: o for o in bpy.data.objects}
    all_objs = []
    for names in spec['parts'].values():
        for n in names:
            all_objs.append(obj_by_name[n])
    xmin, xmax, ymin, ymax, zmin, zmax = world_bounds(all_objs)
    cx, cy = (xmin + xmax) / 2.0, (ymin + ymax) / 2.0
    print(f"[{key}] source bounds x[{xmin:.3f},{xmax:.3f}] y[{ymin:.3f},{ymax:.3f}] z[{zmin:.3f},{zmax:.3f}]")

    parts_out = {}
    stats = {}
    for part_name, names in spec['parts'].items():
        all_pos = []
        all_idx = []
        orig_total = 0
        for n in names:
            o = obj_by_name[n]
            pos, idx, orig_tris, nv, nt = eval_part(o, spec['part_targets'][n], cx, cy, zmin)
            base = len(all_pos) // 3
            all_pos.extend(pos)
            all_idx.extend(i + base for i in idx)
            orig_total += orig_tris
            print(f"   {n}: {orig_tris} -> {nt} tris, {nv} verts")
        nv = len(all_pos) // 3
        ni = len(all_idx)
        assert nv < 65536, 'too many vertices for uint16 indices'
        buf = struct.pack('<II', nv, ni)
        buf += struct.pack('<%df' % len(all_pos), *all_pos)
        buf += struct.pack('<%dH' % ni, *all_idx)
        b64 = base64.b64encode(buf).decode('ascii')
        parts_out[part_name] = {'data': b64}
        stats[part_name] = {'verts': nv, 'tris': ni // 3, 'bytes': len(buf), 'sourceTris': orig_total}
    meta = {
        'label': spec['label'],
        'sourceBounds': {'x': [xmin, xmax], 'y': [ymin, ymax], 'z': [zmin, zmax]},
        'height': zmax - zmin,
        'length': xmax - xmin,
    }
    return {'meta': meta, 'parts': parts_out, 'stats': stats}


def main():
    out_path = _output_path()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out = {}
    for key, spec in CHARACTERS.items():
        out[key] = export_character(key, spec)
    payload = {k: {'meta': v['meta'], 'parts': v['parts']} for k, v in out.items()}
    js = (
        '// Generated by scripts/export_game_assets.py — do not edit by hand.\n'
        '// Compact decimated meshes baked from the Blender models Terry.blend / Pedro.blend.\n'
        '// Each part data blob: uint32 vertexCount, uint32 indexCount, float32 xyz positions (Blender x,z,-y), uint16 indices.\n'
        'export const CLAY_SNAIL_DATA = ' + json.dumps(payload, separators=(',', ':')) + ';\n'
    )
    with open(out_path, 'w') as f:
        f.write(js)
    print(f"wrote {out_path} ({len(js) / 1024:.1f} KB)")
    for key, v in out.items():
        s = v['stats']
        tris = sum(p['tris'] for p in s.values())
        verts = sum(p['verts'] for p in s.values())
        print(f"[{key}] total {verts} verts, {tris} tris; parts: " +
              ', '.join(f"{k}={p['tris']}t" for k, p in s.items()))


if __name__ == '__main__':
    main()
