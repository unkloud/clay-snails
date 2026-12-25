"""Build the hollow clay Christmas stockings for Terry & Pedro.

Usage:
  blender -b -P scripts/build_stockings.py -- plaid --render all
  blender -b -P scripts/build_stockings.py -- pink  --render all
  blender -b -P scripts/build_stockings.py -- duo   --render hero
  blender -b -P scripts/build_stockings.py -- props --render hero
  blender -b -P scripts/build_stockings.py -- all   --render all

Options after `--`:
  target: plaid | pink | duo | props | all
  --render none|hero|all   (default: hero)
  --test                   (low-res, low-sample previews as renders/_test_*.png)
  --no-save                (do not write .blend files)

Outputs:
  Stocking_Plaid.blend, Stocking_Pink.blend, Stockings_Duo.blend,
  Stockings_Props.blend (git-ignored, regenerate at will)
  renders/stockings_*.png

Two colourways, both true hollow shells:
  * plaid -- Terry's stocking: lime/blue tartan, ribbed lime cuff, smiley, blue
    star with a gold gem, butterfly, two rows of lime + amber rhinestones, a
    foot row of gold gems, white toe & heel patches.
  * pink  -- Pedro's stocking: dusty-pink clay, two grumpy green gift-bringers
    in red Santa coats, pink scallop shell, lime + amber rhinestone rows, a
    curving gold-gem trail on the foot, white toe & heel patches.
"""
import bpy
import bmesh
import sys
import os
import math
import time
import json
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import stocking_studio as ss
from stocking_studio import (
    StockingShape, build_shell, make_stocking_materials, build_toe_patch,
    build_heel_patch, add_gem_row, add_gem_trail, build_grouch_figure,
    build_smiley, build_star, build_butterfly, build_shell_sticker,
    build_gift_box, mirror_mesh_objects_x, build_stocking_studio,
    verify_shell, gift_fit_report, mesh_bounds, new_collection,
)

# ---------------------------------------------------------------------------
# Decorations
# ---------------------------------------------------------------------------

def _gem_xs6(x0=-0.335, step=0.134):
    return [x0 + i * step for i in range(6)]


def build_plaid_decor(shape, coll, mats, pfx):
    objs = []
    objs.append(build_toe_patch(shape, coll, mats['white'], f'{pfx}_Patch_Toe'))
    objs.append(build_heel_patch(shape, coll, mats['white'], f'{pfx}_Patch_Heel',
                                 t0=0.602, phi0=0.40, dt=0.052, dphi=0.80, mirror=1.0))
    objs += build_star(shape, coll, mats, f'{pfx}_Star', 0.215, 3.045, radius=0.135)
    objs += build_butterfly(shape, coll, mats, f'{pfx}_Butterfly', -0.155, 3.035, scale=0.86)
    objs += add_gem_row(shape, coll, mats['lime_gem'], f'{pfx}_GemRowA',
                        _gem_xs6(), 2.800, 0.058, height=0.96, twist0=0.20)
    objs += add_gem_row(shape, coll, mats['gold_gem'], f'{pfx}_GemRowB',
                        _gem_xs6(), 2.610, 0.058, height=0.96, twist0=0.44)
    objs += build_smiley(shape, coll, mats, f'{pfx}_Smiley', 1.30, 0.555, radius=0.185)
    objs += add_gem_row(shape, coll, mats['gold_gem'], f'{pfx}_GemRowFoot',
                        [0.700 + i * 0.138 for i in range(6)], 0.245, 0.055,
                        height=0.92, twist0=0.10)
    return objs


def build_pink_decor(shape, coll, mats, pfx):
    objs = []
    objs.append(build_toe_patch(shape, coll, mats['white'], f'{pfx}_Patch_Toe'))
    objs.append(build_heel_patch(shape, coll, mats['white'], f'{pfx}_Patch_Heel',
                                 t0=0.602, phi0=0.42, dt=0.052, dphi=0.80, mirror=1.0))
    # two pressed-clay grumpy gift-bringers
    objs += build_grouch_figure(shape, coll, mats, f'{pfx}_GrouchLeg', -0.085, 2.820, s=0.82)
    objs += build_grouch_figure(shape, coll, mats, f'{pfx}_GrouchFoot', 1.220, 0.470, s=0.64)
    # pink scallop sticker riding beside the leg figure
    objs += build_shell_sticker(shape, coll, mats, f'{pfx}_Shell', 0.200, 2.265, radius=0.145)
    # two rows of rhinestones across the leg
    objs += add_gem_row(shape, coll, mats['lime_gem'], f'{pfx}_GemRowA',
                        _gem_xs6(), 2.060, 0.058, height=0.96, twist0=0.16)
    objs += add_gem_row(shape, coll, mats['gold_gem'], f'{pfx}_GemRowB',
                        _gem_xs6(), 1.880, 0.058, height=0.96, twist0=0.41)
    # curving amber-gold trail from the leg down onto the foot
    trail = [(0.015, 1.590), (0.065, 1.420), (0.145, 1.240), (0.265, 1.055),
             (0.415, 0.885), (0.590, 0.755), (0.775, 0.665), (0.900, 0.600)]
    objs += add_gem_trail(shape, coll, mats['gold_gem'], f'{pfx}_GemTrail',
                          trail, radius=0.059, height=0.94)
    return objs


# ---------------------------------------------------------------------------
# Stocking builders
# ---------------------------------------------------------------------------

def build_plaid_model(scene, mats, gifts_coll, pfx='Stocking_Plaid', with_gifts=True,
                      with_decor=True):
    shape = StockingShape(cuff=True, n_phi=104, n_out=210, n_in=188)
    coll = new_collection(pfx, scene)
    root = bpy.data.objects.new(f'{pfx}_Root', None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.4
    coll.objects.link(root)
    shell = build_shell(shape, coll, mats, f'{pfx}_Shell',
                        mats['plaid'], mats['plaid_lip'], mats['plaid_cuff'],
                        mats['plaid_inner'], seed=3.3)
    decor = build_plaid_decor(shape, coll, mats, pfx) if with_decor else []
    gift_coll = gifts_coll if gifts_coll is not None else coll
    gifts = []
    if with_gifts:
        gifts += build_gift_box(f'{pfx}_Gift_Lower', gift_coll, mats,
                                center=(-0.048, 0.004, 2.860), size=(0.45, 0.28, 0.62),
                                rot_deg=6.0, box_mat='cream', ribbon_mat='red')
        gifts += build_gift_box(f'{pfx}_Gift_Upper', gift_coll, mats,
                                center=(-0.078, -0.004, 3.485), size=(0.30, 0.23, 0.56),
                                rot_deg=-10.0, box_mat='blue', ribbon_mat='yellow')
    objs = [shell] + decor + gifts
    for o in objs:
        o.parent = root
    return {'style': 'plaid', 'root': root, 'coll': coll, 'shape': shape,
            'shell': shell, 'decor': decor, 'gifts': gifts, 'meshes': objs,
            'mirrored_x': False, 'verify': None}


def build_pink_model(scene, mats, gifts_coll, pfx='Stocking_Pink', with_gifts=True):
    shape = StockingShape(cuff=False, n_phi=104, n_out=210, n_in=188)
    coll = new_collection(pfx, scene)
    root = bpy.data.objects.new(f'{pfx}_Root', None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.4
    coll.objects.link(root)
    shell = build_shell(shape, coll, mats, f'{pfx}_Shell',
                        mats['pink'], mats['pink_lip'], None,
                        mats['pink_inner'], seed=7.1)
    decor = build_pink_decor(shape, coll, mats, pfx)
    gift_coll = gifts_coll if gifts_coll is not None else coll
    gifts = []
    if with_gifts:
        gifts += build_gift_box(f'{pfx}_Gift_Lower', gift_coll, mats,
                                center=(-0.046, 0.006, 2.850), size=(0.44, 0.27, 0.60),
                                rot_deg=5.0, box_mat='red', ribbon_mat='yellow')
        gifts += build_gift_box(f'{pfx}_Gift_Upper', gift_coll, mats,
                                center=(-0.080, 0.000, 3.480), size=(0.29, 0.22, 0.55),
                                rot_deg=10.0, box_mat='white', ribbon_mat='red')
    objs = [shell] + decor + gifts
    for o in objs:
        o.parent = root
    return {'style': 'pink', 'root': root, 'coll': coll, 'shape': shape,
            'shell': shell, 'decor': decor, 'gifts': gifts, 'meshes': objs,
            'mirrored_x': False, 'verify': None}


def mirror_model(model):
    mirror_mesh_objects_x(model['meshes'])
    model['mirrored_x'] = True
    return model


def place_model(model, x=0.0, y=0.0, z=0.0, rot_z_deg=0.0):
    model['root'].location = (x, y, z)
    model['root'].rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))


def verify_and_report(model, report):
    shape = model['shape']
    pfx = model['shell'].name.replace('_Shell', '')
    mirrored = bool(model.get('mirrored_x', False))
    v = verify_shell(shape, model['shell'], label=pfx, mirror_x=mirrored)
    c = shape.cavity_stats()
    v['cavity'] = c
    v['gifts'] = len(model['gifts'])
    v['gift_fit'] = gift_fit_report(shape, model['gifts'], mirror_x=mirrored)
    v['bounds'] = mesh_bounds([model['shell']])
    model['verify'] = v
    report.append(v)
    print(f"[{pfx}] shell: {v['verts']} verts / {v['faces']} faces, "
          f"non-manifold={v['non_manifold_edges']}, boundary={v['boundary_edges']}, "
          f"euler={v['euler']}, volume={v['shell_volume']:.3f}, open-mouth={v['mouth_clear']} "
          f"(ray z={v['mouth_ray_hit_z']:.2f})")
    print(f"[{pfx}] cavity: {c['volume']:.3f} units^3, opening "
          f"{c['opening_w']:.2f} x {c['opening_d']:.2f}, depth {c['depth']:.2f} "
          f"(mouth z={c['mouth_z']:.2f}, floor z={c['floor_z']:.2f})")
    g = v['gift_fit']
    b = v['bounds']
    print(f"[{pfx}] bounds: x {b['x'][0]:.2f}..{b['x'][1]:.2f} (w {b['x'][1] - b['x'][0]:.2f}), "
          f"y {b['y'][0]:.2f}..{b['y'][1]:.2f} (d {b['y'][1] - b['y'][0]:.2f}), "
          f"z {b['z'][0]:.2f}..{b['z'][1]:.2f} (h {b['z'][1] - b['z'][0]:.2f})")
    print(f"[{pfx}] gift fit: {g['gift_points_below_mouth']} sample points below mouth, "
          f"outside={g['gift_points_outside']}, min wall clearance="
          f"{g['min_wall_clearance'] if g['min_wall_clearance'] is None else round(g['min_wall_clearance'], 3)}, "
          f"inside={g['gifts_inside']}")
    if not v['ok']:
        raise RuntimeError(f'verification failed for {pfx}: {v}')
    if not g['gifts_inside']:
        raise RuntimeError(f'gift fit failed for {pfx}: {g}')
    return v


# ---------------------------------------------------------------------------
# Scenes
# ---------------------------------------------------------------------------

def render_preview(scene, cams, key, filepath, res, samples, is_test):
    prefix = '_test_' if is_test else ''
    d = os.path.dirname(filepath)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, prefix + os.path.basename(filepath))
    cs.render_view(scene, cams[key], path, res=res, samples=samples)
    print('  rendered', path)


def build_solo(style):
    label = 'Plaid' if style == 'plaid' else 'Pink'
    scene = reset_scene(f'Stocking_{label}_Studio')
    mats = make_stocking_materials()
    gifts_coll = new_collection('Gifts', scene)
    if style == 'plaid':
        model = build_plaid_model(scene, mats, gifts_coll, pfx='Stocking_Plaid')
    else:
        model = build_pink_model(scene, mats, gifts_coll, pfx='Stocking_Pink')
    cams, _ = build_stocking_studio(scene, 'solo')
    cs.setup_render(scene, samples=160, res=(1500, 1200), exposure=0.10)
    bpy.context.view_layer.update()
    report = []
    verify_and_report(model, report)
    return scene, cams, model, report, f'Stocking_{label}.blend'


def build_duo():
    scene = reset_scene('Stockings_Duo_Studio')
    mats = make_stocking_materials()
    gifts_coll = new_collection('Gifts', scene)
    plaid = build_plaid_model(scene, mats, gifts_coll, pfx='Stocking_Plaid')
    pink = build_pink_model(scene, mats, gifts_coll, pfx='Stocking_Pink')
    mirror_model(pink)
    place_model(plaid, x=-2.95, y=0.0, z=0.0)
    place_model(pink, x=+2.95, y=0.0, z=0.0)
    cams, _ = build_stocking_studio(scene, 'duo')
    cs.setup_render(scene, samples=160, res=(1600, 900), exposure=0.10)
    bpy.context.view_layer.update()
    report = []
    verify_and_report(plaid, report)
    verify_and_report(pink, report)
    return scene, cams, [plaid, pink], report, 'Stockings_Duo.blend'


def build_props():
    import build_scene as bs
    scene = reset_scene('Stockings_And_Snails_Studio')
    mats = make_stocking_materials()
    gifts_coll = new_collection('Gifts', scene)
    plaid = build_plaid_model(scene, mats, gifts_coll, pfx='Stocking_Plaid')
    pink = build_pink_model(scene, mats, gifts_coll, pfx='Stocking_Pink')
    mirror_model(pink)
    place_model(plaid, x=-4.32, y=1.02, z=0.0, rot_z_deg=-6.0)
    place_model(pink, x=+4.32, y=1.02, z=0.0, rot_z_deg=6.0)
    terry, _ = bs.build_character(bs.TERRY, scene, coll_name='Terry', root_name='Terry_Root')
    terry.location = (-1.95, -1.30, 0.0)
    terry.rotation_euler = (0.0, 0.0, math.radians(6.0))
    pedro, _ = bs.build_character(bs.PEDRO, scene, coll_name='Pedro', root_name='Pedro_Root')
    pedro.location = (1.95, -1.30, 0.0)
    pedro.rotation_euler = (0.0, 0.0, math.radians(-6.0))
    cams, _ = build_stocking_studio(scene, 'props')
    cs.setup_render(scene, samples=160, res=(1600, 900), exposure=0.10)
    bpy.context.view_layer.update()
    report = []
    verify_and_report(plaid, report)
    verify_and_report(pink, report)
    return scene, cams, [plaid, pink], report, 'Stockings_Props.blend'


def bisect_cut(objs, cut_mat, plane_y=0.0, plane_step=0.0):
    """Slice off the front half (y < plane_y) and cap the cut with `cut_mat`.

    `plane_step` nudges each object's cutting plane slightly further back so
    overlapping section caps never sit exactly on top of each other (which
    would otherwise cause shadow-ray artifacts in Cycles).
    """
    for oi, ob in enumerate(objs):
        if ob.type != 'MESH':
            continue
        plane_y += oi * plane_step
        me = ob.data
        if cut_mat.name not in [m.name for m in me.materials]:
            me.materials.append(cut_mat)
        cut_idx = len(me.materials) - 1
        bm = bmesh.new()
        bm.from_mesh(me)
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5,
                               plane_co=(0.0, plane_y, 0.0), plane_no=(0.0, 1.0, 0.0),
                               clear_inner=True, clear_outer=False)
        bm.normal_update()
        # boundary loops that lie exactly on the cutting plane become section caps
        cut_edges = [e for e in bm.edges if e.is_boundary and
                     all(abs(v.co.y - plane_y) < 1e-4 for v in e.verts)]
        if cut_edges:
            bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.normal_update()
        for f in bm.faces:
            if abs(f.normal.y) > 0.999 and all(abs(v.co.y - plane_y) < 1e-4 for v in f.verts):
                f.material_index = cut_idx
        bm.to_mesh(me)
        bm.free()
        me.update()


def build_cutaway():
    """Sectioned plaid stocking (front half removed) to show walls, cavity and gifts."""
    scene = reset_scene('Stocking_Cutaway_Studio')
    mats = make_stocking_materials()
    gifts_coll = new_collection('Gifts', scene)
    model = build_plaid_model(scene, mats, gifts_coll, pfx='Stocking_Plaid',
                              with_gifts=True, with_decor=False)
    bisect_cut([model['shell']], mats['cut'], plane_y=0.0)
    bisect_cut(model['gifts'], mats['cut'], plane_y=0.006, plane_step=0.0008)
    cams, _ = build_stocking_studio(scene, 'solo')
    cams['hero'] = cs.make_camera('Cam_Cutaway', (2.6, -9.6, 2.95), (0.92, 0.0, 1.88),
                                  scene.collection, ortho=True, ortho_scale=5.42)
    scene.camera = cams['hero']
    cs.setup_render(scene, samples=160, res=(1400, 1100), exposure=0.10)
    bpy.context.view_layer.update()
    report = []
    verify_and_report(model, report)
    return scene, cams, [model], report, 'Stocking_Cutaway.blend'


def reset_scene(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = name
    return scene


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    argv = sys.argv
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    target = 'plaid'
    if args and not args[0].startswith('--'):
        target = args[0].lower()
    render_mode = 'hero'
    if '--render' in args:
        render_mode = args[args.index('--render') + 1].lower()
    is_test = '--test' in args
    no_save = '--no-save' in args
    allowed = ('plaid', 'pink', 'duo', 'props', 'cutaway', 'all')
    if target not in allowed:
        raise SystemExit('Unknown target: ' + target + '  (choose from ' + ', '.join(allowed) + ')')

    targets = ('plaid', 'pink', 'duo', 'props', 'cutaway') if target == 'all' else (target,)
    renders = os.path.join(ROOT, 'renders')
    all_reports = []
    t_all = time.time()

    for tgt in targets:
        t0 = time.time()
        if tgt == 'plaid':
            scene, cams, models, report, blend_name = build_solo('plaid')
        elif tgt == 'pink':
            scene, cams, models, report, blend_name = build_solo('pink')
        elif tgt == 'duo':
            scene, cams, models, report, blend_name = build_duo()
        elif tgt == 'cutaway':
            scene, cams, models, report, blend_name = build_cutaway()
        else:
            scene, cams, models, report, blend_name = build_props()
        all_reports += report
        print(f'[{tgt}] built in {time.time() - t0:.1f}s')

        if not no_save:
            out_blend = os.path.join(ROOT, blend_name)
            bpy.ops.wm.save_as_mainfile(filepath=out_blend)
            print(f'[{tgt}] saved {out_blend}')

        if render_mode != 'none':
            if tgt in ('plaid', 'pink'):
                style = tgt
                if render_mode == 'all':
                    render_preview(scene, cams, 'hero', os.path.join(renders, f'stockings_{style}_hero.png'),
                                   (750, 600) if is_test else (1500, 1200), 24 if is_test else 192, is_test)
                    for key, out in (('front', 'front'), ('threequarter', 'threequarter'),
                                     ('top', 'top'), ('side', 'side')):
                        render_preview(scene, cams, key, os.path.join(renders, f'stockings_{style}_{out}.png'),
                                       (600, 480) if is_test else (1200, 960),
                                       24 if is_test else 128, is_test)
                else:
                    render_preview(scene, cams, 'hero', os.path.join(renders, f'stockings_{style}_hero.png'),
                                   (750, 600) if is_test else (1500, 1200), 24 if is_test else 192, is_test)
            elif tgt == 'duo':
                render_preview(scene, cams, 'hero', os.path.join(renders, 'stockings_hero.png'),
                               (800, 450) if is_test else (1600, 900), 24 if is_test else 192, is_test)
            elif tgt == 'props' and render_mode in ('hero', 'all'):
                render_preview(scene, cams, 'hero', os.path.join(renders, 'stockings_props.png'),
                               (800, 450) if is_test else (1600, 900), 24 if is_test else 192, is_test)
            elif tgt == 'cutaway' and render_mode in ('hero', 'all'):
                render_preview(scene, cams, 'hero', os.path.join(renders, 'stockings_cutaway.png'),
                               (700, 550) if is_test else (1400, 1100), 24 if is_test else 160, is_test)
        print(f'[{tgt}] done in {time.time() - t0:.1f}s')

    # compact machine-readable report (useful for README numbers)
    if target == 'all' and not is_test:
        spec_path = os.path.join(ROOT, 'stockings_specs.json')
        with open(spec_path, 'w') as f:
            json.dump(all_reports, f, indent=2)
        print('wrote', spec_path)
    print(f'[all] total {time.time() - t_all:.1f}s')


if __name__ == '__main__':
    main()
