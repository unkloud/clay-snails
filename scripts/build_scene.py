"""Build Terry and/or Pedro, save .blend files and render previews.

Usage:
  blender -b -P scripts/build_scene.py -- terry
  blender -b -P scripts/build_scene.py -- pedro --render hero
  blender -b -P scripts/build_scene.py -- duo --render hero
  blender -b -P scripts/build_scene.py -- terry --render all --test
Options after `--`:
  target: terry | pedro | duo
  --render none|hero|all   (default: hero)
  --test                   (half-res, fewer samples, renders to renders/_test_*.png)
  --no-save                (skip saving .blend)
"""
import bpy
import sys
import os
import math
import time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
from clay_studio import (
    build_body, build_stalk, build_eye_ball, build_shell,
    make_clay_material, make_studio_material, build_cyclorama,
    make_camera, add_area_light, setup_world, setup_render, render_view,
    new_collection, gauss,
)


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def make_terry_materials():
    return {
        'body': make_clay_material(
            'Clay_Body_Terry_Cream', base_hex='#EFCBAA', dark_hex='#D9B08F',
            light_hex='#FBE2CA', roughness=0.90, spec=0.24, sheen=0.14,
            coarse_bump=(5.0, 4.5, 0.20, 0.012),
            fine_bump=(165.0, 2.4, 0.34, 0.0038),
            color_noise_scale=3.2, fine_color_scale=27.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=0.0),
        'shell': make_clay_material(
            'Clay_Shell_Terry_Terracotta', base_hex='#9F4D26', dark_hex='#733417',
            light_hex='#BD683A', roughness=0.92, spec=0.21, sheen=0.09,
            coarse_bump=(6.5, 5.0, 0.34, 0.015),
            fine_bump=(150.0, 2.9, 0.56, 0.0055),
            color_noise_scale=4.0, fine_color_scale=48.0,
            ramp_positions=(0.36, 0.50, 0.64), seed_offset=3.7),
        'eyes': make_clay_material(
            'Clay_Eyes_Terry_Charcoal', base_hex='#292827', dark_hex='#191919',
            light_hex='#3D3C3B', roughness=0.79, spec=0.30, sheen=0.08,
            coarse_bump=(9.0, 4.0, 0.30, 0.010),
            fine_bump=(115.0, 2.8, 0.50, 0.0046),
            color_noise_scale=6.0, fine_color_scale=60.0,
            ramp_positions=(0.36, 0.50, 0.64), seed_offset=8.2),
    }


def make_pedro_materials():
    return {
        'body': make_clay_material(
            'Clay_Body_Pedro_Cream', base_hex='#F1D2B7', dark_hex='#DEB99B',
            light_hex='#FBE7D4', roughness=0.90, spec=0.24, sheen=0.14,
            coarse_bump=(4.8, 4.8, 0.24, 0.013),
            fine_bump=(155.0, 2.5, 0.36, 0.0040),
            color_noise_scale=3.0, fine_color_scale=25.0,
            ramp_positions=(0.35, 0.50, 0.65), seed_offset=1.4),
        'shell': make_clay_material(
            'Clay_Shell_Pedro_Caramel', base_hex='#AA5D39', dark_hex='#7F3E20',
            light_hex='#C57C51', roughness=0.93, spec=0.21, sheen=0.09,
            coarse_bump=(6.0, 5.2, 0.38, 0.016),
            fine_bump=(140.0, 2.9, 0.60, 0.0060),
            color_noise_scale=3.8, fine_color_scale=44.0,
            ramp_positions=(0.36, 0.50, 0.64), seed_offset=6.1),
        'eyes': make_clay_material(
            'Clay_Eyes_Pedro_Charcoal', base_hex='#323130', dark_hex='#202020',
            light_hex='#504F4D', roughness=0.79, spec=0.30, sheen=0.08,
            coarse_bump=(9.0, 4.0, 0.32, 0.011),
            fine_bump=(110.0, 2.8, 0.52, 0.0048),
            color_noise_scale=6.0, fine_color_scale=60.0,
            ramp_positions=(0.36, 0.50, 0.64), seed_offset=11.3),
    }


# ---------------------------------------------------------------------------
# Character specs
# ---------------------------------------------------------------------------

TERRY = {
    'name': 'Terry',
    'body_keys': [
        (-1.98, 0.055, 0.33, 0.39),
        (-1.94, 0.14, 0.27, 0.48),
        (-1.85, 0.25, 0.17, 0.56),
        (-1.68, 0.37, 0.075, 0.61),
        (-1.42, 0.47, 0.02, 0.66),
        (-1.15, 0.55, 0.0, 0.73),
        (-0.85, 0.60, 0.0, 0.82),
        (-0.50, 0.63, 0.0, 0.89),
        (-0.10, 0.64, 0.0, 0.92),
        (0.30, 0.635, 0.0, 0.92),
        (0.62, 0.615, 0.0, 0.925),
        (0.86, 0.575, 0.0, 0.965),
        (1.04, 0.52, 0.0, 1.015),
        (1.17, 0.44, 0.012, 1.00),
        (1.27, 0.32, 0.04, 0.91),
        (1.34, 0.17, 0.12, 0.72),
        (1.375, 0.05, 0.30, 0.52),
    ],
    'body_shape': None,
    'body_noise': (0.016, 1.25, 0.0045),
    'shell': {
        'cx': -0.12, 'cz': 1.64, 'rx': 1.035, 'rz': 0.865,
        'h_center': 0.54, 'h_edge': 0.425, 'rho0': 0.875,
        'turns': 2.15, 'theta0': 77.0, 'r_out': 0.985, 'r_in': 0.105,
        'groove_depth': 0.066, 'groove_width': 0.055, 'band_bulge': 0.016,
        'wobble': [(2, 0.012, 2.4), (3, 0.022, 0.55), (5, 0.013, 1.35), (7, 0.006, 0.2)],
        'notch': (math.radians(77.0), 0.020, 0.052),
        'dimple': {'dx': 0.0, 'dz': 0.0, 'sx': 0.083, 'sz': 0.083, 'depth': 0.028, 'angle_deg': 0.0},
        'n_theta': 352, 'n_face': 104, 'n_rim': 14,
        'noise_low': 0.007, 'noise_freq': 1.8, 'noise_fine': 0.0026, 'seed': 2.0,
    },
    'stalks': [
        {   # character's right (-Y): nearer to the main camera, sits lower and further forward
            'name': 'EyeStalk_R',
            'keys': [
                (1.03, -0.17, 0.86, 0.230),
                (1.09, -0.25, 1.12, 0.176),
                (1.17, -0.33, 1.34, 0.137),
                (1.27, -0.42, 1.54, 0.120),
                (1.37, -0.49, 1.72, 0.107),
                (1.445, -0.54, 1.86, 0.096),
            ],
            'ball': {'name': 'EyeBall_R', 'center': (1.455, -0.55, 1.90),
                     'radii': (0.185, 0.182, 0.195), 'rotation': (0.18, 0.32, 0.15),
                     'seed': 4.0, 'noise_low': 0.013, 'noise_fine': 0.0045, 'lump': 0.045},
        },
        {   # character's left (+Y): farther, taller, set back
            'name': 'EyeStalk_L',
            'keys': [
                (0.98, 0.19, 0.86, 0.230),
                (1.02, 0.27, 1.12, 0.176),
                (1.08, 0.36, 1.38, 0.137),
                (1.17, 0.45, 1.64, 0.120),
                (1.26, 0.52, 1.86, 0.107),
                (1.30, 0.55, 2.02, 0.096),
            ],
            'ball': {'name': 'EyeBall_L', 'center': (1.30, 0.56, 2.07),
                     'radii': (0.180, 0.185, 0.192), 'rotation': (-0.14, 0.28, -0.12),
                     'seed': 7.5, 'noise_low': 0.012, 'noise_fine': 0.0045, 'lump': 0.045},
        },
    ],
    'materials': make_terry_materials,
}


def _pedro_body_shape(xs, ws, zbs, zts):
    for i, x in enumerate(xs):
        # big rounded rear lobe, slightly narrower waist, full head/shoulder
        ws[i] += 0.045 * gauss(x, -1.48, 0.40) + 0.032 * gauss(x, 0.92, 0.34) - 0.025 * gauss(x, -0.22, 0.26)
        zts[i] += 0.036 * gauss(x, -1.46, 0.33) + 0.020 * gauss(x, 0.98, 0.26)
        # a tiny hand-made arch in the middle of the foot (subtle, still touches the ground elsewhere)
        zbs[i] += 0.018 * gauss(x, -0.32, 0.18)


PEDRO = {
    'name': 'Pedro',
    'body_keys': [
        (-1.95, 0.105, 0.31, 0.43),
        (-1.92, 0.21, 0.23, 0.51),
        (-1.84, 0.34, 0.13, 0.58),
        (-1.69, 0.46, 0.05, 0.64),
        (-1.48, 0.56, 0.01, 0.68),
        (-1.22, 0.65, 0.0, 0.70),
        (-0.90, 0.70, 0.0, 0.74),
        (-0.50, 0.71, 0.0, 0.81),
        (-0.15, 0.70, 0.0, 0.86),
        (0.20, 0.69, 0.0, 0.87),
        (0.55, 0.675, 0.0, 0.86),
        (0.82, 0.645, 0.0, 0.875),
        (1.03, 0.57, 0.005, 0.865),
        (1.18, 0.46, 0.025, 0.835),
        (1.30, 0.33, 0.065, 0.74),
        (1.38, 0.18, 0.15, 0.58),
        (1.415, 0.05, 0.32, 0.42),
    ],
    'body_shape': _pedro_body_shape,
    'body_noise': (0.028, 1.35, 0.0065),
    'shell': {
        'cx': -0.10, 'cz': 1.62, 'rx': 1.085, 'rz': 0.955,
        'h_center': 0.585, 'h_edge': 0.455, 'rho0': 0.875,
        'turns': 1.50, 'theta0': 92.0, 'r_out': 0.985, 'r_in': 0.19,
        'groove_depth': 0.100, 'groove_width': 0.086, 'band_bulge': 0.024,
        'wobble': [(2, 0.014, 1.7), (3, 0.026, 2.3), (5, 0.013, 0.6), (7, 0.006, 2.8)],
        'notch': (math.radians(92.0), 0.012, 0.060),
        'dimple': {'dx': 0.012, 'dz': 0.004, 'sx': 0.135, 'sz': 0.108, 'depth': 0.195, 'angle_deg': 20.0},
        'n_theta': 352, 'n_face': 104, 'n_rim': 14,
        'noise_low': 0.010, 'noise_freq': 1.7, 'noise_fine': 0.0032, 'seed': 5.0,
    },
    'stalks': [
        {   # character's right (-Y): lower and further forward, splayed wide
            'name': 'EyeStalk_R',
            'keys': [
                (1.06, -0.20, 0.72, 0.245),
                (1.09, -0.33, 0.89, 0.195),
                (1.14, -0.47, 1.05, 0.162),
                (1.21, -0.60, 1.20, 0.142),
                (1.29, -0.68, 1.33, 0.123),
                (1.345, -0.71, 1.43, 0.110),
            ],
            'ball': {'name': 'EyeBall_R', 'center': (1.36, -0.725, 1.49),
                     'radii': (0.185, 0.192, 0.193), 'rotation': (0.15, 0.30, 0.20),
                     'seed': 12.0, 'noise_low': 0.014, 'noise_fine': 0.005, 'lump': 0.055},
        },
        {   # character's left (+Y): slightly taller, set back
            'name': 'EyeStalk_L',
            'keys': [
                (1.01, 0.21, 0.72, 0.245),
                (1.03, 0.34, 0.90, 0.195),
                (1.07, 0.48, 1.07, 0.162),
                (1.12, 0.62, 1.24, 0.142),
                (1.18, 0.71, 1.38, 0.123),
                (1.225, 0.74, 1.50, 0.110),
            ],
            'ball': {'name': 'EyeBall_L', 'center': (1.24, 0.755, 1.56),
                     'radii': (0.180, 0.187, 0.188), 'rotation': (-0.10, 0.25, -0.15),
                     'seed': 15.5, 'noise_low': 0.014, 'noise_fine': 0.005, 'lump': 0.06},
        },
    ],
    'materials': make_pedro_materials,
}


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------

def build_character(spec, scene, coll_name=None, root_name=None):
    name = spec['name']
    coll = new_collection(coll_name or name, scene)
    root = bpy.data.objects.new(root_name or name, None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.4
    coll.objects.link(root)

    mats = spec['materials']()
    nl, fl, nf = spec['body_noise']
    body = build_body(f"{name}_Body", spec['body_keys'], coll, mats['body'],
                      n_x=150, n_phi=72, noise_low=nl, freq_low=fl,
                      noise_fine=nf, seed=1.7 if name == 'Terry' else 3.1,
                      extra_shape=spec['body_shape'])
    body.parent = root

    shell = build_shell(f"{name}_Shell", spec['shell'], coll, mats['shell'])
    shell.parent = root

    for st in spec['stalks']:
        stalk = build_stalk(f"{name}_{st['name']}", st['keys'], coll, mats['body'],
                            seed=4.0 if st['name'].endswith('_R') else 9.0)
        stalk.parent = root
        b = st['ball']
        ball = build_eye_ball(f"{name}_{b['name']}", b['center'], b['radii'],
                              b['rotation'], coll, mats['eyes'], segments=64, rings=32,
                              seed=b['seed'], noise_low=b['noise_low'],
                              noise_fine=b['noise_fine'], lump=b['lump'])
        ball.parent = root
    return root, coll


def build_studio(scene, target='terry'):
    coll = new_collection('Studio', scene)
    stage_mat = make_studio_material()
    if target == 'duo':
        cyc = build_cyclorama(coll, stage_mat, floor_r=15.8, cove_r=4.6, height=22.0)
    else:
        cyc = build_cyclorama(coll, stage_mat)
    setup_world(scene)

    key = add_area_light('Light_Key', (-4.2, -6.0, 5.4), (0.0, 0.0, 1.25), coll,
                         energy=820.0, color=(1.0, 0.86, 0.72), size=4.6)
    fill = add_area_light('Light_Fill', (5.4, -4.6, 2.9), (0.3, 0.0, 1.15), coll,
                          energy=240.0, color=(0.72, 0.83, 1.0), size=5.2)
    rim = add_area_light('Light_Rim', (1.8, 5.6, 4.9), (0.0, 0.0, 1.45), coll,
                         energy=680.0, color=(1.0, 0.80, 0.62), size=3.6)
    top = add_area_light('Light_TopSoft', (-0.5, -1.2, 7.2), (0.0, 0.0, 1.2), coll,
                         energy=160.0, color=(1.0, 0.94, 0.86), size=5.0)
    lights = {'key': key, 'fill': fill, 'rim': rim, 'top': top}

    cams = {}
    if target == 'duo':
        cams['hero'] = make_camera('Cam_Hero', (1.4, -15.9, 4.2), (-0.02, 0.0, 1.30), coll,
                                   lens=64.0, dof_target=(0.0, 0.0, 1.3), fstop=8.0)
        cams['front'] = make_camera('Cam_Front', (0.3, -7.0, 2.65), (-0.20, 0.0, 1.27), coll,
                                    ortho=True, ortho_scale=8.8)
        cams['threequarter'] = make_camera('Cam_ThreeQuarter', (4.0, -6.3, 3.6), (0.1, 0.0, 1.2), coll,
                                           ortho=True, ortho_scale=8.8)
    else:
        cams['hero'] = make_camera('Cam_Hero', (2.70, -8.30, 3.06), (0.10, 0.0, 1.18), coll,
                                   lens=68.0, dof_target=(0.2, 0.0, 1.3), fstop=6.3)
        cams['front'] = make_camera('Cam_Front', (0.0, -6.4, 2.0), (0.0, 0.0, 1.25), coll,
                                    ortho=True, ortho_scale=4.65)
        cams['threequarter'] = make_camera('Cam_ThreeQuarter', (3.2, -6.0, 3.15), (0.05, 0.0, 1.22), coll,
                                           ortho=True, ortho_scale=4.65)
        cams['side'] = make_camera('Cam_Side_HeadOn', (6.4, 0.0, 1.72), (0.05, 0.0, 1.25), coll,
                                   ortho=True, ortho_scale=3.65)
        cams['top'] = make_camera('Cam_Top', (0.0, -0.002, 10.0), (0.0, 0.0, 1.25), coll,
                                  ortho=True, ortho_scale=4.65)
        cams['back'] = make_camera('Cam_Back', (0.0, 6.4, 2.0), (0.0, 0.0, 1.25), coll,
                                   ortho=True, ortho_scale=4.65)
    scene.camera = cams['hero']
    return cams, lights


def reset_scene(scene_name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = scene_name
    return scene


def main():
    argv = sys.argv
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    target = 'terry'
    if args and not args[0].startswith('--'):
        target = args[0].lower()
    render_mode = 'hero'
    test = '--test' in args
    no_save = '--no-save' in args
    if '--render' in args:
        render_mode = args[args.index('--render') + 1].lower()
    if target not in ('terry', 'pedro', 'duo'):
        raise SystemExit('Unknown target: ' + target)

    t0 = time.time()
    scene_name = {'terry': 'Terry_Studio', 'pedro': 'Pedro_Studio', 'duo': 'Terry_And_Pedro_Studio'}[target]
    scene = reset_scene(scene_name)

    if target == 'terry':
        build_character(TERRY, scene)
        blend_name = 'Terry.blend'
    elif target == 'pedro':
        build_character(PEDRO, scene)
        blend_name = 'Pedro.blend'
    else:
        r1, _ = build_character(TERRY, scene, coll_name='Terry', root_name='Terry_Root')
        r1.location = (-2.28, -0.15, 0.0)
        r1.rotation_euler = (0.0, 0.0, math.radians(-3.0))
        r2, _ = build_character(PEDRO, scene, coll_name='Pedro', root_name='Pedro_Root')
        r2.location = (2.55, 0.18, 0.0)
        r2.rotation_euler = (0.0, 0.0, math.radians(3.0))
        blend_name = 'Terry_And_Pedro.blend'

    cams, lights = build_studio(scene, target)
    setup_render(scene, samples=128, res=(1600, 900) if target == 'duo' else (1500, 1200), exposure=0.15)
    bpy.context.view_layer.update()

    print(f'[{target}] built in {time.time() - t0:.1f}s')

    if not no_save:
        out_blend = os.path.join(ROOT, blend_name)
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)
        print(f'[{target}] saved {out_blend}')

    if render_mode == 'none':
        return

    renders = os.path.join(ROOT, 'renders')
    os.makedirs(renders, exist_ok=True)
    is_test = test or render_mode == 'test'
    prefix = '_test_' if is_test else ''

    def hero_res():
        if is_test:
            return (800, 450) if target == 'duo' else (750, 600)
        return (1600, 900) if target == 'duo' else (1500, 1200)

    def ortho_res():
        if is_test:
            return (640, 360) if target == 'duo' else (750, 600)
        return (1200, 675) if target == 'duo' else (1200, 960)

    if render_mode in ('hero', 'test'):
        render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}{target}_hero.png'),
                    res=hero_res(), samples=24 if is_test else 160)
    elif render_mode == 'all':
        render_view(scene, cams['hero'], os.path.join(renders, f'{prefix}{target}_hero.png'),
                    res=hero_res(), samples=24 if is_test else 160)
        for key, cam in cams.items():
            if key == 'hero':
                continue
            if target == 'duo' and key not in ('front', 'threequarter'):
                continue
            render_view(scene, cam, os.path.join(renders, f'{prefix}{target}_{key}.png'),
                        res=ortho_res(), samples=24 if is_test else 110)
    # restore hero camera in memory (file was already saved with hero active)
    scene.camera = cams['hero']
    print(f'[{target}] done in {time.time() - t0:.1f}s')


if __name__ == '__main__':
    main()
