"""Build the standalone wind-fluttering plaid scarf prop (prop_scarf) + hero renders.

Same coral tartan-wool scarf as worn by the Snowman, laid out as an independent
tabletop prop: flat wrapped loop, long front tail and short back tail resting
on z = 0, rigged with `prop_scarf_rig` (`scarf`, `scarf_tail_01..05`,
`scarf_end_01..04`) so the `scarf_wind` clip makes it ripple and lift.

Usage (inside Blender, from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_scarf.py -- --render all
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_scarf.py -- --render none
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_scarf.py -- --render hero --test

Options after `--`:
  --render none|hero|all   (default: hero)   --test (quick low-res previews)
  --no-save                (do not write Scarf.blend)
  --out PATH               (override .blend path; relative to clay-snails/)

Outputs:
  Scarf.blend (git-ignored, regenerate any time)
  renders/scarf_hero.png, scarf_front.png, scarf_threequarter.png,
  scarf_side.png, scarf_top.png, scarf_back.png (+ _test_* for --test)
"""
import bpy
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import copyright_notice as cn
import scarf_studio as scf


def build_prop_scene(scene, coll_name='Scarf', root_name='Scarf'):
    import rig_scarf
    coll = cs.new_collection(coll_name, scene)
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.3
    coll.objects.link(root)
    mats = scf.make_scarf_materials()
    groups = scf.build_scarf_meshes('Scarf', coll, mats, placement='display')
    for objs in groups.values():
        for obj in objs:
            obj.parent = root
    arm = rig_scarf.build_prop_rig(coll, root, 'prop_scarf', prefix='Scarf', placement='display')
    root['wearable_prop'] = True
    root['worn_by'] = 'char_snowman'
    root['wind_clip'] = 'scarf_wind'
    root['rest_placement'] = 'display'
    cn.stamp_root(root, asset_id='prop_scarf')
    cn.stamp_collection(coll, 'prop_scarf')
    return root, coll, arm


def build_studio(scene):
    coll = cs.new_collection('Studio', scene)
    stage_mat = cs.make_studio_material()
    cs.build_cyclorama(coll, stage_mat, floor_r=8.0, cove_r=3.6, height=20.0)
    cs.setup_world(scene, color=(0.012, 0.010, 0.009), strength=0.58)

    key = cs.add_area_light('Light_Key', (-2.7, -3.5, 3.7), (0.0, -0.05, 0.22), coll,
                            energy=430.0, color=(1.0, 0.88, 0.76), size=3.2)
    fill = cs.add_area_light('Light_Fill', (3.5, -2.9, 2.2), (0.10, -0.05, 0.20), coll,
                             energy=145.0, color=(0.74, 0.84, 1.0), size=3.6)
    rim = cs.add_area_light('Light_Rim', (1.3, 3.3, 2.9), (0.0, 0.05, 0.24), coll,
                            energy=420.0, color=(1.0, 0.81, 0.64), size=2.6)
    rim2 = cs.add_area_light('Light_RimLeft', (-2.8, 2.4, 2.4), (-0.15, 0.05, 0.22), coll,
                             energy=170.0, color=(0.78, 0.86, 1.0), size=2.2)
    top = cs.add_area_light('Light_TopSoft', (-0.2, -0.8, 4.8), (0.0, 0.0, 0.24), coll,
                            energy=135.0, color=(1.0, 0.94, 0.86), size=3.4)
    lights = {'key': key, 'fill': fill, 'rim': rim, 'rim2': rim2, 'top': top}

    cams = {}
    cams['hero'] = cs.make_camera('Cam_Hero', (2.15, -3.85, 2.02), (0.02, -0.08, 0.23),
                                  coll, lens=58.0, dof_target=(0.0, -0.32, 0.16), fstop=7.1)
    cams['front'] = cs.make_camera('Cam_Front', (0.0, -7.0, 0.55), (0.0, 0.0, 0.30), coll,
                                   ortho=True, ortho_scale=3.0)
    cams['threequarter'] = cs.make_camera('Cam_ThreeQuarter', (4.2, -5.2, 4.6),
                                          (0.0, 0.0, 0.20), coll, ortho=True,
                                          ortho_scale=3.0)
    cams['threequarter2'] = cs.make_camera('Cam_ThreeQuarterLeft', (-4.2, -5.2, 4.6),
                                           (0.0, 0.0, 0.20), coll, ortho=True,
                                           ortho_scale=3.0)
    cams['side'] = cs.make_camera('Cam_Side', (7.0, 0.0, 0.55), (0.0, 0.0, 0.30), coll,
                                  ortho=True, ortho_scale=3.0)
    cams['top'] = cs.make_camera('Cam_Top', (0.0, 0.0, 8.0), (0.0, 0.0, 0.20), coll,
                                 ortho=True, ortho_scale=3.0)
    cams['back'] = cs.make_camera('Cam_Back', (0.0, 7.0, 0.55), (0.0, 0.0, 0.30), coll,
                                  ortho=True, ortho_scale=3.0)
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
    scene.name = 'Scarf_Studio'

    root, coll, arm = build_prop_scene(scene)
    cams, lights = build_studio(scene)
    cs.setup_render(scene, samples=128, res=(1400, 1050), exposure=0.15)

    cn.stamp_scene(scene, asset_id='prop_scarf')
    scene['prop'] = 'Scarf'
    scene['project'] = 'clay-snails'
    scene['license_notice'] = 'See COPYRIGHT.md; commercial use requires prior written permission.'

    bpy.context.view_layer.update()
    meshes = [o for o in coll.all_objects if o.type == 'MESH']
    print(f'[scarf] built in {time.time() - t0:.1f}s; root={root.name}, '
          f'objects={len(coll.all_objects)}, meshes={len(meshes)}, '
          f'verts={sum(len(o.data.vertices) for o in meshes)}, '
          f'bones={len(arm.data.bones)}')

    if opts['save']:
        out_blend = opts['out'] or os.path.join(ROOT, 'Scarf.blend')
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)
        print(f'[scarf] saved {out_blend}')

    render_mode = opts['render']
    if render_mode == 'none':
        return
    renders = os.path.join(ROOT, 'renders')
    os.makedirs(renders, exist_ok=True)
    is_test = opts['test']
    prefix = '_test_' if is_test else ''
    hero_res = (700, 525) if is_test else (1400, 1050)
    ortho_res = (750, 600) if is_test else (1200, 960)
    hero_samples = 24 if is_test else 128
    ortho_samples = 24 if is_test else 100

    cs.render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}scarf_hero.png'),
                   res=hero_res, samples=hero_samples)
    if render_mode == 'all':
        for key in ('front', 'threequarter', 'threequarter2', 'side', 'top', 'back'):
            cs.render_view(scene, cams[key],
                           os.path.join(renders, f'{prefix}scarf_{key}.png'),
                           res=ortho_res, samples=ortho_samples)
    scene.camera = cams['hero']
    print(f'[scarf] done in {time.time() - t0:.1f}s')


if __name__ == '__main__':
    main()
