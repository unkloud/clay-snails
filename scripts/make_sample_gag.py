"""Sample Pingu-style mini gag on the practice stage: "The stocking twitched!".

Beats (3.0 s / 24 fps / on twos = 36 poses at odd frames, no dialogue, fixed camera):
  0.0-0.7s  Terry lifts his eyes to look up at his plaid stocking, blinks.
  0.7-1.6s  Pedro notices Terry and leans his eyes toward him.
  1.3-1.6s  the plaid stocking squashes down (anticipation) ...
  1.6s      ... and TWITCHES up with a pop.
  1.6-2.1s  Terry jumps back wide-eyed; Pedro reacts half a beat later.
  2.1-2.9s  both recover, blink, turn and look at each other.
  2.9-3.0s  hold.

Built on stage_template.blend (linked assets); saves shots/first-gag.blend,
then render it with scripts/render_stage.py.

Usage (inside Blender, from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/make_sample_gag.py
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/render_stage.py -- --blend shots/first-gag.blend --name first-gag
"""
import bpy
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import yaml_lite
import anim_lib
from mathutils import Vector

TAU = 2.0 * math.pi
FPS = 24
N_POSES = 36
POSE_FRAMES = list(range(1, 1 + 2 * N_POSES, 2))  # 1, 3, ..., 71


def KF(i, keys):
    """Eased interpolation through (pose_index, value) keys."""
    if i <= keys[0][0]:
        return float(keys[0][1])
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if i <= b:
            if b == a:
                return float(vb)
            t = (i - a) / float(b - a)
            t = t * t * (3.0 - 2.0 * t)
            return va + (vb - va) * t
    return float(keys[-1][1])


def blink(i, center):
    d = abs(i - center)
    return 1.0 - 0.72 * (1.0 - d) if d < 1.0 else 1.0


# Rig notes (verified with test renders):
#   body_head x < 0 raises the eye stalks upright (alert); x > 0 tucks them back behind the shell.
#   body_head z > 0 turns left (towards the plaid stocking / Terry), z < 0 turns right (towards Pedro).
#   stalk rx < 0 leans left / back, rx > 0 leans right / front; ry > 0 reaches forward.
# ---------------------------------------------------------------------------


def pose_terry(ctrl, i, t):
    bob = 0.007 * math.sin(TAU * 0.7 * t)
    sway = math.sin(TAU * 1.0 * t)
    ctrl.root_pose(
        offset=(KF(i, [(0, 0), (19, 0), (21, 0.045), (24, 0.025), (30, 0), (35, 0)]),
                KF(i, [(0, 0), (19, 0), (21, -0.05), (24, -0.028), (30, 0), (35, 0)]),
                KF(i, [(0, 0), (3, 0), (4, -0.012), (8, 0.022), (14, 0.018), (19, 0.022),
                       (21, 0.05), (24, 0.03), (30, 0.004), (35, 0.004)]) + bob),
        rot_deg=(KF(i, [(0, 0), (19, 0), (21, 2.0), (24, 0.8), (29, 0), (35, 0)]),
                 0.0,
                 KF(i, [(0, 0), (4, 0), (8, 2.5), (18, 2.5), (21, -2.0), (26, -3.0),
                        (30, -2.5), (35, -2.5)])),
        scale=(KF(i, [(0, 1), (3, 1), (4, 1.012), (8, 0.985), (19, 0.985), (21, 0.955),
                      (24, 0.985), (30, 1.0), (35, 1.0)]),
               KF(i, [(0, 1), (4, 1.012), (8, 0.99), (21, 1.035), (24, 1.01), (30, 1.0), (35, 1.0)]),
               KF(i, [(0, 1), (3, 1), (4, 0.97), (8, 1.03), (14, 1.015), (19, 1.03),
                      (21, 1.085), (24, 1.04), (30, 1.0), (35, 1.0)])),
    )
    ctrl.bone_local('body_mid',
                    x=KF(i, [(0, 0), (4, -1), (8, -3), (19, -3), (21, -4), (25, -2), (30, -1), (35, -1)]),
                    z=KF(i, [(0, 0), (4, 0), (8, 4), (18, 4), (21, 0), (30, -6), (35, -6)]))
    ctrl.bone_local('body_head',
                    x=KF(i, [(0, 0), (3, 0), (4, 2), (8, -16), (11, -18), (16, -16), (19, -16),
                             (21, -18), (24, -17), (28, -11), (31, -8), (35, -8)]),
                    z=KF(i, [(0, 0), (4, 0), (6, 4), (8, 14), (11, 15), (18, 15), (21, 0),
                             (25, -2), (29, -18), (33, -22), (35, -22)]))
    ctrl.bone_char('stalk_L_1',
                   rx=KF(i, [(0, 0), (4, 0), (8, -4), (18, -4), (21, -8), (25, -4), (30, 3), (35, 3)]) - 1.0 * sway * 0.4,
                   ry=KF(i, [(0, 0), (4, 0), (8, 8), (18, 8), (21, -7), (25, -3), (30, 6), (35, 6)]) + 1.2 * sway)
    ctrl.bone_char('stalk_L_2',
                   rx=KF(i, [(0, 0), (4, 0), (8, -6), (18, -6), (21, -12), (25, -6), (30, 5), (35, 5)]) - 1.5 * sway * 0.6,
                   ry=KF(i, [(0, 0), (4, 0), (8, 12), (18, 12), (21, -11), (25, -5), (30, 10), (35, 10)]) + 2.0 * math.sin(TAU * t + 0.9))
    ctrl.bone_char('stalk_R_1',
                   rx=KF(i, [(0, 0), (4, 0), (8, -3), (18, -3), (21, 8), (25, 4), (30, 4), (35, 4)]) - 1.0 * sway * 0.5,
                   ry=KF(i, [(0, 0), (4, 0), (8, 8), (18, 8), (21, -7), (25, -3), (30, 6), (35, 6)]) + 1.1 * math.sin(TAU * t + 0.5))
    ctrl.bone_char('stalk_R_2',
                   rx=KF(i, [(0, 0), (4, 0), (8, -5), (18, -5), (21, 12), (25, 6), (30, 6), (35, 6)]) - 1.5 * sway * 0.7,
                   ry=KF(i, [(0, 0), (4, 0), (8, 12), (18, 12), (21, -11), (25, -5), (30, 10), (35, 10)]) + 1.8 * math.sin(TAU * t + 1.4))
    w = KF(i, [(0, 0), (19, 0), (21, 1), (24, 0.8), (27, 0), (35, 0)])
    b = blink(i, 13) * blink(i, 25) * blink(i, 33)
    ctrl.bone_local('eye_L', scale=(1.0 - 0.06 * w, (1.0 + 0.16 * w) * b, 1.0 - 0.06 * w))
    ctrl.bone_local('eye_R', scale=(1.0 - 0.06 * w, (1.0 + 0.16 * w) * b, 1.0 - 0.06 * w))


def pose_pedro(ctrl, i, t):
    bob = 0.007 * math.sin(TAU * 0.7 * t + 0.6)
    sway = math.sin(TAU * 1.0 * t + 0.4)
    ctrl.root_pose(
        offset=(KF(i, [(0, 0), (22, 0), (25, 0.045), (28, 0.025), (33, 0), (35, 0)]),
                KF(i, [(0, 0), (22, 0), (25, -0.05), (28, -0.028), (33, 0), (35, 0)]),
                KF(i, [(0, 0), (22, 0), (25, 0.05), (28, 0.03), (33, 0.004), (35, 0.004)]) + bob),
        rot_deg=(KF(i, [(0, 0), (22, 0), (25, 2.0), (28, 0.8), (33, 0), (35, 0)]),
                 0.0,
                 KF(i, [(0, 0), (7, 0), (11, 3.5), (20, 3.5), (25, -1.5), (29, 2.5), (33, 3.5), (35, 3.5)])),
        scale=(KF(i, [(0, 1), (22, 1), (25, 0.96), (28, 0.985), (33, 1.0), (35, 1.0)]),
               KF(i, [(0, 1), (22, 1), (25, 1.035), (28, 1.01), (33, 1.0), (35, 1.0)]),
               KF(i, [(0, 1), (22, 1), (25, 1.085), (28, 1.04), (33, 1.0), (35, 1.0)])),
    )
    ctrl.bone_local('body_mid',
                    x=KF(i, [(0, 0), (7, 0), (11, -2), (22, -2), (25, -4), (29, -2), (33, -1), (35, -1)]),
                    z=KF(i, [(0, 0), (7, 0), (11, 6), (21, 6), (25, 0), (31, 5), (35, 5)]))
    ctrl.bone_local('body_head',
                    x=KF(i, [(0, 0), (7, 0), (11, -14), (14, -12), (18, -14), (21, -14), (23, -15),
                             (25, -18), (28, -17), (31, -10), (33, -8), (35, -8)]),
                    z=KF(i, [(0, 0), (7, 0), (11, 22), (14, 20), (21, 20), (25, 0), (29, 6),
                             (32, 24), (35, 26)]))
    ctrl.bone_char('stalk_L_1',
                   rx=KF(i, [(0, 0), (7, 0), (11, -4), (20, -4), (25, -8), (29, -4), (33, -5), (35, -5)]) - 1.0 * sway * 0.4,
                   ry=KF(i, [(0, 0), (7, 0), (11, 6), (20, 6), (25, -7), (29, -3), (33, 6), (35, 6)]) + 1.2 * math.sin(TAU * t + 0.3))
    ctrl.bone_char('stalk_L_2',
                   rx=KF(i, [(0, 0), (7, 0), (11, -6), (20, -6), (25, -12), (29, -6), (33, -8), (35, -8)]) - 1.5 * sway * 0.6,
                   ry=KF(i, [(0, 0), (7, 0), (11, 10), (20, 10), (25, -11), (29, -5), (33, 10), (35, 10)]) + 2.0 * math.sin(TAU * t + 1.3))
    ctrl.bone_char('stalk_R_1',
                   rx=KF(i, [(0, 0), (7, 0), (11, -3), (20, -3), (25, 8), (29, 4), (33, -3), (35, -3)]) - 1.0 * sway * 0.5,
                   ry=KF(i, [(0, 0), (7, 0), (11, 6), (20, 6), (25, -7), (29, -3), (33, 6), (35, 6)]) + 1.1 * math.sin(TAU * t + 0.9))
    ctrl.bone_char('stalk_R_2',
                   rx=KF(i, [(0, 0), (7, 0), (11, -5), (20, -5), (25, 12), (29, 6), (33, -5), (35, -5)]) - 1.5 * sway * 0.7,
                   ry=KF(i, [(0, 0), (7, 0), (11, 10), (20, 10), (25, -11), (29, -5), (33, 10), (35, 10)]) + 1.8 * math.sin(TAU * t + 1.8))
    w = KF(i, [(0, 0), (22, 0), (25, 1), (28, 0.8), (30, 0), (35, 0)])
    b = blink(i, 10) * blink(i, 16) * blink(i, 28) * blink(i, 34)
    ctrl.bone_local('eye_L', scale=(1.0 - 0.06 * w, (1.0 + 0.16 * w) * b, 1.0 - 0.06 * w))
    ctrl.bone_local('eye_R', scale=(1.0 - 0.06 * w, (1.0 + 0.16 * w) * b, 1.0 - 0.06 * w))


def pose_plaid(ctrl, i, t):
    idle = 0.12 * math.sin(TAU * 0.6 * t)
    ctrl.root_pose(
        offset=(0.0, 0.0, KF(i, [(0, 0), (17, 0), (18, 0), (19, 0.07), (20, 0.035), (22, 0.012),
                                  (25, 0), (35, 0)])),
        rot_deg=(KF(i, [(0, 0), (18, 0), (19, 3.0), (20, -1.5), (22, 0.5), (25, 0), (35, 0)]),
                 0.0,
                 KF(i, [(0, 0), (14, 0), (16, 0.8), (17, 1.2), (18, -1.5), (19, 6.0), (20, -3.5),
                        (21, 2.2), (23, -1.0), (25, 0.4), (28, 0), (35, 0)]) + idle),
        scale=(KF(i, [(0, 1), (16, 1.015), (18, 1.03), (19, 0.95), (20, 1.012), (22, 1.0), (35, 1.0)]),
               KF(i, [(0, 1), (16, 1.01), (18, 1.02), (19, 0.97), (20, 1.006), (22, 1.0), (35, 1.0)]),
               KF(i, [(0, 1), (14, 1), (16, 0.975), (17, 0.94), (18, 0.95), (19, 1.07),
                      (20, 0.985), (21, 1.015), (23, 0.995), (26, 1.0), (35, 1.0)])),
    )


def pose_pink(ctrl, i, t):
    idle = 0.10 * math.sin(TAU * 0.6 * t + 1.0)
    k = KF(i, [(0, 0), (25, 0), (27, 1), (29, 1), (32, 0), (35, 0)])
    ctrl.root_pose(
        offset=(0.0, 0.0, 0.0),
        rot_deg=(0.0, 0.0, idle + 0.5 * k * math.sin(TAU * 1.5 * t)),
        scale=(1.0 - 0.004 * k * math.cos(TAU * 1.5 * t),
               1.0 + 0.006 * k * math.cos(TAU * 1.5 * t),
               1.0 - 0.007 * k * math.sin(TAU * 1.5 * t)),
    )


def main():
    stage = yaml_lite.load_file(os.path.join(ROOT, 'assets', 'stages', 'practice.yaml'))
    look = yaml_lite.load_file(os.path.join(ROOT, 'assets', 'looks', 'stopmotion_tabletop.yaml'))
    out = os.path.join(ROOT, 'shots', 'first-gag.blend')
    argv = sys.argv
    if '--' in argv:
        args = argv[argv.index('--') + 1:]
        if '--out' in args:
            out = args[args.index('--out') + 1]
            if not os.path.isabs(out):
                out = os.path.join(ROOT, out)

    template = os.path.join(ROOT, 'stage_template.blend')
    if not os.path.exists(template):
        raise SystemExit('Missing stage_template.blend; run scripts/build_stage.py first')
    bpy.ops.wm.open_mainfile(filepath=template)
    scene = bpy.context.scene
    scene.frame_end = 1 + 2 * (N_POSES - 1) + 1  # 72

    placements = {a['id']: a for a in stage.get('actors', [])}
    actor_defs = {
        'terry': ('char_terry', 'char_terry_Root', 'char_terry_rig', pose_terry, 11),
        'pedro': ('char_pedro', 'char_pedro_Root', 'char_pedro_rig', pose_pedro, 23),
        'plaid': ('prop_stocking_plaid', 'prop_stocking_plaid_Root', None, pose_plaid, 31),
        'pink': ('prop_stocking_pink', 'prop_stocking_pink_Root', None, pose_pink, 37),
    }
    for aid, (asset_id, root_name, arm_name, fn, seed) in actor_defs.items():
        acfg = placements[aid]
        tr = acfg.get('transform') or {}
        loc = Vector(tr.get('location', (0, 0, 0)))
        rz = math.radians(float(tr.get('rotation_z', 0.0)))
        rot = Vector((0.0, 0.0, rz))
        sc = float(tr.get('scale', 1.0))
        scale = Vector((sc, sc, sc))
        root = bpy.data.objects[root_name]
        arm = bpy.data.objects.get(arm_name) if arm_name else None
        ctrl = anim_lib.ActorController(aid, root, arm, loc, rot, scale, seed=seed)
        for idx, f in enumerate(POSE_FRAMES):
            ctrl.begin_pose(f, idx, N_POSES)
            fn(ctrl, idx, idx / 12.0)
            ctrl.commit()
        anim_lib.force_constant_interpolation(root, f'{aid}_Root')
        if arm is not None:
            anim_lib.force_constant_interpolation(arm, f'{aid}_Rig')
        print(f'[gag] baked {aid}: {len(POSE_FRAMES)} poses')

    # camera boil + light flicker for the hand-shot stop-motion feel
    cam = scene.camera
    cam_cfg = dict(stage['camera'])
    cam_cfg['move'] = False
    anim_lib.bake_camera(cam, cam_cfg, POSE_FRAMES, boil_loc=0.004, boil_rot_deg=0.035, seed=7)
    lights = []
    for lcfg in look.get('lights', []):
        ob = bpy.data.objects.get(lcfg['name'])
        if ob is not None:
            lights.append((ob, float(lcfg['energy'])))
    anim_lib.bake_lights(lights, POSE_FRAMES, flicker=0.012, seed=13)

    txt = bpy.data.texts.get('SAMPLE_GAG') or bpy.data.texts.new('SAMPLE_GAG')
    txt.clear()
    txt.write('Sample gag "The stocking twitched!" (3.0 s, 36 poses on twos)\n'
              'Generated by scripts/make_sample_gag.py from stage_template.blend.\n'
              'Open Timeline and press Space to play; render with scripts/render_stage.py.\n')
    txt.use_fake_user = True

    scene.frame_set(1)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, relative_remap=True)
    print(f'[gag] saved {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main()
