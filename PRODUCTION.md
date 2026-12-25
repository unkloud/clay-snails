# 粘土定格短片生产流水线

这套流水线把 Terry & Pedro 的粘土模型变成可复用的**资产库**和按镜头组装的**短片**。
原则和建模脚本一致：**脚本与 YAML 是唯一源**，`.blend`、帧序列、`build/` 全是生成物，不提交。

```
assets/                     资产与外观定义（提交）
  registry.yaml             资产清单：id / type / source
  sets/<name>/asset.yaml    布景（无缝背景）
  characters/<name>/asset.yaml + rig.py   角色 + 绑定钩子
  props/<name>/asset.yaml   道具（圣诞袜）
  looks/<name>.yaml         统一外观：帧率、on-twos、AgX、灯光、相机/灯光 boil、画质档
  animations/clips.py       可复用程序化动画片段（CLIPS）
films/<YYYY>-<slug>/        一部短片（提交）
  film.yaml                 片名、fps、look、镜头表
  story.md                  故事与分镜
  shots/<shot_id>/shot.yaml 镜头：相机、布景、演员摆放与动画
  audio/                    音乐 / 音效（待做）
build/                      生成物（git-ignored）
  assets/<id>.blend         每个资产一个干净 .blend（一个集合 + 根空物体 + 可选骨架）
  assets/manifest.json      对象数 / 顶点数 / 包围盒
  shots/<shot_id>/<quality>.blend
  shots/<shot_id>/<quality>/frames/frame_0001.png ...
  shots/<shot_id>/<quality>/<shot>_<quality>.mp4 + poster.png
exports/<film>/             成片 / animatic / 海报（测试镜头的小体积 mp4 与海报提交）
scripts/
  yaml_lite.py              无第三方依赖的 YAML 子集解析器（Blender 内置 Python 没有 PyYAML）
  rig_snails.py             蜗牛骨架生成 + 权重绑定
  anim_lib.py               ActorController、on-twos 烘焙、相机 boil、灯光 flicker
  build_assets.py           按 registry 构建全部资产库
  build_shot.py             组装并渲染一个镜头
```

## 约定

- **单位与坐标**：1 BU = 10 cm；`+Z` 朝上、`−Y` 是正面（相机侧）、`+X` 是角色前进方向。
- **根在原点**：角色与道具的根空物体在原点，脚底 / 袜底落在 `z = 0`；镜头里只移动根空物体。
- **粉袜预镜像**：`prop_stocking_pink` 在资产构建时即沿 X 镜像（脚尖朝 `−X`，贴饰正面仍朝 `−Y`），镜头里不需要负缩放。
- **只 Link 不 Append**：`build_shot.py` 用 `bpy.data.libraries.load(..., link=True)` 链接资产集合；布景直接链接，演员（角色 / 道具）用 **library override** 链接，这样根空物体和骨骼的姿态动画存在镜头文件里，而网格、材质、骨架仍指向资产库——重建资产后所有镜头自动更新。
- **一拍二（on twos）**：时间线 24 fps，动画按 `pose_rate = 12` 采样（每 2 帧一个 pose，72 帧镜头 = 36 个 pose），所有关键帧设为 `CONSTANT` 插值；渲染时只渲奇数帧，偶数帧直接复制上一张 PNG。
- **统一 look**：`assets/looks/stopmotion_tabletop.yaml` 定义 AgX + `AgX - Medium High Contrast`、曝光 0.10、四盏暖色面光、世界光、每 pose 的相机微颤（`camera_boil`）与灯光闪烁（`light_flicker`）。所有镜头共用同一套，保证风格统一。
- **确定性**：镜头 `seed` 决定相机 boil、灯光 flicker 与动画随机数，重复渲染结果一致。

## 资产库

`assets/registry.yaml` 当前登记 5 个资产：

| id | 类型 | 来源 | 说明 |
|---|---|---|---|
| `set_tabletop_xmas` | set | `sets/tabletop_xmas/asset.yaml` | 暖炭色桌面无缝背景（cyclorama） |
| `char_terry` | character | `characters/terry/asset.yaml` | Terry + 骨架 `char_terry_rig` |
| `char_pedro` | character | `characters/pedro/asset.yaml` | Pedro + 骨架 `char_pedro_rig` |
| `prop_stocking_plaid` | prop | `props/stocking_plaid/asset.yaml` | 黄绿格纹袜（脚尖 +X，含礼物） |
| `prop_stocking_pink` | prop | `props/stocking_pink/asset.yaml` | 粉色袜（已镜像，脚尖 −X，含礼物） |

构建（约 3 秒，全部 5 个）：

```bash
/opt/blender45/blender -b --python-exit-code 1 -P scripts/build_assets.py
# 只重建某几个 / 列出清单
/opt/blender45/blender -b --python-exit-code 1 -P scripts/build_assets.py -- char_terry prop_stocking_plaid
/opt/blender45/blender -b --python-exit-code 1 -P scripts/build_assets.py -- --list
```

每个资产保存为 `build/assets/<id>.blend`，内含唯一集合（名字见各 `asset.yaml` 的 `collection`）和根空物体（角色 / 道具），角色另有骨架。`build/assets/manifest.json` 记录对象数、网格数、顶点数与包围盒，便于核对。

### 角色骨架（`rig_snails.py`）

两只蜗牛共用同一套骨骼名，动画片段因此可以互换：

```
body_rear → body_mid → body_head          沿 +X 的脊柱链
shell                                      挂在 body_rear 下（刚性）
stalk_L_1 → stalk_L_2 → eye_L              左眼柄（+Y 侧）
stalk_R_1 → stalk_R_2 → eye_R              右眼柄（−Y 侧）
```

- 身体按 X 在两个关节处 smoothstep 混合权重（关节约 `x = xmax − 0.56` 与 `−0.72`）；壳全权重刚性跟随 `body_rear`；眼柄按沿柄投影参数分两段权重；眼球全权重跟随 `eye_*`。
- 全部用 armature modifier + vertex groups，没有约束或驱动器。
- 骨骼旋转语义（`anim_lib.ActorController` 已封装）：
  - `bone_local(name, x, y, z)`：绕骨骼自身局部轴旋转。身体骨（沿 +X）`x` 正 = 抬头，`z` 正 = 朝 +Y 转；眼球骨（沿 +Z）`scale` 的 local Y = 竖向压扁（眨眼）。
  - `bone_char(name, rx, ry, rz)`：绕角色空间轴旋转（`local = rest⁻¹ · R_char · rest`），用于眼柄前倾 / 侧摆。
  - `root_pose(offset, rot_deg, scale)`：相对 `shot.yaml` 摆放位置的偏移，用于呼吸起伏与整体摇摆。

## 动画片段（`assets/animations/clips.py`）

每个片段是 `fn(ctrl, t, params, rng)`，`t ∈ [0, 1]` 为镜头内归一化时间，`params` 是片段默认值与 `shot.yaml` 覆盖值的合并。当前提供：

| clip | 用途 | 主要参数 |
|---|---|---|
| `peek_curious` | 蜗牛抬头、眼柄交替前伸摆动、眨眼、身体轻晃 | `lift` `lean` `sway` `turn` `delay` `phase` `blink_at` |
| `idle_breath` | 安静待机：呼吸起伏、眼柄慢摆、偶尔眨眼 | `amount` `cycles` `phase` `blink_at` |
| `prop_wiggle` | 道具轻微挤压摇摆（袜子落定） | `amount` `beat_phase` |

`shot.yaml` 里演员的 `animation` 可写 `clip`、`params`，以及可选的 `start` / `end`（秒）把片段裁到镜头的一段。新增片段只需在 `CLIPS` 里加一个函数和默认参数。

## 镜头与短片

`films/2026-xmas-morning/` 是第一部测试短片：

- `film.yaml`：slug `2026-xmas-morning`、24 fps、look `stopmotion_tabletop`、镜头表（`s010_peek` 3.0 s 已实现，其余为计划）。
- `shots/s010_peek/shot.yaml`：布景 `set_tabletop_xmas`；相机 55 mm、从 `[0.42, -16.1, 4.72]` 缓推到 `[0.28, -14.55, 4.42]`，f/8 景深对焦前景蜗牛；两只袜子在后景左右（`x = ±4.05`），Terry 与 Pedro 在前景（`x = ∓1.95, y = −1.30`）做 `peek_curious`，袜子做 `prop_wiggle`；`poster_frame: 63`。

### 渲染命令

```bash
# 只组装并保存 build/shots/s010_peek/<quality>.blend（不渲染）
/opt/blender45/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render none

# 渲染单帧静帧检查构图（animatic 画质 960×540 / 20 spp，约 2 秒）
/opt/blender45/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render still --frame 63 --no-save

# 渲染 3 秒 animatic（72 帧 / 36 个唯一 pose，约 1 分钟）并导出到 exports/2026-xmas-morning/
/opt/blender45/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render animatic --export

# 渲染 1080p 海报帧（final 画质 1920×1080 / 160 spp，约 12 秒）
/opt/blender45/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render poster

# 渲染整条 final 镜头（1080p / 160 spp）
/opt/blender45/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render final --export
```

`build_shot.py` 选项：

- `--shot <id>`（必填）：`film.yaml` 镜头表里的镜头 id。
- `--film <目录|slug>`：多部影片时指定；只有一部包含该镜头时可省略。
- `--quality animatic|final`：覆盖画质档（默认 `--render animatic` 用 animatic，`final` / `poster` 用 final）。
- `--render none|still|animatic|final|poster`：默认 `none`。
- `--frame <N>`：`still` / `poster` 的帧号（默认 `poster_frame`，未设时取约 88% 处的 pose 帧）。
- `--export`：把 mp4 与海报复制到 `exports/<film>/`。
- `--no-save`：不写 `build/shots/<shot>/<quality>.blend`。

### 输出

- 帧序列：`build/shots/<shot_id>/<quality>/frames/frame_0001.png …`（偶数帧是上一张的拷贝，保证 on twos）。
- 视频：`build/shots/<shot_id>/<quality>/<shot_id>_<quality>.mp4`（H.264，由 Blender VSE 把 PNG 序列编码，无需系统 ffmpeg；编码时用 `Standard` / `look=None` / 曝光 0 直通显示参考像素）。
- 导出：`exports/<film>/<shot_id>_<quality>.mp4`、`<shot_id>_<quality>_poster.png`、`<shot_id>_poster.png`。

## 如何新增

**新增资产**：在 `assets/<type>/<name>/asset.yaml` 写好配置（`id`、`type`、`collection`、根 / 构建参数），在 `assets/registry.yaml` 登记，然后运行 `build_assets.py`。新类型在 `build_assets.py` 的 `BUILDERS` 里加一个构建函数即可；角色绑定写在各自的 `rig.py` 里。

**新增镜头**：在 `films/<film>/shots/<shot_id>/shot.yaml` 写 `id`、`duration_seconds`、`set`、`camera`、`actors`（`asset` + `transform` + 可选 `animation`），并在 `film.yaml` 的 `shots` 列表登记 `id` / `duration_seconds` / `file`。先 `--render still` 看构图，再渲 animatic。

**新增 look**：复制 `assets/looks/stopmotion_tabletop.yaml` 改灯光 / 曝光 / 画质档，在 `film.yaml` 或 `shot.yaml` 里用 `look: <name>` 引用。

## 当前测试镜头 `s010_peek`

- 时长 3.0 s（72 帧 @ 24 fps，36 个唯一 pose），animatic 960×540 / 20 spp，海报 1920×1080 / 160 spp。
- 画面：暖光炭色桌面上，黄绿格纹袜（左）与粉色袜（右）立在后方，Terry（左前）与 Pedro（右前）朝右前方抬头；相机缓慢推近。
- 动作：两只袜子轻微挤压摇摆后稳住；Terry 先抬头、眼柄前伸交替摆动，Pedro 晚约 0.09 s 跟上、摆幅更大；两只蜗牛各眨眼两次（Terry 约 1.1 s / 2.4 s，Pedro 约 0.9 s / 2.0 s）；全程带相机微颤与灯光闪烁。
- 产物：`exports/2026-xmas-morning/s010_peek_animatic.mp4`、`s010_peek_animatic_poster.png`、`s010_peek_poster.png`。
