"""Render a manually animated clay-snails stage file on twos -> PNG + MP4.

Reads any .blend saved from stage_template.blend (or the template itself),
renders the scene's frame range at animatic (960x540 / 20 spp) or final
(1920x1080 / 160 spp) quality, copies each odd frame onto the following even
frame (on twos), and encodes an H.264 MP4 with Blender's own VSE.

Usage (inside Blender, from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/render_stage.py
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/render_stage.py -- --blend shots/my-gag.blend --name my-gag --quality final

Options:
  --blend PATH        stage .blend to render (default: stage_template.blend)
  --name NAME         output base name (default: practice)
  --quality animatic|final   (default: animatic)
  --all-frames        render every frame instead of duplicating odd frames (default: on twos)
  --no-encode         keep the PNG frames only, skip the MP4
Outputs:
  build/stage/<name>/<quality>/frames/frame_0001.png ...
  build/stage/<name>/<quality>/<name>_<quality>.mp4
"""
import bpy
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import yaml_lite
import build_shot as bs


def parse_args():
    argv = sys.argv
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    opts = {'blend': os.path.join(ROOT, 'stage_template.blend'), 'name': 'practice',
            'quality': 'animatic', 'on_twos': True, 'encode': True}
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--blend':
            opts['blend'] = args[i + 1]; i += 2
        elif a == '--name':
            opts['name'] = args[i + 1]; i += 2
        elif a == '--quality':
            opts['quality'] = args[i + 1].lower(); i += 2
        elif a == '--all-frames':
            opts['on_twos'] = False; i += 1
        elif a == '--no-encode':
            opts['encode'] = False; i += 1
        else:
            raise SystemExit(f'Unknown argument: {a}')
    if not os.path.isabs(opts['blend']):
        opts['blend'] = os.path.join(ROOT, opts['blend'])
    return opts


def main():
    opts = parse_args()
    if not os.path.exists(opts['blend']):
        raise SystemExit(f'Missing stage file {opts["blend"]}; run scripts/build_stage.py first')

    look = yaml_lite.load_file(os.path.join(ROOT, 'assets', 'looks', 'stopmotion_tabletop.yaml'))
    quality = look.get('quality', {}).get(opts['quality'])
    if quality is None:
        raise SystemExit(f'Unknown quality {opts["quality"]!r}')
    res = tuple(int(v) for v in quality.get('resolution', (960, 540)))
    samples = int(quality.get('samples', 20))

    bpy.ops.wm.open_mainfile(filepath=opts['blend'])
    scene = bpy.context.scene
    fps = int(scene.render.fps)
    frame_start, frame_end = int(scene.frame_start), int(scene.frame_end)
    step = max(1, int(scene.frame_step or 1))

    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.file_format = 'PNG'

    out_dir = os.path.join(ROOT, 'build', 'stage', opts['name'], opts['quality'])
    frames_dir = os.path.join(out_dir, 'frames')
    os.makedirs(frames_dir, exist_ok=True)
    for name in os.listdir(frames_dir):
        if name.startswith('frame_') and name.endswith('.png'):
            os.remove(os.path.join(frames_dir, name))

    t0 = time.time()
    rendered = 0
    prev_path = None
    for f in range(frame_start, frame_end + 1):
        path = os.path.join(frames_dir, f'frame_{f:04d}.png')
        if opts['on_twos'] and f > frame_start and (f - frame_start) % step != 0 and prev_path:
            import shutil
            shutil.copyfile(prev_path, path)
            continue
        scene.frame_set(f)
        bpy.context.view_layer.update()
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        rendered += 1
        prev_path = path
        if rendered == 1 or rendered % 6 == 0:
            print(f'[stage] frame {f:04d}/{frame_end:04d} ({rendered} unique renders, {time.time() - t0:.1f}s)')
    print(f'[stage] rendered {rendered} unique frames / {frame_end - frame_start + 1} frames in {time.time() - t0:.1f}s')

    if opts['encode']:
        mp4_path = os.path.join(out_dir, f"{opts['name']}_{opts['quality']}.mp4")
        bs.encode_mp4(frames_dir, frame_end, fps, res, mp4_path)
        print(f'[stage] mp4 -> {os.path.relpath(mp4_path, ROOT)}')


if __name__ == '__main__':
    main()
