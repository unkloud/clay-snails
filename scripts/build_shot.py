"""Assemble and render one shot of a clay-snails film.

Reads films/<film>/film.yaml + shot.yaml + assets/registry.yaml, links the
pre-built asset collections from build/assets/*.blend, applies the look,
bakes procedural clips on twos, adds camera / light boil, and optionally
renders stills, an animatic or a final-quality shot.

Usage (inside Blender):
  blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek
  blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render still --quality animatic --frame 37
  blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render animatic --export
  blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render final
  blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render poster

Options:
  --film <dir|slug>      film folder or slug (auto-detected if only one film defines the shot)
  --shot <id>            shot id from film.yaml (required)
  --quality animatic|final   override quality preset (default: preset matches --render)
  --render none|still|animatic|final|poster   (default: none)
  --frame <N>            frame for --render still / poster (default: poster frame)
  --export               copy animatic/final mp4 + poster into exports/<film>/
  --no-save              do not write build/shots/<shot>/<quality>.blend

Outputs (git-ignored build/):
  build/shots/<shot>/<quality>.blend
  build/shots/<shot>/<quality>/frames/frame_0001.png ...
  build/shots/<shot>/<quality>/<shot>_<quality>.mp4 + poster.png
  build/shots/<shot>/stills/<quality>_fNNNN.png
  exports/<film>/<shot>_<quality>.mp4 (+ _poster.png), exports/<film>/<shot>_poster.png
"""
import bpy
import os
import sys
import time
import math
import shutil
import importlib.util
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import yaml_lite
import anim_lib


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_module(path, module_name):
    spec = importlib.util.spec_from_file_location(module_name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_args():
    argv = sys.argv
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    opts = {'film': None, 'shot': None, 'quality': None, 'render': 'none',
            'frame': None, 'export': False, 'save': True}
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--film':
            opts['film'] = args[i + 1]; i += 2
        elif a == '--shot':
            opts['shot'] = args[i + 1]; i += 2
        elif a == '--quality':
            opts['quality'] = args[i + 1].lower(); i += 2
        elif a == '--render':
            opts['render'] = args[i + 1].lower(); i += 2
        elif a == '--frame':
            opts['frame'] = int(args[i + 1]); i += 2
        elif a == '--export':
            opts['export'] = True; i += 1
        elif a == '--no-save':
            opts['save'] = False; i += 1
        else:
            raise SystemExit(f'Unknown argument: {a}')
    if not opts['shot']:
        raise SystemExit('--shot <id> is required')
    return opts


def find_film(opts, shot_id):
    films_root = os.path.join(ROOT, 'films')
    candidates = []
    if opts['film']:
        cand = opts['film']
        if not os.path.isabs(cand):
            cand = os.path.join(ROOT, cand)
            if not os.path.exists(os.path.join(cand, 'film.yaml')):
                cand = os.path.join(films_root, opts['film'])
        candidates = [cand]
    else:
        for name in sorted(os.listdir(films_root)):
            d = os.path.join(films_root, name)
            if os.path.exists(os.path.join(d, 'film.yaml')):
                candidates.append(d)
    for d in candidates:
        film = yaml_lite.load_file(os.path.join(d, 'film.yaml'))
        for s in film.get('shots', []):
            if s.get('id') == shot_id:
                return d, film, s
    raise SystemExit(f'Shot {shot_id!r} not found in film(s): {candidates}')


def load_registry():
    registry = yaml_lite.load_file(os.path.join(ROOT, 'assets', 'registry.yaml'))
    assets_dir = os.path.join(ROOT, registry.get('assets_dir', 'assets'))
    build_dir = os.path.join(ROOT, registry.get('build_dir', 'build/assets'))
    assets = {}
    for entry in registry['assets']:
        cfg = yaml_lite.load_file(os.path.join(assets_dir, entry['source']))
        assets[entry['id']] = {
            'id': entry['id'],
            'type': entry['type'],
            'collection': cfg['collection'],
            'root': cfg.get('root'),
            'source': entry['source'],
            'blend': os.path.join(build_dir, f"{entry['id']}.blend"),
        }
    return registry, assets


def link_asset(asset_id, assets, scene, override=False):
    """Link (or library-override) an asset collection from build/assets/<id>.blend.

    Actors are linked with a library override so their object / pose animation
    is stored in the shot file while meshes, materials and rigs stay linked to
    the asset library (rebuilding the asset propagates to every shot).  Static
    sets are linked directly.
    """
    info = assets.get(asset_id)
    if info is None:
        raise SystemExit(f'Unknown asset id {asset_id!r} (not in assets/registry.yaml)')
    path = info['blend']
    if not os.path.exists(path):
        raise SystemExit(f'Missing built asset {path}; run scripts/build_assets.py first')
    with bpy.data.libraries.load(path, link=True) as (data_from, data_to):
        if info['collection'] not in data_from.collections:
            raise SystemExit(f"Collection {info['collection']!r} not found in {path}")
        data_to.collections = [info['collection']]
    coll = data_to.collections[0]
    if coll is None:
        raise SystemExit(f'Failed to link collection {info["collection"]!r} from {path}')
    if override:
        coll = coll.override_hierarchy_create(scene, bpy.context.view_layer,
                                              do_fully_editable=False)
    else:
        scene.collection.children.link(coll)
    return coll


def _vec3(value, default):
    if value is None:
        return Vector(default)
    return Vector(value)


def _root_base_transform(transform):
    t = transform or {}
    loc = _vec3(t.get('location'), (0.0, 0.0, 0.0))
    if 'rotation' in t:
        rot = Vector([math.radians(float(a)) for a in t['rotation']])
    else:
        rz = float(t.get('rotation_z', 0.0))
        rot = Vector((0.0, 0.0, math.radians(rz)))
    sc = t.get('scale', 1.0)
    if hasattr(sc, '__len__'):
        scale = Vector(sc)
    else:
        scale = Vector((float(sc), float(sc), float(sc)))
    return loc, rot, scale


# ---------------------------------------------------------------------------
# Scene assembly
# ---------------------------------------------------------------------------

def assemble(opts):
    t0 = time.time()
    film_dir, film, shot_entry = find_film(opts, opts['shot'])
    shot_path = os.path.join(film_dir, shot_entry['file'])
    shot = yaml_lite.load_file(shot_path)
    shot_id = shot.get('id', shot_entry['id'])

    fps = int(shot.get('fps', film.get('fps', 24)))
    duration = float(shot.get('duration_seconds', shot_entry.get('duration_seconds', 2.0)))
    frame_end = max(1, int(round(duration * fps)))

    look_name = shot.get('look', film.get('look'))
    if os.path.exists(os.path.join(ROOT, 'assets', 'looks', f'{look_name}.yaml')):
        look_path = os.path.join(ROOT, 'assets', 'looks', f'{look_name}.yaml')
    else:
        look_path = os.path.join(ROOT, look_name)
    look = yaml_lite.load_file(look_path)
    pose_rate = float(look.get('pose_rate', 12))
    step = max(1, int(round(fps / pose_rate)))
    pose_frames = list(range(1, frame_end + 1, step))

    registry, assets = load_registry()
    seed = int(shot.get('seed', 1))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = f'Shot_{shot_id}'
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = frame_end

    # ---- set + actors -------------------------------------------------------
    linked = {}
    set_id = shot.get('set')
    if set_id:
        linked[set_id] = link_asset(set_id, assets, scene, override=False)

    actors = shot.get('actors', []) or []
    actor_built = []
    actor_params = {}
    for idx, acfg in enumerate(actors):
        asset_id = acfg['asset']
        if asset_id not in linked:
            linked[asset_id] = link_asset(asset_id, assets, scene, override=True)
        coll = linked[asset_id]
        info = assets[asset_id]
        root_name = acfg.get('root') or info['root']
        if not root_name:
            raise SystemExit(f'Asset {asset_id!r} has no root empty to place')
        root_obj = coll.objects.get(root_name)
        if root_obj is None:
            root_obj = bpy.data.objects.get(root_name)
        if root_obj is None:
            raise SystemExit(f'Root {root_name!r} not found in collection {info["collection"]!r}')
        arm = next((o for o in coll.objects if o.type == 'ARMATURE'), None)
        if arm is None:
            arm = next((o for o in bpy.data.objects
                        if o.type == 'ARMATURE' and o.override_library and
                        o.name.startswith(asset_id + '_')), None)

        base_loc, base_rot, base_scale = _root_base_transform(acfg.get('transform'))
        root_obj.location = base_loc
        root_obj.rotation_mode = 'XYZ'
        root_obj.rotation_euler = base_rot
        root_obj.scale = base_scale
        actor_id = acfg.get('id', asset_id)
        anim_cfg = acfg.get('animation')

        if anim_cfg:
            clips_path = os.path.join(ROOT, 'assets', 'animations', 'clips.py')
            clips_mod = _load_module(clips_path, 'clay_clips')
            clip_name = anim_cfg['clip']
            if clip_name not in clips_mod.CLIPS:
                raise SystemExit(f'Unknown clip {clip_name!r}; available: {list(clips_mod.CLIPS)}')
            clip = clips_mod.CLIPS[clip_name]
            params = dict(clip.get('defaults', {}))
            override_params = anim_cfg.get('params') or {}
            params.update(override_params)
            params.setdefault('shot_duration', duration)
            # the waddle/rant clip opens its jaw on every glyph emission
            glyphs_cfg = shot.get('glyphs')
            if glyphs_cfg and 'rant_at' not in override_params:
                params['rant_at'] = list(glyphs_cfg.get('emit_times', []))
            # clips can be trimmed to a sub-range of the shot (start/end in seconds)
            start_s = float(anim_cfg.get('start', 0.0))
            end_s = float(anim_cfg.get('end', duration))
            if start_s > 0.0 or end_s < duration:
                clip_frames = [f for f in pose_frames
                               if (f - 1) / fps >= start_s - 1e-6 and (f - 1) / fps <= end_s + 1e-6]
                n = len(clip_frames)
                clip_seed = seed + 17 * (idx + 1) + sum(ord(c) for c in actor_id)
                import random as _random
                rng = _random.Random(clip_seed)
                ctrl = anim_lib.ActorController(actor_id, root_obj, arm, base_loc,
                                                base_rot, base_scale, seed=clip_seed)
                for pi, f in enumerate(clip_frames):
                    ctrl.begin_pose(f, pi, n)
                    clip['fn'](ctrl, ctrl.t, params, rng)
                    ctrl.commit()
                anim_lib.force_constant_interpolation(root_obj, f'{actor_id}_Root')
                if arm is not None:
                    anim_lib.force_constant_interpolation(arm, f'{actor_id}_Rig')
            else:
                ctrl = anim_lib.ActorController(actor_id, root_obj, arm, base_loc,
                                                base_rot, base_scale, seed=seed + 17 * (idx + 1))
                clip_seed = seed + 17 * (idx + 1) + sum(ord(c) for c in actor_id)
                anim_lib.bake_actor_clip(ctrl, clip['fn'], params, pose_frames, seed=clip_seed)
            actor_params[actor_id] = params
            print(f'[shot] actor {actor_id}: {asset_id} clip={clip_name} params={params}')
        else:
            print(f'[shot] actor {actor_id}: {asset_id} (static)')
        actor_built.append({'id': actor_id, 'asset': asset_id, 'root': root_obj,
                            'armature': arm, 'coll': coll,
                            'base_loc': base_loc, 'base_rot': base_rot,
                            'base_scale': base_scale})

    # ---- foot-locked planted walk (optional) --------------------------------
    if shot.get('foot_lock'):
        walk_mod = _load_module(os.path.join(HERE, 'walk_ik.py'), 'clay_walk_ik')
        fl_cfg = shot['foot_lock']
        walk_actor = fl_cfg.get('actor', 'wobble')
        travel = float(fl_cfg.get('travel', actor_params.get(walk_actor, {}).get('travel', 3.6)))
        walk_mod.bake_planted_walk(scene, actor_built, fl_cfg, pose_frames,
                                   fps, duration, travel)

    # ---- procedural clay glyph burst (optional) -----------------------------
    if shot.get('glyphs'):
        glyphs_mod = _load_module(os.path.join(HERE, 'glyphs.py'), 'clay_glyphs')
        glyphs_mod.build_glyphs(scene, actor_built, shot['glyphs'], pose_frames, fps,
                                seed=seed + 31)

    # ---- procedural falling snow (optional) ---------------------------------
    if shot.get('snowfall'):
        snow_mod = _load_module(os.path.join(HERE, 'snow_fx.py'), 'clay_snow_fx')
        snow_mod.build_snowfall(scene, shot['snowfall'], pose_frames, fps,
                                seed=seed + 53)

    # ---- look: world, lights, camera ---------------------------------------
    world_cfg = look.get('world', {})
    cs.setup_world(scene, color=tuple(world_cfg.get('color', (0.010, 0.009, 0.008))),
                   strength=float(world_cfg.get('strength', 0.55)))

    look_coll = cs.new_collection('Look', scene)
    lights = []
    for lcfg in look.get('lights', []):
        light = cs.add_area_light(
            lcfg['name'], lcfg['location'], lcfg['target'], look_coll,
            energy=float(lcfg['energy']), color=tuple(lcfg.get('color', (1.0, 1.0, 1.0))),
            size=float(lcfg.get('size', 4.0)), shape=lcfg.get('shape', 'DISK'))
        lights.append((light, float(lcfg['energy'])))

    cam_coll = cs.new_collection('Camera', scene)
    cam_cfg = shot['camera']
    cam_data = bpy.data.cameras.new('Shot_Cam_data')
    cam_data.lens = float(cam_cfg.get('lens', 55.0))
    cam_data.sensor_width = float(cam_cfg.get('sensor_width', 36.0))
    cam_data.clip_start = float(cam_cfg.get('clip_start', 0.05))
    cam_data.clip_end = float(cam_cfg.get('clip_end', 80.0))
    cam = bpy.data.objects.new('Shot_Cam', cam_data)
    cam_coll.objects.link(cam)
    cam.location = Vector(cam_cfg['location'])
    cs.look_at(cam, cam_cfg['target'])
    if cam_cfg.get('dof', False):
        cam_data.dof.use_dof = True
        cam_data.dof.aperture_fstop = float(cam_cfg.get('fstop', 8.0))
        focus = Vector(cam_cfg.get('focus', cam_cfg['target']))
        cam_data.dof.focus_distance = max(0.1, (focus - cam.location).length)
    scene.camera = cam

    boil = look.get('camera_boil', {})
    anim_lib.bake_camera(cam, cam_cfg, pose_frames,
                         boil_loc=float(boil.get('location', 0.0)),
                         boil_rot_deg=float(boil.get('rotation_deg', 0.0)),
                         seed=seed + 7)
    anim_lib.bake_lights(lights, pose_frames, flicker=float(look.get('light_flicker', 0.0)),
                         seed=seed + 13)

    # ---- renders settings ---------------------------------------------------
    render_mode = opts['render']
    quality_name = opts['quality'] or ('final' if render_mode in ('final', 'poster') else 'animatic')
    quality = look.get('quality', {}).get(quality_name)
    if quality is None:
        raise SystemExit(f'Unknown quality preset {quality_name!r}')
    res = tuple(int(v) for v in quality.get('resolution', (960, 540)))
    samples = int(quality.get('samples', 20))

    cs.setup_render(scene, samples=samples, res=res,
                    exposure=float(look.get('exposure', 0.10)),
                    look=look.get('view_look', 'AgX - Medium High Contrast'))
    try:
        scene.view_settings.view_transform = look.get('view_transform', 'AgX')
        scene.view_settings.look = look.get('view_look', 'AgX - Medium High Contrast')
    except Exception:
        pass
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = frame_end
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.use_file_extension = True

    bpy.context.view_layer.update()
    print(f'[shot] {film["slug"]}/{shot_id}: {frame_end} frames @ {fps} fps, poses every {step} '
          f'frame(s) ({len(pose_frames)} poses), quality={quality_name} {res[0]}x{res[1]} '
          f'{samples} spp, assemble {time.time() - t0:.1f}s')
    return {
        'scene': scene, 'cam': cam, 'shot': shot, 'film': film, 'film_dir': film_dir,
        'shot_id': shot_id, 'fps': fps, 'frame_end': frame_end, 'step': step,
        'pose_frames': pose_frames, 'res': res, 'samples': samples,
        'quality_name': quality_name, 'assets': assets,
    }


# ---------------------------------------------------------------------------
# Render + encode
# ---------------------------------------------------------------------------

def render_still(ctx, frame, out_path):
    scene = ctx['scene']
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'[shot] still f{frame:04d} -> {os.path.relpath(out_path, ROOT)} '
          f'({time.time() - t0:.1f}s)')


def render_frames(ctx):
    scene = ctx['scene']
    out_dir = os.path.join(ROOT, 'build', 'shots', ctx['shot_id'], ctx['quality_name'])
    frames_dir = os.path.join(out_dir, 'frames')
    if os.path.isdir(frames_dir):
        for name in os.listdir(frames_dir):
            if name.startswith('frame_') and name.endswith('.png'):
                os.remove(os.path.join(frames_dir, name))
    os.makedirs(frames_dir, exist_ok=True)
    step = ctx['step']
    t0 = time.time()
    rendered = 0
    prev_path = None
    for f in range(1, ctx['frame_end'] + 1):
        path = os.path.join(frames_dir, f'frame_{f:04d}.png')
        if f > 1 and (f - 1) % step != 0 and prev_path is not None:
            shutil.copyfile(prev_path, path)
            continue
        scene.frame_set(f)
        bpy.context.view_layer.update()
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        rendered += 1
        prev_path = path
        if rendered == 1 or rendered % 6 == 0:
            print(f'[shot] frame {f:04d}/{ctx["frame_end"]:04d} '
                  f'({rendered} unique renders, {time.time() - t0:.1f}s)')
    print(f'[shot] rendered {rendered} unique poses / {ctx["frame_end"]} frames in {time.time() - t0:.1f}s')
    return out_dir, frames_dir


def encode_mp4(frames_dir, frame_end, fps, res, out_mp4):
    """Encode the PNG sequence to H.264 MP4 with Blender's sequencer (no ffmpeg CLI needed)."""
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
        strip = se.strips.new_image(f'f{f:04d}', path, channel=1, frame_start=f)
        if hasattr(strip, 'duration'):
            strip.duration = 1
        else:
            strip.frame_final_duration = 1
    sc.render.use_sequencer = True
    sc.render.use_compositing = False
    # Blender 5.x: 先切 media_type=VIDEO，file_format 枚举里才会出现 FFMPEG
    if hasattr(sc.render.image_settings, 'media_type'):
        sc.render.image_settings.media_type = 'VIDEO'
    sc.render.image_settings.file_format = 'FFMPEG'
    sc.render.ffmpeg.format = 'MPEG4'
    sc.render.ffmpeg.codec = 'H264'
    sc.render.ffmpeg.constant_rate_factor = 'HIGH'
    sc.render.ffmpeg.ffmpeg_preset = 'GOOD'
    sc.render.ffmpeg.audio_codec = 'NONE'
    sc.render.filepath = out_mp4
    # frames are display-referred sRGB PNGs: pass them straight through
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    if not os.path.exists(out_mp4):
        raise RuntimeError(f'MP4 encoding failed, expected {out_mp4}')
    size_mb = os.path.getsize(out_mp4) / (1024 * 1024)
    print(f'[shot] encoded {os.path.relpath(out_mp4, ROOT)} ({size_mb:.2f} MB, '
          f'{frame_end} frames, {time.time() - t0:.1f}s)')


def main():
    opts = parse_args()
    ctx = assemble(opts)
    shot = ctx['shot']
    film = ctx['film']
    shot_id = ctx['shot_id']
    step = ctx['step']
    frame_end = ctx['frame_end']
    render_mode = opts['render']

    if render_mode not in ('none', 'still', 'animatic', 'final', 'poster'):
        raise SystemExit('--render must be none|still|animatic|final|poster')
    if opts['quality'] and opts['quality'] not in ('animatic', 'final'):
        raise SystemExit('--quality must be animatic|final')

    shot_build_dir = os.path.join(ROOT, 'build', 'shots', shot_id)
    os.makedirs(shot_build_dir, exist_ok=True)

    # poster frame: shot.yaml poster_frame, else ~88% through the shot snapped to a pose frame
    if shot.get('poster_frame') is not None:
        poster_frame = int(shot['poster_frame'])
    else:
        raw_poster = int(round(1 + 0.88 * (frame_end - 1)))
        poster_frame = 1 + ((raw_poster - 1) // step) * step
    poster_frame = max(1, min(frame_end, poster_frame))
    still_frame = opts['frame'] if opts['frame'] is not None else poster_frame

    if opts['save']:
        blend_path = os.path.join(shot_build_dir, f"{ctx['quality_name']}.blend")
        bpy.context.scene.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f'[shot] saved {os.path.relpath(blend_path, ROOT)}')

    if render_mode == 'none':
        print(f'[shot] done (assembly only)')
        return

    if render_mode == 'still':
        out_path = os.path.join(shot_build_dir, 'stills',
                                f"{ctx['quality_name']}_f{still_frame:04d}.png")
        render_still(ctx, still_frame, out_path)
        return

    if render_mode == 'poster':
        out_path = os.path.join(shot_build_dir, 'stills', f'poster_f{still_frame:04d}.png')
        render_still(ctx, still_frame, out_path)
        exp_dir = os.path.join(ROOT, 'exports', film['slug'])
        os.makedirs(exp_dir, exist_ok=True)
        dst = os.path.join(exp_dir, f'{shot_id}_poster.png')
        shutil.copyfile(out_path, dst)
        print(f'[shot] exported {os.path.relpath(dst, ROOT)}')
        return

    # animatic / final: render every frame (held frames are copied), encode MP4
    out_dir, frames_dir = render_frames(ctx)
    mp4_path = os.path.join(out_dir, f'{shot_id}_{ctx["quality_name"]}.mp4')
    encode_mp4(frames_dir, frame_end, ctx['fps'], ctx['res'], mp4_path)
    poster_src = os.path.join(frames_dir, f'frame_{poster_frame:04d}.png')
    poster_dst = os.path.join(out_dir, 'poster.png')
    if os.path.exists(poster_src):
        shutil.copyfile(poster_src, poster_dst)
    if opts['export']:
        exp_dir = os.path.join(ROOT, 'exports', film['slug'])
        os.makedirs(exp_dir, exist_ok=True)
        export_mp4 = os.path.join(exp_dir, f'{shot_id}_{ctx["quality_name"]}.mp4')
        shutil.copyfile(mp4_path, export_mp4)
        export_poster = os.path.join(exp_dir, f'{shot_id}_{ctx["quality_name"]}_poster.png')
        shutil.copyfile(poster_dst, export_poster)
        print(f'[shot] exported {os.path.relpath(export_mp4, ROOT)} + poster')
    print(f'[shot] done')


if __name__ == '__main__':
    main()
