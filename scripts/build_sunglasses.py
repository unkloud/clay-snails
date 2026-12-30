"""Build the standalone clay sunglasses prop (prop_sunglasses) + hero renders.

The same geometry is used for Wobble's worn pair in build_wobble.py; this
script builds the independent tabletop prop (root at origin, bottom rims on
z = 0, temples curved back) with its own studio, cameras and render output.

Usage (inside Blender, from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_sunglasses.py -- --render all
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_sunglasses.py -- --render none
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_sunglasses.py -- --render hero --test

Options after `--`:
  --render none|hero|all   (default: hero)   --test (quick low-res previews)
  --no-save                (do not write Sunglasses.blend)
  --out PATH               (override .blend path; relative to clay-snails/)

Outputs:
  Sunglasses.blend (git-ignored, regenerate any time)
  renders/sunglasses_hero.png, sunglasses_front.png, sunglasses_threequarter.png,
  sunglasses_side.png, sunglasses_top.png, sunglasses_back.png
  (+ _test_* for --test)
"""
import bpy
import os
import sys
import math
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import copyright_notice as cn
import sunglasses_studio as ssg


def build_prop_scene(scene, coll_name='Sunglasses', root_name='Sunglasses'):
    cfg = {'collection': coll_name, 'root': root_name, 'prefix': 'Sunglasses'}
    built = ssg.build_prop_asset(cfg, scene)
    cn.stamp_root(built['root'], asset_id='prop_sunglasses')
    cn.stamp_collection(built['collection'], 'prop_sunglasses')
    return built['root'], built['collection']


def build_studio(scene):
    coll = cs.new_collection('Studio', scene)
    stage_mat = cs.make_studio_material()
    cs.build_cyclorama(coll, stage_mat, floor_r=7.2, cove_r=3.0, height=18.0)
    cs.setup_world(scene, color=(0.012, 0.010, 0.009), strength=0.58)

    key = cs.add_area_light('Light_Key', (-2.4, -3.3, 3.0), (0.0, 0.0, 0.32), coll,
                            energy=270.0, color=(1.0, 0.88, 0.76), size=2.4)
    fill = cs.add_area_light('Light_Fill', (3.0, -2.6, 1.8), (0.0, 0.05, 0.30), coll,
                             energy=95.0, color=(0.76, 0.86, 1.0), size=2.8)
    rim = cs.add_area_light('Light_Rim', (1.2, 2.8, 2.6), (0.0, 0.1, 0.34), coll,
                            energy=320.0, color=(1.0, 0.82, 0.66), size=2.2)
    rim2 = cs.add_area_light('Light_RimLeft', (-2.4, 2.0, 2.0), (-0.1, 0.1, 0.32), coll,
                             energy=130.0, color=(0.78, 0.86, 1.0), size=1.8)
    top = cs.add_area_light('Light_TopSoft', (0.0, -1.1, 3.6), (0.0, 0.05, 0.32), coll,
                            energy=100.0, color=(1.0, 0.95, 0.88), size=2.8)
    glint = cs.add_area_light('Light_Glint', (-1.7, -2.9, 1.0), (0.0, -0.15, 0.34), coll,
                              energy=115.0, color=(0.86, 0.92, 1.0), size=1.15)
    glint2 = cs.add_area_light('Light_GlintBack', (2.3, 1.9, 0.72), (0.0, 0.0, 0.34), coll,
                               energy=170.0, color=(0.86, 0.92, 1.0), size=1.05)
    lights = {'key': key, 'fill': fill, 'rim': rim, 'rim2': rim2, 'top': top,
              'glint': glint, 'glint2': glint2}

    cams = {}
    cams['hero'] = cs.make_camera('Cam_Hero', (1.95, -2.95, 1.18), (0.0, 0.10, 0.31),
                                 coll, lens=62.0, dof_target=(0.0, -0.10, 0.33), fstop=7.1)
    cams['front'] = cs.make_camera('Cam_Front', (0.0, -5.0, 0.36), (0.0, 0.0, 0.36), coll,
                                   ortho=True, ortho_scale=2.10)
    cams['threequarter'] = cs.make_camera('Cam_ThreeQuarter', (2.9, -4.0, 1.85),
                                          (0.0, 0.05, 0.30), coll, ortho=True,
                                          ortho_scale=2.10)
    cams['side'] = cs.make_camera('Cam_Side', (5.0, 0.05, 0.34), (0.0, 0.05, 0.34), coll,
                                  ortho=True, ortho_scale=2.10)
    cams['top'] = cs.make_camera('Cam_Top', (0.0, 0.05, 6.0), (0.0, 0.05, 0.30), coll,
                                 ortho=True, ortho_scale=2.10)
    cams['back'] = cs.make_camera('Cam_Back', (0.0, 5.0, 0.36), (0.0, 0.0, 0.36), coll,
                                  ortho=True, ortho_scale=2.10)
    scene.camera = cams['hero']
    return cams, lights


def parse_args(argv):
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    opts = {'render': 'hero', 'test': False, 'save': True, 'out': None}
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--render':
            opts['render'] = args[i + 1].lower(); i += 2
        elif a == '--test':
            opts['test'] = True; i += 1
        elif a == '--no-save':
            opts['save'] = False; i += 1
        elif a == '--out':
            opts['out'] = args[i + 1]; i += 2
        else:
            raise SystemExit(f'Unknown argument: {a}')
    if opts['render'] not in ('none', 'hero', 'all'):
        raise SystemExit(f'Unknown --render value: {opts["render"]}')
    if opts['out'] and not os.path.isabs(opts['out']):
        opts['out'] = os.path.join(ROOT, opts['out'])
    return opts


def main():
    opts = parse_args(sys.argv)
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Sunglasses_Studio'

    root, coll = build_prop_scene(scene)
    cams, lights = build_studio(scene)
    cs.setup_render(scene, samples=128, res=(1400, 1050), exposure=0.14)

    cn.stamp_scene(scene, asset_id='prop_sunglasses')
    scene['prop'] = 'Sunglasses'
    scene['project'] = 'clay-snails'
    scene['license_notice'] = 'See COPYRIGHT.md; commercial use requires prior written permission.'

    bpy.context.view_layer.update()
    meshes = [o for o in coll.all_objects if o.type == 'MESH']
    print(f'[sunglasses] built in {time.time() - t0:.1f}s; root={root.name}, '
          f'objects={len(coll.all_objects)}, meshes={len(meshes)}, '
          f'verts={sum(len(o.data.vertices) for o in meshes)}')

    if opts['save']:
        out_blend = opts['out'] or os.path.join(ROOT, 'Sunglasses.blend')
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)
        print(f'[sunglasses] saved {out_blend}')

    render_mode = opts['render']
    if render_mode == 'none':
        return
    renders = os.path.join(ROOT, 'renders')
    os.makedirs(renders, exist_ok=True)
    is_test = opts['test']
    prefix = '_test_' if is_test else ''
    hero_res = (700, 525) if is_test else (1400, 1050)
    ortho_res = (700, 525) if is_test else (1200, 960)
    hero_samples = 24 if is_test else 128
    ortho_samples = 24 if is_test else 100

    cs.render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}sunglasses_hero.png'),
                   res=hero_res, samples=hero_samples)
    if render_mode == 'all':
        for key in ('front', 'threequarter', 'side', 'top', 'back'):
            cs.render_view(scene, cams[key],
                           os.path.join(renders, f'{prefix}sunglasses_{key}.png'),
                           res=ortho_res, samples=ortho_samples)
    scene.camera = cams['hero']
    print(f'[sunglasses] done in {time.time() - t0:.1f}s')


if __name__ == '__main__':
    main()
