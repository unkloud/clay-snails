"""Build and render "Coda's Lemon Waltz" -- Coda the clay SQUID plays a toy piano.

One reproducible script: constructs the clay upright piano, Coda the clay
squid (head, collar, ventral funnel, long mantle with paired fins, 8 arms +
2 feeding tentacles with 4-row clubs) with piano-posed appendage shape keys,
the waltz choreography (keys, four playing arms, swaying arms, dancing
feeding tentacles, body bob, metronome, floating clay notes, drifting camera),
saves Squid_Piano.blend, and can render the stop-motion short on twos with
its synthesised piano track.

Usage (from clay-snails/):
  # build + save Squid_Piano.blend only (fast)
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py
  # quick look at a few poses (960x540 / 20 spp -> build/squid_piano/preview/)
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode preview --poses 0,6,72,126,150
  # full animatic (1280x720 / 24 spp, on twos -> build/squid_piano/animatic/)
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode animatic
  # final 1080p render + audio mux -> exports/2026-coda-piano/coda_piano_waltz.mp4
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode final
  # hero poster from a chosen pose (default 132) -> renders/coda_piano_poster.png
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode poster --pose 132
  # resumable final render: in chunks, then mux the existing frames + audio
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode final --range 0:40
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode final --range 41:81
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode final --range 82:121
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode final --range 122:161
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode encode

Outputs:
  Squid_Piano.blend
  build/audio/coda_piano_wav.wav                (synthesised by make_piano_music.py)
  build/squid_piano/<mode>/frames/frame_####.png (rendered on twos)
  exports/2026-coda-piano/coda_piano_waltz.mp4  (final H.264 + AAC)
  renders/coda_piano_poster.png                 (poster still)
"""
import argparse
import math
import os
import random
import shutil
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import anim_lib as al
import build_squid as bo
import clay_studio as cs
import coda_piano_score as score
import copyright_notice as cn
import make_piano_music as music
import squid_piano_rig as rig
import piano_studio as ps

BLEND_PATH = os.path.join(ROOT, 'Squid_Piano.blend')
BUILD_DIR = os.path.join(ROOT, 'build', 'squid_piano')
AUDIO_WAV = os.path.join(ROOT, 'build', 'audio', 'coda_piano_wav.wav')
EXPORT_DIR = os.path.join(ROOT, 'exports', '2026-coda-piano')
FINAL_MP4 = os.path.join(EXPORT_DIR, 'coda_piano_waltz.mp4')
POSTER_PATH = os.path.join(ROOT, 'renders', 'coda_piano_poster.png')

POSE_FRAMES = [1 + score.FRAMES_PER_POSE * p for p in range(score.TOTAL_POSES)]
OUTRO_POSE = score.BARS * score.BEATS_PER_BAR * score.POSES_PER_BEAT   # 144

# ---------------------------------------------------------------------------
# Studio / camera
# ---------------------------------------------------------------------------
CAM_START = (3.86, -12.55, 3.92)
CAM_END = (3.22, -11.55, 3.70)
TGT_START = (0.10, -0.15, 1.88)
TGT_END = (0.12, -0.15, 1.86)
CAM_LENS = 50.5


def build_studio(scene):
    coll = cs.new_collection('Studio', scene)
    mats = bo.make_materials()
    cs.build_cyclorama(coll, mats['stage'], floor_r=12.5, cove_r=7.0,
                       height=24.0, segments=128)
    cs.setup_world(scene, color=(0.016, 0.020, 0.022), strength=0.38)
    lights = {}
    lights['key'] = cs.add_area_light(
        'Light_Key', (-5.0, -6.6, 7.4), (0.0, -0.2, 1.45), coll,
        energy=1700.0, color=(1.0, 0.92, 0.82), size=5.0)
    lights['fill'] = cs.add_area_light(
        'Light_Fill', (6.4, -4.4, 3.9), (0.2, -0.2, 1.45), coll,
        energy=480.0, color=(0.70, 0.84, 1.0), size=6.0)
    lights['rim'] = cs.add_area_light(
        'Light_Rim', (2.6, 6.0, 6.5), (0.0, 0.1, 1.65), coll,
        energy=1500.0, color=(1.0, 0.83, 0.64), size=4.2)
    lights['rim2'] = cs.add_area_light(
        'Light_RimLeft', (-5.4, 4.4, 4.6), (-0.15, 0.1, 1.50), coll,
        energy=620.0, color=(0.72, 0.85, 1.0), size=4.0)
    lights['top'] = cs.add_area_light(
        'Light_TopSoft', (-0.5, -1.4, 8.6), (0.0, -0.2, 1.50), coll,
        energy=350.0, color=(1.0, 0.95, 0.88), size=5.8)
    cam = cs.make_camera('Cam_CodaPiano', CAM_START, TGT_START, coll,
                         lens=CAM_LENS, fstop=8.0)
    scene.camera = cam
    return coll, lights, cam


# ---------------------------------------------------------------------------
# Floating clay notes
# ---------------------------------------------------------------------------

# (spawn_pose, kind, (x, y, z), (vx, vy, vz), life_poses, size, phase, spin)
NOTE_SPAWNS = [
    # Coda the squid is taller (fins reach near the top of frame) and the two
    # feeding tentacles sweep wide, so the floating notes live in the two
    # clear side columns (world x ~ -3.25 / +3.18 -> NDC ~0.11-0.16 / 0.84-0.89).
    # bar 1  (G)
    (0,   'quarter', (3.16, -0.50, 2.60), (0.008, 0.00, 0.052), 20, 1.06, 0.3, 0.16),
    (9,   'eighth',  (-3.19, -0.42, 2.48), (-0.010, 0.00, 0.050), 20, 1.08, 1.1, -0.15),
    (20,  'beamed',  (3.22, -0.35, 2.74), (0.006, 0.00, 0.040), 22, 0.95, 2.0, 0.11),
    # bar 2  (Em)
    (27,  'quarter', (-3.25, -0.40, 2.66), (-0.008, 0.00, 0.048), 20, 1.05, 0.7, 0.17),
    (36,  'eighth',  (3.17, -0.45, 2.52), (0.008, 0.00, 0.052), 20, 1.08, 1.9, -0.15),
    (45,  'beamed',  (-3.32, -0.35, 2.72), (-0.006, 0.00, 0.038), 22, 0.94, 0.4, -0.10),
    # bars 3-4  (C -> D)
    (56,  'quarter', (3.16, -0.40, 2.60), (0.008, 0.00, 0.048), 20, 1.05, 2.6, 0.15),
    (66,  'eighth',  (-3.23, -0.45, 2.48), (-0.008, 0.00, 0.052), 20, 1.08, 1.3, 0.13),
    (71,  'beamed',  (3.22, -0.35, 2.74), (0.006, 0.00, 0.036), 24, 0.92, 0.2, -0.11),
    # bars 5-6  (G -> C)
    (78,  'quarter', (-3.21, -0.45, 2.58), (-0.008, 0.00, 0.050), 20, 1.08, 0.9, 0.16),
    (87,  'eighth',  (3.17, -0.42, 2.62), (0.008, 0.00, 0.046), 20, 1.06, 2.1, -0.14),
    (95,  'beamed',  (-3.32, -0.38, 2.70), (-0.006, 0.00, 0.040), 22, 0.94, 1.5, 0.10),
    # bar 7  (D)
    (108, 'quarter', (3.16, -0.45, 2.56), (0.008, 0.00, 0.050), 20, 1.04, 0.6, 0.14),
    (115, 'eighth',  (-3.25, -0.40, 2.58), (-0.008, 0.00, 0.044), 20, 1.06, 1.7, -0.12),
    # bar 8  (final G chord + held melody)
    (128, 'beamed',  (3.22, -0.40, 2.66), (0.004, 0.00, 0.042), 20, 0.96, 0.8, 0.11),
    (130, 'quarter', (-3.27, -0.42, 2.54), (-0.008, 0.00, 0.050), 20, 1.06, 2.2, -0.15),
    # outro ta-da
    (148, 'beamed',  (-3.14, -0.40, 2.68), (-0.006, 0.00, 0.046), 16, 0.96, 0.5, 0.12),
    (150, 'eighth',  (3.18, -0.42, 2.72), (0.006, 0.00, 0.046), 13, 1.02, 1.6, -0.13),
    (152, 'quarter', (-3.30, -0.48, 2.98), (-0.004, 0.00, 0.034), 12, 1.00,2.4, 0.15),
]


def build_note_pool(scene, mats):
    """Create beat-note objects (2 of each kind) sharing the 3 base meshes."""
    base, coll = ps.build_note_meshes(scene, mats)
    pool = {'quarter': [], 'eighth': [], 'beamed': []}
    for kind, ob in base.items():
        ob.name = f'Coda_Note_{kind}_1'
        ob.hide_render = True
        pool[kind].append(ob)
        dup = ob.copy()             # shares mesh data
        dup.name = f'Coda_Note_{kind}_2'
        dup.hide_render = True
        coll.objects.link(dup)
        pool[kind].append(dup)
    return pool, coll


def allocate_spawns(scene, pool, coll):
    """Assign each spawn to a free note object of its kind; extend pool if needed."""
    busy = {kind: [None] * len(obs) for kind, obs in pool.items()}
    assigned = []
    for sp in sorted(NOTE_SPAWNS, key=lambda s: s[0]):
        pose, kind = sp[0], sp[1]
        obs = pool[kind]
        slot = None
        for i, until in enumerate(busy[kind]):
            if until is None or until <= pose:
                slot = i
                busy[kind][i] = pose + sp[4]
                break
        if slot is None:
            src = obs[0]
            dup = src.copy()
            dup.name = f'Coda_Note_{kind}_{len(obs) + 1}'
            coll.objects.link(dup)
            dup.hide_render = True
            obs.append(dup)
            busy[kind].append(pose + sp[4])
            slot = len(obs) - 1
        assigned.append((obs[slot], sp))
    return assigned


def animate_notes(assigned, n_poses=score.TOTAL_POSES):
    """Keyframe each note's active window pose-by-pose (constant interp)."""
    by_obj = {}
    for ob, sp in assigned:
        by_obj.setdefault(ob.name, (ob, []))[1].append(sp)
    for name, (ob, spawns) in by_obj.items():
        # build per-pose transform state for this object (None = hidden)
        states = [None] * n_poses
        for (pose, kind, p0, vel, life, size, phase, spin) in spawns:
            for i in range(life):
                p = pose + i
                if p >= n_poses:
                    break
                if i == 0:
                    s = 0.45
                elif i == 1:
                    s = 1.14
                elif i == 2:
                    s = 1.0
                else:
                    s = 1.0 + 0.035 * math.sin(i * 0.9 + phase)
                if i >= life - 3:
                    s *= [0.74, 0.40, 0.0][i - (life - 3)]
                if s <= 0.02:
                    states[p] = None
                    continue
                wob = Vector((0.055 * math.sin(i * 0.85 + phase),
                              0.045 * math.cos(i * 0.60 + phase * 1.3),
                              0.030 * math.sin(i * 0.72 + phase * 1.7)))
                pos = Vector(p0) + Vector(vel) * i + wob
                # keep the notes mostly facing the camera (in-plane spin +
                # a gentle clay-card tilt) so they always read as notes
                rot = (0.12 * math.sin(phase * 1.3 + i * 0.25),
                       0.10 * math.sin(phase + i * 0.31),
                       phase + spin * i)
                states[p] = (pos, rot, s * size)
        prev_hidden = None
        for p in range(n_poses):
            st = states[p]
            f = POSE_FRAMES[p]
            hidden = st is None
            ob.hide_render = hidden
            if not hidden:
                pos, rot, s = st
                ob.location = pos
                ob.rotation_mode = 'XYZ'
                ob.rotation_euler = rot
                ob.scale = (s, s, s)
            else:
                ob.location = (0.0, 0.0, -8.0)
                ob.scale = (0.001, 0.001, 0.001)
            if prev_hidden is None or hidden != prev_hidden or not hidden:
                ob.keyframe_insert('hide_render', frame=f)
            prev_hidden = hidden
            if not hidden:
                ob.keyframe_insert('location', frame=f)
                ob.keyframe_insert('rotation_euler', frame=f)
                ob.keyframe_insert('scale', frame=f)
        al.force_constant_interpolation(ob, name)
    # hide_render fcurves live on the object's action alongside loc/rot/scale
    for name in by_obj:
        al.force_constant_interpolation(bpy.data.objects[name], name)


# ---------------------------------------------------------------------------
# Choreography
# ---------------------------------------------------------------------------

def set_shape_keyframes(ob, weight_list, pose_frames=POSE_FRAMES, label=''):
    """Keyframe shape-key values from a per-pose [{name: weight}] list."""
    keys = ob.data.shape_keys
    blocks = keys.key_blocks
    names = [kb.name for kb in blocks if kb.name != 'Basis']
    for name in names:
        kb = blocks[name]
        prev = None
        for p, wmap in enumerate(weight_list):
            w = float(wmap.get(name, 0.0))
            if prev is None or abs(w - prev) > 1e-6:
                kb.value = w
                kb.keyframe_insert('value', frame=pose_frames[p])
                prev = w
    # make sure anything still nonzero at the end of a curve returns to zero
    al.force_constant_interpolation(keys, label or ob.name)


def playing_arm_weights(events, arm, n_poses=score.TOTAL_POSES):
    return score.arm_schedule(events, arm, n_poses)


def show_arm_weights(arm, n_poses=score.TOTAL_POSES):
    """Expressive arms 04/05/06/07: wavy sway + downbeat cheer + outro 'ta-da'."""
    out = []
    is_raised = arm in ('04', '07')
    phase0 = 0.0 if arm in ('04', '05') else math.pi
    for p in range(n_poses):
        if p < OUTRO_POSE:
            s = 0.5 + 0.5 * math.sin(2.0 * math.pi * p / 18.0 + phase0)
            out_w, in_w = s, 1.0 - s
            c = 0.0
            if is_raised and p % 18 == 0:
                c = 0.62
            elif is_raised and p % 18 == 1:
                c = 0.24
            if is_raised:
                w = {'cheer': c, 'sway_out': out_w * (1.0 - c),
                     'sway_in': in_w * (1.0 - c)}
            else:
                # lower side arms stay subtler and mostly neutral
                w = {'sway_out': out_w * 0.55, 'sway_in': in_w * 0.55}
        else:
            k = p - OUTRO_POSE
            if is_raised:
                # throw both arms up for the final twinkle, then wiggle
                rise = al.smoothstep(0.0, 5.0, float(k))
                c = 0.62 + 0.30 * rise + 0.07 * math.sin(2.0 * math.pi * k / 6.0) * rise
                c = min(0.96, c)
                s = 0.5 + 0.5 * math.sin(2.0 * math.pi * k / 6.0 + phase0)
                w = {'cheer': c, 'sway_out': (1.0 - c) * s,
                     'sway_in': (1.0 - c) * (1.0 - s)}
            else:
                s = 0.5 + 0.5 * math.sin(2.0 * math.pi * k / 9.0 + phase0)
                w = {'sway_out': s * 0.75, 'sway_in': (1.0 - s) * 0.75}
        out.append(w)
    return out


def show_feed_weights(arm, n_poses=score.TOTAL_POSES):
    """Long feeding tentacles 09/10: slow bar-long undulation + downbeat lift,
    then a full 'ta-da' cheer (club held high) in the outro."""
    out = []
    phase0 = 0.0 if arm == '09' else math.pi
    for p in range(n_poses):
        if p < OUTRO_POSE:
            s = 0.5 + 0.5 * math.sin(2.0 * math.pi * p / 18.0 + phase0)
            out_w, in_w = s, 1.0 - s
            c = 0.0
            if p % 18 == 0:
                c = 0.34
            elif p % 18 == 1:
                c = 0.11
            w = {'cheer': c, 'sway_out': out_w * (1.0 - c),
                 'sway_in': in_w * (1.0 - c)}
        else:
            k = p - OUTRO_POSE
            rise = al.smoothstep(0.0, 5.0, float(k))
            c = 0.50 + 0.44 * rise + 0.06 * math.sin(2.0 * math.pi * k / 6.0) * rise
            c = min(0.97, c)
            s = 0.5 + 0.5 * math.sin(2.0 * math.pi * k / 6.0 + phase0)
            w = {'cheer': c, 'sway_out': (1.0 - c) * s,
                 'sway_in': (1.0 - c) * (1.0 - s)}
        out.append(w)
    return out


def animate_root_and_body(root, body_parts, n_poses=score.TOTAL_POSES):
    """Coda's body performance motion keeps every tentacle root planted.

    The root never moves, so the four playing arms stay glued to their keys
    (and the final B5 twinkle lands cleanly too).  Instead the body, eyes,
    blush and catchlights -- all modelled in root space with identity local
    transforms -- bob, nod, roll and yaw together around the root base: the
    buried tentacle roots sit deep inside the soft body, so the head sways
    with the waltz while the hands stay on the keyboard.  In the outro the
    same body group lifts and leans back for a proud little 'ta-da' while the
    root (and therefore every hand) remains exactly where it is.
    """
    root.location = Vector(rig.CODA_POS)
    root.rotation_euler = (0.0, 0.0, 0.0)
    root.rotation_mode = 'XYZ'
    for ob in body_parts:
        ob.rotation_mode = 'XYZ'
    for p in range(n_poses):
        f = POSE_FRAMES[p]
        beat_phase = (p % score.POSES_PER_BEAT) / float(score.POSES_PER_BEAT)
        k = p - OUTRO_POSE
        in_outro = p >= OUTRO_POSE
        e_out = al.smoothstep(0.0, 8.0, float(k)) if in_outro else 0.0
        amp = 1.0 - e_out

        # ---- performance: beat bob + per-bar sway around the root base ------
        bob = -0.022 * math.cos(2.0 * math.pi * beat_phase)
        dx = 0.032 * math.sin(2.0 * math.pi * p / 18.0) * amp
        dy = 0.010 * math.sin(2.0 * math.pi * p / 36.0 + 0.6) * amp
        dz = (bob + 0.008) * amp
        nod = math.radians(1.0 + 1.05 * math.cos(2.0 * math.pi * beat_phase)) * amp
        roll = math.radians(2.4) * math.sin(2.0 * math.pi * p / 18.0 + 0.55) * amp
        yaw = math.radians(1.2) * math.sin(2.0 * math.pi * p / 36.0 + 0.2) * amp

        # ---- outro: proud lean-back / lift + a happy little wobble ----------
        if in_outro:
            e = al.smoothstep(0.0, 6.0, float(k))
            settle = 1.0 - 0.32 * al.smoothstep(6.0, 16.0, float(k))
            dz += 0.060 * e * settle
            dz += 0.014 * math.sin(2.0 * math.pi * k / 6.0) * \
                al.smoothstep(3.0, 6.0, float(k)) * (1.0 - al.smoothstep(12.0, 16.0, float(k)))
            dy += 0.018 * e * settle
            nod += math.radians(-2.8) * e * settle
            roll += math.radians(2.0) * math.sin(2.0 * math.pi * max(0, k - 5) / 14.0) * \
                e * (1.0 - al.smoothstep(13.0, 17.0, float(k)))
            yaw += math.radians(1.6) * math.sin(2.0 * math.pi * max(0, k - 4) / 18.0) * e
            dx += 0.012 * math.sin(2.0 * math.pi * k / 18.0) * e

        for ob in body_parts:
            ob.location = (dx, dy, dz)
            ob.rotation_euler = (nod, roll, yaw)
            ob.keyframe_insert('location', frame=f)
            ob.keyframe_insert('rotation_euler', frame=f)
    for ob in body_parts:
        al.force_constant_interpolation(ob, ob.name)


def animate_keys(piano, events, n_poses=score.TOTAL_POSES):
    keys = piano['keys']
    by_key = {}
    for ev in events:
        by_key.setdefault(ev['key'], []).append(ev)
    for name, evs in by_key.items():
        ob = keys[name]
        ob.rotation_mode = 'XYZ'
        angle = rig.PRESS_ANGLE_WHITE if ob['kind'] == 'white' else rig.PRESS_ANGLE_BLACK
        evs.sort(key=lambda e: e['start_pose'])
        # Blender holds the first keyframe's value for all earlier frames, so
        # every key that is not already pressed at pose 0 needs an explicit
        # released keyframe at the very first pose.
        if evs[0]['start_pose'] > 0:
            ob.rotation_euler.x = 0.0
            ob.keyframe_insert('rotation_euler', index=0, frame=POSE_FRAMES[0])
        for ev in evs:
            for p, rot in ((ev['start_pose'], angle), (ev['start_pose'] + ev['hold_poses'], 0.0)):
                if p >= n_poses:
                    continue
                ob.rotation_euler.x = rot
                ob.keyframe_insert('rotation_euler', index=0, frame=POSE_FRAMES[p])
        al.force_constant_interpolation(ob, f'PianoKey_{name}')


def animate_metronome(pendulum, n_poses=score.TOTAL_POSES):
    pendulum.rotation_mode = 'XYZ'
    for p in range(n_poses):
        beat_phase = (p % score.POSES_PER_BEAT) / float(score.POSES_PER_BEAT)
        ang = math.radians(15.0) * math.sin(2.0 * math.pi * beat_phase)
        pendulum.rotation_euler = (0.0, ang, 0.0)
        pendulum.keyframe_insert('rotation_euler', frame=POSE_FRAMES[p])
    al.force_constant_interpolation(pendulum, 'Metronome_Pendulum')


def animate_camera(camera, pose_frames=POSE_FRAMES):
    cfg = dict(location=CAM_START, end_location=CAM_END,
               target=TGT_START, end_target=TGT_END,
               focus=TGT_START, end_focus=TGT_END,
               move=True, ease=True)
    al.bake_camera(camera, cfg, pose_frames, boil_loc=0.006, boil_rot_deg=0.055, seed=5)


def animate_lights(lights, pose_frames=POSE_FRAMES):
    base = [(lights[k], lights[k].data.energy) for k in ('key', 'fill', 'rim', 'rim2', 'top')]
    al.bake_lights(base, pose_frames, flicker=0.022, seed=11)


# ---------------------------------------------------------------------------
# Scene assembly
# ---------------------------------------------------------------------------

def build_scene():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'CodaPiano'
    scene.render.fps = score.FPS
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = score.TOTAL_FRAMES
    scene.frame_current = 1

    # --- piano, keys, metronome, pouf ---
    piano = ps.build_piano(scene)

    # --- Coda + poseable tentacles ---
    coll, root, objs = bo.build_character(scene)
    root.location = Vector(rig.CODA_POS)
    events = score.build_events()
    by_arm = score.events_by_arm(events)
    # only generate shape keys for pitches this arrangement actually plays
    arm_keys = {arm: sorted({e['key'] for e in by_arm.get(arm, [])},
                            key=score.note_to_midi)
                for arm in rig.PLAYING}
    # stable order in each range so the Basis 'mid key' is sensible
    for arm in arm_keys:
        arm_keys[arm].sort(key=lambda k: score.note_to_midi(k))
    arms = rig.build_posed_tentacles(scene, coll, root, objs['materials'],
                                     bo.ARMS, bo.TENTACLES, arm_keys=arm_keys)

    # --- floating clay notes ---
    note_pool, note_coll = build_note_pool(scene, piano['materials'])
    assigned = allocate_spawns(scene, note_pool, note_coll)

    # --- studio ---
    scoll, lights, cam = build_studio(scene)

    # --- animation ---
    for arm in rig.PLAYING:
        weights = playing_arm_weights(events, arm)
        assert all(len(w) > 0 for w in weights), f'arm {arm} has unposed frames'
        set_shape_keyframes(arms[arm]['obj'], weights, label=f'Squid_Tentacle_{arm}')
    for arm in rig.SWAYING:
        set_shape_keyframes(arms[arm]['obj'], show_arm_weights(arm),
                            label=f'Squid_Tentacle_{arm}')
    for arm in rig.FEEDING:
        set_shape_keyframes(arms[arm]['obj'], show_feed_weights(arm),
                            label=f'Squid_Tentacle_{arm}')
    animate_keys(piano, events)
    body_parts = [objs['body'], objs['eye_L'], objs['eye_R'],
                  objs['blush_L'], objs['blush_R']] + list(objs['glints'])
    animate_root_and_body(root, body_parts)
    animate_metronome(piano['pendulum'])
    animate_notes(assigned)
    animate_camera(cam)
    animate_lights(lights)

    # --- render look ---
    cs.setup_render(scene, samples=48, res=(1920, 1080), exposure=0.42, look='None')
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.42
    scene.view_settings.gamma = 1.0

    # --- metadata / copyright ---
    scene['project'] = 'clay-snails'
    scene['film'] = '2026-coda-piano'
    scene['demo'] = "Coda's Lemon Waltz - clay squid plays a toy upright piano"
    scene['music'] = 'original 8-bar waltz in G major + 3-beat outro, 120 bpm 3/4, 13.5 s'
    scene['pose_rate'] = score.POSE_RATE
    cn.stamp_scene(scene, asset_id='Squid_Piano')
    cn.stamp_root(root, asset_id='Squid')
    cn.stamp_collection(coll, 'Squid')
    cn.stamp_collection(piano['collection'], 'Piano')
    cn.stamp_root(piano['root'], 'Piano')
    cn.stamp_collection(note_coll, 'ClayNotes')

    mesh_count = len([o for o in bpy.data.objects if o.type == 'MESH'])
    vert_count = sum(len(o.data.vertices) for o in bpy.data.objects
                     if o.type == 'MESH' and o.data and not o.data.shape_keys)
    key_verts = sum(len(o.data.vertices) * len(o.data.shape_keys.key_blocks)
                    for o in bpy.data.objects
                    if o.type == 'MESH' and o.data and o.data.shape_keys)
    print(f'[coda-piano] built scene: {mesh_count} mesh objects, {vert_count} static verts, '
          f'{key_verts} shape-key verts, {len(events)} notes, {score.TOTAL_FRAMES} frames, '
          f'{score.DURATION:.1f}s in {time.time() - t0:.1f}s')
    return {'scene': scene, 'piano': piano, 'root': root, 'arms': arms,
            'events': events, 'cam': cam, 'lights': lights, 'notes': assigned}


def save_blend(ctx, path=BLEND_PATH):
    scene = ctx['scene']
    scene.frame_set(1)
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.filepath = '//build/squid_piano/final/frames/frame_'
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print(f'[coda-piano] saved {os.path.relpath(path, ROOT)} '
          f'({os.path.getsize(path) / 1024 / 1024:.2f} MB)')


# ---------------------------------------------------------------------------
# Rendering / encoding
# ---------------------------------------------------------------------------

def render_pose_frames(scene, poses, out_dir, res, samples, copy_even=True,
                       clear=True):
    os.makedirs(out_dir, exist_ok=True)
    if copy_even and clear:
        for name in os.listdir(out_dir):
            if name.startswith('frame_') and name.endswith('.png'):
                os.remove(os.path.join(out_dir, name))
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    t0 = time.time()
    for i, p in enumerate(poses):
        f = POSE_FRAMES[p]
        scene.frame_set(f)
        bpy.context.view_layer.update()
        path = os.path.join(out_dir, f'frame_{f:04d}.png')
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        if copy_even and f + 1 <= score.TOTAL_FRAMES:
            shutil.copyfile(path, os.path.join(out_dir, f'frame_{f + 1:04d}.png'))
        print(f'[coda-piano] pose {p:3d} (frame {f:04d}) rendered, '
              f'{i + 1}/{len(poses)} in {time.time() - t0:.1f}s')
    print(f'[coda-piano] rendered {len(poses)} poses at {res[0]}x{res[1]} / {samples} spp '
          f'in {time.time() - t0:.1f}s')
    return out_dir


def ensure_audio(path=AUDIO_WAV):
    out = music.render()
    music.write_wav(path, out)
    return path


def encode_mp4_audio(frames_dir, frame_end, fps, res, out_mp4, wav_path=None):
    """Encode PNG frames + optional WAV into H.264/AAC MP4 with Blender's VSE."""
    out_mp4 = os.path.abspath(out_mp4)
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = 'Encode'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.render.fps_base = 1.0
    sc.frame_start = 1
    sc.frame_end = frame_end
    se = sc.sequence_editor_create()
    for f in range(1, frame_end + 1):
        path = os.path.join(frames_dir, f'frame_{f:04d}.png')
        if not os.path.exists(path):
            raise RuntimeError(f'missing frame {path}')
        strip = se.strips.new_image(f'f{f:04d}', path, channel=1, frame_start=f)
        if hasattr(strip, 'duration'):
            strip.duration = 1
        else:
            strip.frame_final_duration = 1
    if wav_path:
        snd = se.strips.new_sound('CodaPianoWaltz', os.path.abspath(wav_path),
                                  channel=2, frame_start=1)
        try:
            snd.volume = 1.0
        except Exception:
            pass
    sc.render.use_sequencer = True
    sc.render.use_compositing = False
    if hasattr(sc.render.image_settings, 'media_type'):
        sc.render.image_settings.media_type = 'VIDEO'
    sc.render.image_settings.file_format = 'FFMPEG'
    sc.render.ffmpeg.format = 'MPEG4'
    sc.render.ffmpeg.codec = 'H264'
    sc.render.ffmpeg.constant_rate_factor = 'HIGH'
    sc.render.ffmpeg.ffmpeg_preset = 'GOOD'
    if wav_path:
        sc.render.ffmpeg.audio_codec = 'AAC'
        sc.render.ffmpeg.audio_bitrate = 192
        sc.render.ffmpeg.audio_mixrate = 48000
        sc.render.ffmpeg.audio_channels = 'STEREO'
    else:
        sc.render.ffmpeg.audio_codec = 'NONE'
    sc.render.filepath = out_mp4
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    if not os.path.exists(out_mp4):
        raise RuntimeError(f'MP4 encoding failed, expected {out_mp4}')
    print(f'[coda-piano] encoded {os.path.relpath(out_mp4, ROOT)} '
          f'({os.path.getsize(out_mp4) / 1024 / 1024:.2f} MB, {frame_end} frames, '
          f'audio={"yes" if wav_path else "no"}, {time.time() - t0:.1f}s)')


def reset_render_settings(scene, res, samples):
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'


def render_poster(ctx, pose, res=(1920, 1080), samples=96, path=POSTER_PATH):
    scene = ctx['scene']
    scene.frame_set(POSE_FRAMES[pose])
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f'[coda-piano] poster pose {pose} (frame {POSE_FRAMES[pose]}) -> '
          f'{os.path.relpath(path, ROOT)} ({res[0]}x{res[1]} / {samples} spp)')


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args(argv=None):
    argv = sys.argv if argv is None else argv
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    opts = {'mode': 'build', 'poses': None, 'pose': 131, 'samples': None,
            'res': None, 'save': True, 'encode': True, 'range': None,
            'no_clear': False}
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--mode':
            opts['mode'] = args[i + 1].lower(); i += 2
        elif a == '--poses':
            opts['poses'] = [int(x) for x in args[i + 1].split(',') if x.strip() != '']
            i += 2
        elif a == '--pose':
            opts['pose'] = int(args[i + 1]); i += 2
        elif a == '--samples':
            opts['samples'] = int(args[i + 1]); i += 2
        elif a == '--res':
            opts['res'] = tuple(int(x) for x in args[i + 1].lower().split('x')); i += 2
        elif a == '--no-save':
            opts['save'] = False; i += 1
        elif a == '--no-encode':
            opts['encode'] = False; i += 1
        elif a == '--range':
            lo, hi = args[i + 1].split(':')
            opts['range'] = (int(lo), int(hi)); i += 2
        elif a == '--no-clear':
            opts['no_clear'] = True; i += 1
        else:
            raise SystemExit(f'Unknown argument: {a}')
    if opts['mode'] not in ('build', 'preview', 'animatic', 'final', 'encode', 'poster'):
        raise SystemExit('--mode must be build|preview|animatic|final|encode|poster')
    return opts


def final_frames_dir(mode):
    return os.path.join(BUILD_DIR, 'animatic' if mode == 'animatic' else 'final', 'frames')


def main():
    opts = parse_args()
    mode = opts['mode']

    if mode == 'encode':
        # mux already-rendered final frames + the synthesised track, no scene build
        res = opts['res'] or (1920, 1080)
        wav = ensure_audio() if opts['encode'] else AUDIO_WAV
        encode_mp4_audio(final_frames_dir('final'), score.TOTAL_FRAMES, score.FPS,
                         res, FINAL_MP4, wav)
        return

    ctx = build_scene()
    scene = ctx['scene']

    if mode == 'build':
        save_blend(ctx)
        return
    if mode == 'preview':
        poses = opts['poses'] or [0, 6, 72, 126, 150]
        res = opts['res'] or (960, 540)
        samples = opts['samples'] or 20
        out = os.path.join(BUILD_DIR, 'preview')
        render_pose_frames(scene, poses, out, res, samples, copy_even=False)
        return
    if mode == 'poster':
        save_blend(ctx) if opts['save'] else None
        res = opts['res'] or (1920, 1080)
        samples = opts['samples'] or 96
        render_poster(ctx, opts['pose'], res=res, samples=samples)
        return

    # animatic / final
    if mode == 'animatic':
        res = opts['res'] or (1280, 720)
        samples = opts['samples'] or 24
        out_dir = os.path.join(BUILD_DIR, 'animatic')
    else:
        res = opts['res'] or (1920, 1080)
        samples = opts['samples'] or 48
        out_dir = os.path.join(BUILD_DIR, 'final')
    if opts['save']:
        save_blend(ctx)
    frames_dir = os.path.join(out_dir, 'frames')
    # (re)generate the soundtrack so image and sound always come from one score
    wav = ensure_audio() if (opts['encode'] and opts['range'] is None) else AUDIO_WAV
    if opts['range'] is not None:
        lo, hi = opts['range']
        poses = list(range(max(0, lo), min(score.TOTAL_POSES - 1, hi) + 1))
        clear = False
    else:
        poses = list(range(score.TOTAL_POSES))
        clear = not opts['no_clear']
    render_pose_frames(scene, poses, frames_dir, res, samples, copy_even=True,
                       clear=clear)
    if opts['encode'] and opts['range'] is None:
        out_mp4 = (os.path.join(out_dir, 'coda_piano_animatic.mp4') if mode == 'animatic'
                   else FINAL_MP4)
        encode_mp4_audio(frames_dir, score.TOTAL_FRAMES, score.FPS, res, out_mp4, wav)


if __name__ == '__main__':
    main()
