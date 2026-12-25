"""Build the reusable clay-snails asset library from assets/registry.yaml.

Usage (inside Blender):
  blender -b --python-exit-code 1 -P scripts/build_assets.py
  blender -b --python-exit-code 1 -P scripts/build_assets.py -- char_terry prop_stocking_plaid
  blender -b --python-exit-code 1 -P scripts/build_assets.py -- --list

Each asset is built into its own clean .blend at build/assets/<id>.blend
(git-ignored) containing exactly one collection (plus its root empty, and a
procedural armature for rigged characters).  Films link those collections.
"""
import bpy
import os
import sys
import time
import json
import importlib.util
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import yaml_lite


def _load_module(path, module_name):
    spec = importlib.util.spec_from_file_location(module_name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _scene_bounds(objects):
    bpy.context.view_layer.update()
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    deps = bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        if obj.type != 'MESH':
            continue
        ev = obj.evaluated_get(deps)
        for corner in ev.bound_box:
            p = ev.matrix_world @ Vector(corner)
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
    return {'min': [round(v, 3) for v in lo], 'max': [round(v, 3) for v in hi]}


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------

def build_set(cfg, cfg_dir, asset_id):
    scene = bpy.context.scene
    coll = cs.new_collection(cfg['collection'], scene)
    if cfg['builder'] == 'cyclorama':
        mat_cfg = cfg['material']
        mat = cs.make_studio_material(mat_cfg['name'], base=mat_cfg['base'],
                                      dark=mat_cfg['dark'], light=mat_cfg['light'])
        shape = cfg['shape']
        cyc = cs.build_cyclorama(coll, mat, floor_r=shape['floor_radius'],
                                 cove_r=shape['cove_radius'], height=shape['height'])
        cyc.name = f'{asset_id}_Backdrop'
    else:
        raise SystemExit(f'Unknown set builder: {cfg["builder"]}')
    return {'collection': coll, 'root': None, 'armature': None}


def build_character_asset(cfg, cfg_dir, asset_id):
    import build_scene as bs
    scene = bpy.context.scene
    specs = {'terry': bs.TERRY, 'pedro': bs.PEDRO}
    spec = specs[cfg['character']]
    root, coll = bs.build_character(spec, scene, coll_name=cfg['collection'],
                                    root_name=cfg['root'])
    rig_path = os.path.join(cfg_dir, cfg['rig'])
    rig_mod = _load_module(rig_path, f'rig_{asset_id}')
    arm = rig_mod.build_rig(spec, coll, root, asset_id)
    return {'collection': coll, 'root': root, 'armature': arm}


def build_prop_asset(cfg, cfg_dir, asset_id):
    import build_stockings as bst
    import stocking_studio as ss
    scene = bpy.context.scene
    mats = ss.make_stocking_materials()
    style = cfg['style']
    with_gifts = bool(cfg.get('with_gifts', True))
    if style == 'plaid':
        model = bst.build_plaid_model(scene, mats, None, pfx=asset_id, with_gifts=with_gifts)
    elif style == 'pink':
        model = bst.build_pink_model(scene, mats, None, pfx=asset_id, with_gifts=with_gifts)
    else:
        raise SystemExit(f'Unknown prop style: {style}')
    if cfg.get('mirror_x', False):
        bst.mirror_model(model)
    return {'collection': model['coll'], 'root': model['root'], 'armature': None}


BUILDERS = {
    'set': build_set,
    'character': build_character_asset,
    'prop': build_prop_asset,
}


def build_one(entry, registry, assets_dir, build_dir, manifest):
    asset_id = entry['id']
    cfg_path = os.path.join(assets_dir, entry['source'])
    cfg = yaml_lite.load_file(cfg_path)
    if cfg.get('id') != asset_id:
        raise SystemExit(f'Asset id mismatch: registry {asset_id!r} vs {cfg_path} ({cfg.get("id")!r})')
    kind = entry['type']
    if cfg.get('type', kind) != kind:
        raise SystemExit(f'Asset type mismatch for {asset_id}: {kind!r} vs {cfg.get("type")!r}')

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = f'Asset_{asset_id}'
    cfg_dir = os.path.dirname(cfg_path)
    t0 = time.time()
    built = BUILDERS[kind](cfg, cfg_dir, asset_id)
    coll = built['collection']
    root = built['root']
    arm = built['armature']

    meshes = [o for o in coll.all_objects if o.type == 'MESH']
    total_verts = sum(len(o.data.vertices) for o in meshes)
    bounds = _scene_bounds(meshes)

    out_dir = os.path.join(ROOT, build_dir)
    os.makedirs(out_dir, exist_ok=True)
    blend_path = os.path.join(out_dir, f'{asset_id}.blend')
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    manifest[asset_id] = {
        'id': asset_id,
        'type': kind,
        'collection': cfg['collection'],
        'root': root.name if root is not None else None,
        'armature': arm.name if arm is not None else None,
        'objects': len(coll.all_objects),
        'meshes': len(meshes),
        'verts': total_verts,
        'bounds': bounds,
        'blend': os.path.relpath(blend_path, ROOT),
        'source': entry['source'],
    }
    print(f'[assets] {asset_id}: {len(coll.all_objects)} objects, {len(meshes)} meshes, '
          f'{total_verts} verts, bounds {bounds["min"]}..{bounds["max"]} '
          f'-> {os.path.relpath(blend_path, ROOT)} ({time.time() - t0:.1f}s)')
    if arm is not None:
        print(f'[assets]   rig: {arm.name} bones={[b.name for b in arm.data.bones]}')


def main():
    argv = sys.argv
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    registry = yaml_lite.load_file(os.path.join(ROOT, 'assets', 'registry.yaml'))
    entries = registry['assets']
    by_id = {e['id']: e for e in entries}
    if '--list' in args:
        for e in entries:
            print(f"{e['id']:24s} {e['type']:10s} {e['source']}")
        return
    wanted = [a for a in args if not a.startswith('--')]
    unknown = [w for w in wanted if w not in by_id]
    if unknown:
        raise SystemExit('Unknown asset id(s): ' + ', '.join(unknown))
    todo = [by_id[w] for w in wanted] if wanted else entries

    assets_dir = os.path.join(ROOT, registry.get('assets_dir', 'assets'))
    build_dir = registry.get('build_dir', 'build/assets')
    manifest_path = os.path.join(ROOT, build_dir, 'manifest.json')
    manifest = {}
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                manifest = json.load(f)
        except Exception:
            manifest = {}

    t0 = time.time()
    for entry in todo:
        build_one(entry, registry, assets_dir, build_dir, manifest)
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
        f.write('\n')
    print(f'[assets] built {len(todo)} asset(s) in {time.time() - t0:.1f}s; manifest -> '
          f'{os.path.relpath(manifest_path, ROOT)}')


if __name__ == '__main__':
    main()
