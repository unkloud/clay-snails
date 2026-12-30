"""Build Shadow -- the dark twin of the cute clay snowman -- as a standalone model.

Same snowball silhouette and draped scarf geometry as Snowman, restyled as his
creepy doppelganger: ashen grey snow, black draped scarf worn lower on the
shoulders, black sewing-button eyes with real holes + bone-coloured X stitches,
a burnt-ember carrot nose and a charcoal downturned mouth (drooping corners,
angry).  Also registered as the reusable asset `char_snowman_dark`.

Usage (inside Blender, from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_snowman_dark.py -- --render all
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_snowman_dark.py -- --render hero --test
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
import build_snowman as bs
import rig_snowman


def build_scene(scene, coll_name=None, root_name=None, asset_id='SnowmanDark'):
    root, coll = bs.build_character(bs.SNOWMAN_DARK, scene, coll_name=coll_name,
                                    root_name=root_name)
    arm = rig_snowman.build_rig(bs.SNOWMAN_DARK, coll, root, asset_id)
    cn.stamp_root(root, asset_id=asset_id)
    cn.stamp_collection(coll, asset_id)
    return root, coll, arm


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
        raise SystemExit('Unknown --render value')
    if opts['out'] and not os.path.isabs(opts['out']):
        opts['out'] = os.path.join(ROOT, opts['out'])
    return opts


def main():
    opts = parse_args(sys.argv)
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'SnowmanDark_Studio'

    root, coll, arm = build_scene(scene)
    cams, lights = bs.build_studio(scene, with_hat=False)
    cs.setup_render(scene, samples=128, res=(1500, 1200), exposure=0.14)

    cn.stamp_scene(scene, asset_id='SnowmanDark')
    scene['character'] = 'SnowmanDark'
    scene['variant'] = 'shadow'
    scene['project'] = 'clay-snails'
    scene['license_notice'] = 'See COPYRIGHT.md; commercial use requires prior written permission.'

    bpy.context.view_layer.update()
    meshes = [o for o in coll.all_objects if o.type == 'MESH']
    print(f'[shadow] built in {time.time() - t0:.1f}s; root={root.name}, '
          f'objects={len(coll.all_objects)}, meshes={len(meshes)}, '
          f'verts={sum(len(o.data.vertices) for o in meshes)}, bones={len(arm.data.bones)}')

    if opts['save']:
        out_blend = opts['out'] or os.path.join(ROOT, 'SnowmanDark.blend')
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)
        print(f'[shadow] saved {out_blend}')

    if opts['render'] == 'none':
        return
    renders = os.path.join(ROOT, 'renders')
    os.makedirs(renders, exist_ok=True)
    is_test = opts['test']
    prefix = '_test_' if is_test else ''
    hero_res = (750, 600) if is_test else (1500, 1200)
    ortho_res = (750, 600) if is_test else (1200, 960)
    spp_hero = 24 if is_test else 160
    spp_ortho = 24 if is_test else 110

    cs.render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}snowman_dark_hero.png'),
                   res=hero_res, samples=spp_hero)
    if opts['render'] == 'all':
        cs.render_view(scene, cams['closeup'], os.path.join(renders, f'{prefix}snowman_dark_closeup.png'),
                       res=hero_res, samples=spp_hero)
        for key in ('front', 'threequarter', 'side', 'top', 'back'):
            cs.render_view(scene, cams[key],
                           os.path.join(renders, f'{prefix}snowman_dark_{key}.png'),
                           res=ortho_res, samples=spp_ortho)
    scene.camera = cams['hero']
    print(f'[shadow] done in {time.time() - t0:.1f}s')


if __name__ == '__main__':
    main()
