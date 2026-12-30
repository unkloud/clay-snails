"""Build a ready-to-animate practice stage (.blend) for clay-snails.

Links the built assets from build/assets/*.blend, places the actors, applies
the tabletop look (world, 4 lights, camera with DOF) and saves a clean scene
with NO baked animation.  Open the result in Blender's GUI and pose/keyframe
the characters and props yourself; or let the AI use it as a starting point.

Usage (inside Blender, from clay-snails/):
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_stage.py
  ../blender/bin/blender -b --python-exit-code 1 -P scripts/build_stage.py -- --stage practice --out stage_template.blend

Requires: build/assets/*.blend (run scripts/build_assets.py first).
Output:   stage_template.blend (git-ignored, regenerate any time)
"""
import bpy
import os
import sys
import time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import yaml_lite
import build_shot as bs


START_HERE = """\
# 练习舞台 START HERE

这是用来练手/拍 Clay 定格风格短片的空白镜头（3 秒，24 fps，一拍二）。
布景、Terry & Pedro、两只袜子、灯光和相机都已经摆好，没有任何预置动画。

## 一拍二（on twos）
时间线 frame_step = 2：方向键 / 播放每次跳 2 帧，一格 = 2 帧（12 姿势/秒，像 Pingu 那种定格动画节奏）。
请在奇数帧（1, 3, 5, ... 71）摆姿势、插关键帧。新关键帧的插值默认已设为 Constant。

## 怎么动起来
- 选角色根空物体 `char_terry_Root` / `char_pedro_Root`：移动 / 旋转 / 缩放整只蜗牛（缩放做挤压拉伸）。
- 选骨架 `char_terry_rig` / `char_pedro_rig`，Ctrl+Tab 进 Pose Mode，选骨骼按 R 旋转：
  body_rear / body_mid / body_head = 身体三段（抬头、前倾、扭动）
  stalk_L_1 / stalk_L_2 / stalk_R_1 / stalk_R_2 = 左右眼柄两段
  eye_L / eye_R = 眼球（缩放 Y 压扁 = 眨眼）
  shell = 壳（一般不动）
  具体轴向语义见 clay-snails/PRODUCTION.md「骨骼旋转语义」。
- 袜子：选 `prop_stocking_plaid_Root` / `prop_stocking_pink_Root`，用缩放做挤压 / 回弹。
- 摆好一个姿势：选中要动的对象/骨骼，按 I 插入 Location / Rotation / Scale 关键帧。
- 播放预览：Space（视口用 Solid 或 Material Preview 更快）。看真实效果按 F12 渲当前帧（约 2 秒）。

## 出片
- 整段预览/成片（在 clay-snails/ 下运行）：
    ../blender/bin/blender -b --python-exit-code 1 -P scripts/render_stage.py -- --name my-gag
  默认按一拍二只渲奇数帧并复制到偶数帧，再用 Blender VSE 编码 MP4 -> build/stage/my-gag/animatic/。
  加 `--quality final` 出 1080p / 160 spp。
- 也可以直接 Ctrl+F12 用 Blender 自己的 Render Animation（不做偶数帧复制，稍慢）。
- 存成别的名字：File > Save As（例如 `shots/my-gag.blend`），保留 `stage_template.blend` 当空白模板。

## Pingu 式小练习
1. 先别改相机：固定机位、强剪影、无对白，用姿势和眼睛演。
2. 一次只练一个动作：眨眼 -> 抬头 -> 眼柄交替摆动 -> 整只蜗牛弹一下。
3. 预备 (anticipation) -> 动作 -> 缓冲 (follow-through)：眼柄永远比身体慢半拍。
4. 30 秒一个小 gag：一个明确的欲求 + 一个反转 + 温暖的结尾。
"""


def parse_args():
    argv = sys.argv
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    opts = {'stage': 'practice', 'out': None}
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--stage':
            opts['stage'] = args[i + 1]; i += 2
        elif a == '--out':
            opts['out'] = args[i + 1]; i += 2
        else:
            raise SystemExit(f'Unknown argument: {a}')
    if opts['out'] is None:
        opts['out'] = os.path.join(ROOT, 'stage_template.blend')
    elif not os.path.isabs(opts['out']):
        opts['out'] = os.path.join(ROOT, opts['out'])
    return opts


def load_look(name):
    path = os.path.join(ROOT, 'assets', 'looks', f'{name}.yaml')
    if not os.path.exists(path):
        path = os.path.join(ROOT, name)
    return yaml_lite.load_file(path)


def build(opts):
    t0 = time.time()
    stage_path = os.path.join(ROOT, 'assets', 'stages', f"{opts['stage']}.yaml")
    stage = yaml_lite.load_file(stage_path)
    look = load_look(stage.get('look', 'stopmotion_tabletop'))
    fps = int(stage.get('fps', 24))
    frame_end = max(1, int(round(float(stage.get('duration_seconds', 3.0)) * fps)))
    frame_step = max(1, int(stage.get('frame_step', 2)))

    registry, assets = bs.load_registry()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = f"Practice_{stage['id']}"
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = frame_end
    scene.frame_step = frame_step

    # ---- set + actors (no animation) ---------------------------------------
    set_id = stage.get('set')
    if set_id:
        bs.link_asset(set_id, assets, scene, override=False)

    cast = []
    for acfg in stage.get('actors', []) or []:
        asset_id = acfg['asset']
        coll = bs.link_asset(asset_id, assets, scene, override=True)
        info = assets[asset_id]
        root_name = acfg.get('root') or info['root']
        root_obj = coll.objects.get(root_name) or bpy.data.objects.get(root_name)
        if root_obj is None:
            raise SystemExit(f"Root {root_name!r} not found in {info['collection']!r}")
        loc, rot, scale = bs._root_base_transform(acfg.get('transform'))
        root_obj.location = loc
        root_obj.rotation_mode = 'XYZ'
        root_obj.rotation_euler = rot
        root_obj.scale = scale
        arm = next((o for o in coll.objects if o.type == 'ARMATURE'), None)
        cast.append((acfg.get('id', asset_id), asset_id, root_obj, arm))
        print(f"[stage] actor {acfg.get('id', asset_id)}: {asset_id} root={root_obj.name} "
              f"arm={arm.name if arm else None} loc={tuple(round(v, 2) for v in loc)}")

    # ---- look: world, lights, camera (static, no boil/flicker) -------------
    world_cfg = look.get('world', {})
    cs.setup_world(scene, color=tuple(world_cfg.get('color', (0.010, 0.009, 0.008))),
                   strength=float(world_cfg.get('strength', 0.55)))
    look_coll = cs.new_collection('Look', scene)
    for lcfg in look.get('lights', []):
        cs.add_area_light(
            lcfg['name'], lcfg['location'], lcfg['target'], look_coll,
            energy=float(lcfg['energy']), color=tuple(lcfg.get('color', (1.0, 1.0, 1.0))),
            size=float(lcfg.get('size', 4.0)), shape=lcfg.get('shape', 'DISK'))

    cam_cfg = stage['camera']
    cam_coll = cs.new_collection('Camera', scene)
    cam_data = bpy.data.cameras.new('Stage_Cam_data')
    cam_data.lens = float(cam_cfg.get('lens', 55.0))
    cam_data.sensor_width = float(cam_cfg.get('sensor_width', 36.0))
    cam_data.clip_start = float(cam_cfg.get('clip_start', 0.05))
    cam_data.clip_end = float(cam_cfg.get('clip_end', 80.0))
    cam = bpy.data.objects.new('Stage_Cam', cam_data)
    cam_coll.objects.link(cam)
    cam.location = Vector(cam_cfg['location'])
    cs.look_at(cam, cam_cfg['target'])
    if cam_cfg.get('dof', False):
        cam_data.dof.use_dof = True
        cam_data.dof.aperture_fstop = float(cam_cfg.get('fstop', 8.0))
        focus = Vector(cam_cfg.get('focus', cam_cfg['target']))
        cam_data.dof.focus_distance = max(0.1, (focus - cam.location).length)
    scene.camera = cam

    # ---- render settings: animatic quality for fast practice ---------------
    quality = look.get('quality', {}).get('animatic', {})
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
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.use_file_extension = True
    scene.render.filepath = '//practice_frames/frame_'

    # ---- timeline markers + in-file notes -----------------------------------
    scene.timeline_markers.clear()
    for s in range(int(frame_end // fps) + 1):
        f = 1 + s * fps
        if f <= frame_end:
            scene.timeline_markers.new(f'{s}s', frame=f)

    txt = bpy.data.texts.new('START_HERE')
    txt.write(START_HERE)
    txt.use_fake_user = True

    # make Terry's root the active object so the Outliner opens on something useful
    for _id, _asset, root_obj, _arm in cast:
        if _id == 'terry':
            for o in bpy.context.view_layer.objects:
                o.select_set(False)
            root_obj.select_set(True)
            bpy.context.view_layer.objects.active = root_obj
            break

    bpy.context.view_layer.update()
    out = opts['out']
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print(f"[stage] {stage['id']}: {frame_end} frames @ {fps} fps, frame_step={frame_step}, "
          f"{len(cast)} actors, quality=animatic {res[0]}x{res[1]} {samples} spp, "
          f"built in {time.time() - t0:.1f}s -> {os.path.relpath(out, ROOT)}")


def main():
    build(parse_args())


if __name__ == '__main__':
    main()
