# 粘土定格短片生产流水线

这套流水线把 Terry & Pedro 的粘土模型变成可复用的**资产库**和按镜头组装的**短片**。
原则和建模脚本一致：**脚本与 YAML 是唯一源**，`.blend`、帧序列、`build/` 全是生成物，不提交。

Blender 统一使用项目本地的 **5.2.6 LTS**：`../blender/bin/blender`（见 `../blender/README.md`；不要用系统 4.0.2 或旧的 `/opt/blender45`）。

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
  rig_wobble.py             企鹅 Wobble 骨架生成 + 权重绑定
  build_pip.py / rig_pip.py 小圆企鹅 Pip 建模、24 骨骨架与坐姿 / 站姿 / 表情预设
  build_snowman.py / rig_snowman.py   雪人建模（可爱版沿用既有弹珠眼 + 独立红圣诞帽 + 格子呢围巾 / 暗黑版扣子眼 + 愤怒下撇嘴 + 灰身 / 黑围巾变体）、可爱版 17 骨 / 暗黑版 15 骨骨架与 breeze / shadow_fume 姿态
  build_snowman_dark.py     暗黑分身 Shadow 独立模型 SnowmanDark.blend + 主视觉 / 特写 / 五视图
  scarf_studio.py / rig_scarf.py      垂坠薄围巾（worn / display 两套版式）、珊瑚格子呢羊毛材质（plaid_u / plaid_v + 斜纹）、10 骨风摆骨链与 scarf_wind 波动
  build_scarf.py            独立围巾道具 Scarf.blend + 展示渲染
  snow_scene_studio.py      简单雪景布景 set_snow_scene（冰蓝背景 / 雪毯 / 6 雪堆 / 4 棵带雪帽云杉）
  snow_fx.py                镜头级飘雪 snowfall（六角星雪花、风漂 + 下落 + 自旋、按 pose 定格）
  sunglasses_studio.py      独立墨镜道具：镜框 / 镜片 / 镜腿构建、单摆与佩戴变换
  anim_lib.py               ActorController、on-twos 烘焙、相机 boil、灯光 flicker
  walk_ik.py                锁脚步态求解（抬脚—迈步—落地—世界坐标锁脚 + 骨盆起伏）
  glyphs.py                 程序化 3D 粘土字符（螺旋盘旋 + 沿法线飞出）
  build_assets.py           按 registry 构建全部资产库
  build_shot.py             组装并渲染一个镜头
  make_shot_sheets.py       用雪地 Demo 的 animatic 帧合成 8 帧联系表（breeze / twins）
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

`assets/registry.yaml` 当前登记 13 个资产：

| id | 类型 | 来源 | 说明 |
|---|---|---|---|
| `set_tabletop_xmas` | set | `sets/tabletop_xmas/asset.yaml` | 暖炭色桌面无缝背景（cyclorama） |
| `set_snow_scene` | set | `sets/snow_scene/asset.yaml` | 简单雪景：冰蓝背景 `Snow_Cyclorama` + 雪毯高度场 `Snow_Ground` + 6 个雪堆 + 4 棵手捏积雪云杉（44 个网格 / 40,990 顶点） |
| `char_terry` | character | `characters/terry/asset.yaml` | Terry + 骨架 `char_terry_rig` |
| `char_pedro` | character | `characters/pedro/asset.yaml` | Pedro + 骨架 `char_pedro_rig` |
| `char_snanta` | character | `characters/snanta/asset.yaml` | Snanta（戴歪圣诞帽的蜗牛）+ 骨架 `char_snanta_rig`（含 4 根帽子骨骼） |
| `char_wobble` | character | `characters/wobble/asset.yaml` | Wobble（傻乎乎但油嘴滑舌的粘土企鹅：亮橙黄色真实企鹅短喙 + 卷舌坏笑，脸戴墨镜，白衬衫 + 一体建模的厚缎纹领带，身体与叉腰鳍肢经体素融合成无缝一张皮、没有手）+ 骨架 `char_wobble_rig`（25 根骨骼，含下颚 `jaw` / 小鱼 / 墨镜 / 眼皮 / 鳍肢 / 绿色棉拖鞋；无 hand 骨） |
| `char_pip` | character | `characters/pip/asset.yaml` | Pip（圆滚滚的小粘土企鹅：炭黑无缝身体 + 白脸白肚、蛋壳白眼白 + 深咖大虹膜 + 白高光、短钝橙喙、体素融合双鳍、独立建模的橘橙三趾脚）+ 骨架 `char_pip_rig`（24 骨，含 `iris_*` 视线 / `lid_*` `brow_*` 表情 / `leg_* → foot_*` 独立脚；rest 为站姿，`rig_pip.apply_pose(arm, 'sit')` 得坐姿） |
| `char_snowman` | character | `characters/snowman/asset.yaml` | Snowman 可爱版（手揉白雪球 + 胡萝卜鼻 + 沿用既有两颗半嵌的压扁黑曜石玻璃弹珠眼 + 独立红色圣诞帽 `Snowman_Hat*`：梨形软帽身 / 卷边帽檐 / 绒球 + 独立珊瑚色格子呢垂坠薄围巾 `Snowman_Scarf_*`：围裹环 / 外裹 / 5 节前长尾 / 4 节侧后尾）+ 骨架 `char_snowman_rig`（17 骨，含 `hat` → `hat_pom` 与 `scarf` / `scarf_tail_01–05` / `scarf_end_01–04`） |
| `char_snowman_dark` | character | `characters/snowman_dark/asset.yaml` | Shadow 暗黑分身（同款雪球轮廓但为灰烬灰身体、内下倾黑色扣子眼 + 骨白 X 缝线、余烬橘胡萝卜鼻、炭黑愤怒下撇嘴、松垮 0.185 的黑色垂坠围巾 + `worn_dark` 版式）+ 骨架 `char_snowman_dark_rig`（15 骨，同名围巾骨） |
| `prop_sunglasses` | prop | `props/sunglasses/asset.yaml` | 独立粘土墨镜（粗黑威法者框 + 亮面墨蓝镜片 + 耳勾镜腿；可单摆，也可按根节点 `wear_*` 元数据戴到 Wobble 上） |
| `prop_scarf` | prop | `props/scarf/asset.yaml` | 独立珊瑚色格子呢围巾小道具（平铺版 `Scarf_Wrap` / `Scarf_WrapDrape` / `Scarf_TailLong` / `Scarf_TailBack`，材质 `Clay_Scarf_Plaid_Coral` + `plaid_u` / `plaid_v` 属性 + 自带风摆骨架 `prop_scarf_rig` 10 骨；与 `char_snowman` 的围巾骨同名） |
| `prop_stocking_plaid` | prop | `props/stocking_plaid/asset.yaml` | 黄绿格纹袜（脚尖 +X，含礼物） |
| `prop_stocking_pink` | prop | `props/stocking_pink/asset.yaml` | 粉色袜（已镜像，脚尖 −X，含礼物） |

构建（约 12 秒，全部 13 个）：

```bash
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_assets.py
# 只重建某几个 / 列出清单
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_assets.py -- char_terry prop_stocking_plaid
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_assets.py -- --list
```

每个资产保存为 `build/assets/<id>.blend`，内含唯一集合（名字见各 `asset.yaml` 的 `collection`）和根空物体（角色 / 道具），角色另有骨架。`build/assets/manifest.json` 记录对象数、网格数、顶点数与包围盒，便于核对。每个构建出来的资产还会由 `scripts/copyright_notice.py` 写入版权元数据（场景与对象 / 网格 / 材质的自定义属性 + `COPYRIGHT` 文本块；见 [`COPYRIGHT.md`](COPYRIGHT.md)）。

### 角色骨架（`rig_snails.py`）

三只蜗牛共用同一套基础骨骼名，动画片段因此可以互换：

```
body_rear → body_mid → body_head          沿 +X 的脊柱链
shell                                      挂在 body_rear 下（刚性）
stalk_L_1 → stalk_L_2 → eye_L              左眼柄（+Y 侧）
stalk_R_1 → stalk_R_2 → eye_R              右眼柄（−Y 侧）
```

- 身体按 X 在两个关节处 smoothstep 混合权重（关节约 `x = xmax − 0.56` 与 `−0.72`）；壳全权重刚性跟随 `body_rear`；眼柄按沿柄投影参数分两段权重；眼球全权重跟随 `eye_*`。
- 全部用 armature modifier + vertex groups，没有约束或驱动器。
- Snanta 的帽子绑定（`build_snanta_rig`，`rig_type='snail_hat'`）在基础骨骼之上追加 4 根骨骼，全部挂在 `shell` 下：
  - `hat_base → hat_tip`：红色帽身，沿帽身 `hat_t` 属性（帽檐 0 → 帽尖 1）在 `t≈0.54–0.84` 间平滑混合权重；用来做帽尖滞后、回弹和 follow-through。
  - `hat_brim`：白色卷边帽檐（刚性），是 `hat_base` 的子骨骼。
  - `pom`：白色绒球（刚性），是 `hat_tip` 的子骨骼。
  - 现有 `peek_curious` / `idle_breath` 不需要改：帽子会跟随 `shell → body_rear`，需要帽子表演时再在阶段脚本里单独旋转 `hat_base` / `hat_tip` / `pom`。
- 骨骼旋转语义（`anim_lib.ActorController` 已封装）：
  - `bone_local(name, x, y, z)`：绕骨骼自身局部轴旋转。身体骨（沿 +X）`x` 正 = 抬头，`z` 正 = 朝 +Y 转；眼球骨（沿 +Z）`scale` 的 local Y = 竖向压扁（眨眼）。
  - `bone_char(name, rx, ry, rz)`：绕角色空间轴旋转（`local = rest⁻¹ · R_char · rest`），用于眼柄前倾 / 侧摆。
  - `root_pose(offset, rot_deg, scale)`：相对 `shot.yaml` 摆放位置的偏移，用于呼吸起伏与整体摇摆。

### 企鹅骨架（`rig_wobble.py`，`rig_type='penguin'`）

Wobble 是直立角色，面朝 `−Y`（相机侧），`+X` 是角色左侧（画面右侧），鞋底落在 `z = 0`，根空物体在原点。骨架 `char_wobble_rig` 共 25 根骨骼：

```
hips → spine → chest → neck → head          躯干 + 脸板链
  head → tuft                               头顶三撮呆毛
  head → beak                                墨黑带钩上喙（喙顶压着墨镜）
    beak → jaw                               亮黄橙下颚 + 口腔内衬 + 珊瑚色舌头（静置就是歪嘴坏笑）
  head → fish                               卡在左侧嘴角的小青鱼（挂在 beak 下）
  head → glasses                            独立墨镜道具（Wobble_Sunglasses_*，刚性跟随）
  head → eye_L → lid_L, eye_R → lid_R        大小眼 + 卷唇眼皮
  head → brow_L, brow_R                     一高一低的两条眉毛
  chest → flipper_L_upper → flipper_L_lower     叉腰左鳍肢（与身体融合，无 hand 骨）
  chest → flipper_R_upper → flipper_R_lower     叉腰右鳍肢（与身体融合，无 hand 骨）
  hips → leg_L → foot_L, leg_R → foot_R      短腿 + 固定在脚骨上的整只绿色棉拖鞋
  hips → tail                               三瓣尾羽
```

- **权重（身体 + 鳍肢融合）**：`Wobble_Body` 现在同时包含躯干、左右鳍肢和领带（体素 0.019 融合成一张连续皮肤，没有独立 `Wobble_Flipper_*` 物体）。`_body_pairs()` 对躯干部分仍按 Z 高度在 `hips→spine→chest→neck→head` 间混合（分界 1.12 / 1.62 / 2.12 / 2.38），同时把顶点投影到每条鳍肢的样条中心线：在局部鳍肢半径 `1.45r` 内鳍肢影响为 1、到 `2.30r` 衰减为 0；沿鳍肢弧长 `u` 在 `-0.08 → 0.28 BU` 内从躯干过渡到 `flipper_*_upper`，再在 `u/total = 0.27–0.63` 间过渡到 `flipper_*_lower`。融合皮肤的顶点权重以 **0.002 步长**分桶写入（不用粗 0.01 分桶，避免高密度网格出现条带折痕），身体 Armature 修改器启用 Preserve Volume。两块白衬衫贴片仍只跟躯干权重；脸罩、眼睛、眼皮、眉毛、呆毛、上喙、下颚 / 口腔 / 舌头、小鱼、墨镜、脚、尾巴为刚性权重（`Wobble_Beak` + 小鱼 → `beak` / `fish`，`Wobble_BeakLower` / `Wobble_Mouth` / `Wobble_Tongue` → `jaw`）；没有 `flip_s`、没有手部网格 / hand 骨、也没有喉囊 / `pouch_s`；每只绿色棉拖鞋只剩 3 个零件（`ClogBody` 鞋面 / `ClogSole` 苔绿鞋底 / `ClogRim` 鞋口卷环），全部 100% 绑在对应 `foot_*` 上；透气孔小点和鞋带饰物已删除。
- **独立墨镜**：脸上没有黑色眼罩块；墨镜是 `prop_sunglasses` 道具，在 Wobble 身上以 `Wobble_Sunglasses_*` 8 个独立网格存在，并 100% 绑在 `glasses` 骨上（骨骼原点在佩戴中心 `[0.0, -0.985, 2.735]`，镜框下沿前倾 17°、整体略歪 -2.5° 压在喙顶）。要摘墨镜：隐藏 / 删除 `Wobble_Sunglasses_*` 即可，眼睛和脸罩不受影响；要动画墨镜：用 `bone_char('glasses', rx/ry/rz)`。`prop_sunglasses` 资产使用同一套网格生成函数，根部带 `wear_origin / wear_tilt_x_deg / wear_askew_y_deg` 供重新佩戴。`prop_sunglasses` 的 stand-alone 版本根在原点、底边落在 z = 0、镜腿向后弯；`prop_sunglasses` 场景里没有骨架。
- **`bone_char` 旋转语义**（企鹅用这个最直观）：`rx` 正 = 向前 / 向下点头，负 = 抬头后仰；`ry` 正 = 上半身向 `+X`（角色左侧）倒，负 = 向 `-X` 倒；`rz` 正 = 朝 `+X`（角色左侧）转，负 = 朝 `-X` 转。
- **鳍肢（没有手，肩部无缝）**：每侧只有 `flipper_*_upper → flipper_*_lower` 两段，末端就是扁平鳍尖；鳍肢根与身体融合为一张皮肤，靠 `_body_pairs()` 的混合权重在肩头形成平滑过渡，转动肩膀时不会出现缝隙。左鳍（`+X` 侧）`ry` 负 = 肘部抬起外撑，右鳍（`-X` 侧）`ry` 正 = 抬起外撑；`flipper_*_lower` 用反向 `ry` 做部分补偿（`penguin_akimbo` 里是 `1.0 + 5.5 × pump`），既让鳍尖大致留在腰侧，又不过度挤压肘部内侧。
- **下颚 / 嘴（油嘴滑舌）**：`jaw` 的静置姿态已经张开 8.5° 并侧倾 4°（歪嘴坏笑，左侧嘴角靠近小鱼并挑起）；`bone_char('jaw', rx=正)` = 继续张嘴 / 下颚向下掉，`rx=负` = 合嘴；`ry=正` = 继续歪嘴角，`rz` = 左右错动；`beak` 可小幅点动上喙。`penguin_akimbo` 用 `jaw` 做三拍 / 两拍叠加的碎嘴开合，让 Wobble 像在滔滔不绝地忽悠人。
- **眼睛 / 眼皮 / 眉毛**：`eye_L` / `eye_R` 沿 `−Y`，故 local Z 缩放 = 竖向眨眼（配合 local X 放大做挤压拉伸），瞳孔和高光与眼白绑在同一根 `eye_*` 骨上，缩放时一起动，不会漂移；`lid_R`（小眼）`rx` 正 = 眼皮往下合；`brow_L` `ry` 负 = 抬眉，`brow_R` `ry` 正 = 抬眉。
- **腿脚**：`leg_* rx` 负 = 向前抬腿踢，`foot_* rx` 正 = 鞋尖下压 / 点地；`tail rz` 左右摇，`tuft` 做呆毛的滞后晃动。
- **小鱼**：`fish` 骨可绕 `ry` 上下甩尾、绕 `rz` 左右摆；不想要鱼时隐藏 / 删除 `Wobble_Fish_*` 五个网格即可，不影响骨架。

### 小圆企鹅骨架（`rig_pip.py`，`rig_type='penguin_pip'`）

Pip 与 Wobble 同朝向（面朝 `−Y`，`+X` 角色左侧，脚底 `z = 0`），共 24 根骨骼：

```
hips → spine → chest → neck → head      躯干 + 白脸链
  head → beak → jaw                      短钝橙喙 / 张嘴啾啾
  head → eye_L → iris_L → (glints), lid_L, brow_L    白眼白 + 深咖虹膜 + 眼皮 + 眉毛
  head → eye_R → iris_R → (glints), lid_R, brow_R
chest → flipper_L_upper → flipper_L_lower     体素融合的双鳍（0.002 精度肩部权重）
chest → flipper_R_upper → flipper_R_lower
hips → leg_L → foot_L, leg_R → foot_R     长腿根 + 独立三趾橙脚
hips → tail                              融合进身体的三瓣小尾羽（尾根平滑权重）
```

- **站 / 坐 / 表情姿态**：骨架 rest 为**站姿**（双脚平踩 `z = 0`，`leg_*` 长 `0.408`，髋在 `z = 0.55`、踝在 `z = 0.150`）；`rig_pip.apply_pose(arm, 'sit')` 降低骨盆、把 `leg_L/R` 向前平移 `(0, -0.340, 0.050)` 并把 `foot_L/R` 翘起，得到参考照片里的坐姿（长橙腿根仍埋在体内、不露缝）。另提供 `stand` / `waddle_mid` / `happy` / `shy` / `surprised` / `sleepy` / `curious` / `determined` 命名姿态；`Pip_Brow_L/R` 石板灰粘土眉毛常驻可见，随表情做上下抬压与倾角变化。`set_location_offsets()` / `set_brow_offsets()` 供 `clips.py` 在每个 pose 上单独 K 髋、腿与双眉的 `location`（`ActorController` 只 K 旋转和缩放）。
- **眼睛 / 表情**：`eye_*` 沿 `−Y`（local Z = 世界 +Z），竖向 scale = 粘土眨眼；`iris_*` 是大号深咖啡虹膜与两颗高光的父骨，`bone_char('iris_L/R', ry/rz)` 转眼珠做视线；`lid_*` 眨眼压合；`brow_L/R` 的 `ry` 负 / 正分别为外侧抬起与内侧抬起（配 `set_brow_offsets` 整体上抬/压低），坐姿待机随视线一高一低挑眉、走路随步频起伏、开心上扬、惊讶高挑、害羞/困倦压眉、较真皱眉；`jaw` 张嘴啾啾。
- **独立脚与 wobbly 走路**：`Pip_Foot_L/R` 是独立网格、100% 绑 `foot_*`，绝不焊死在身体上。`shot.yaml` 的 `foot_lock:` 参数见 `films/2026-pip-waddle/shots/s010_waddle/shot.yaml`（`leg_length: 0.408`、`ankle_z: 0.150`、`lateral: 0.310`、`step_lift: 0.115`），由 `walk_ik.py` 解算零滑移锁脚与骨盆起伏；`pip_waddle_walk` 负责左右摇摆、双鳍反相扑扇、眼珠领先转头与眨眼。

### 雪人、独立圣诞帽与围巾骨架（`rig_snowman.py` / `rig_scarf.py`，`rig_type='snowman'` / `'scarf_prop'`）

雪人同样面朝 `−Y`，`+X` 是角色左侧，雪球底落在 `z = 0`。`char_snowman_rig` 共 17 根骨骼（暗黑分身 `char_snowman_dark_rig` 没有帽子骨骼，仍是 15 根）：

```
body → head → nose                    下雪球 → 上雪球 → 胡萝卜鼻
  head → eye_L / eye_R                两颗沿用既有的半嵌黑曜石弹珠眼（刚性跟随）
  head → hat                          红色圣诞帽：帽身 + 卷边帽檐（独立网格组）
    hat → hat_pom                     白色绒球 + 帽身弯折段（滞后轻摆）
body → scarf                          围巾环（独立小道具的根，挂在身体上）
  scarf → scarf_tail_01 → 02 → 03 → 04 → 05   前长尾 5 节骨链（贴胸垂到 z≈0.36）
  scarf → scarf_end_01  → 02  → 03  → 04      侧后副尾 4 节骨链（自由垂到 z≈0.53）
```

- **权重**：`Snowman_Body` → `body`；`Snowman_Head` → `head`；`Snowman_Nose` → `nose`；`Snowman_Eye_L/R` → `eye_L/R`；`Snowman_Hat` 帽身沿 `hat_t`（0=帽檐 → 1=帽尖）在 0.56–0.98 区间 smoothstep 从 `hat` 过渡到 `hat_pom`，`Snowman_HatBrim` → `hat`（刚性），`Snowman_HatPom` → `hat_pom`（刚性）；`Snowman_Scarf_Wrap` / `Snowman_Scarf_WrapDrape` → `scarf`（刚性）。两条尾巴 `Snowman_Scarf_TailLong` / `Snowman_Scarf_TailBack` 沿顶点属性 `scarf_s`（0=根 → 1=尖）在各自骨链上做单位分解：关节 `cuts` 两侧 ±0.04 弧长窗口内 smoothstep 过渡，每个顶点最多混合相邻两根骨，Armature 修改器开 Preserve Volume。`prop_scarf_rig` 用同一套权重函数，只是 `placement='display'` 的几何与关节位置不同。
- **旋转语义**（`rig_scarf.char_q` / `ActorController.bone_char`，角色空间）：`rx` 正 = 前俯（绕 +X），`ry` 正 = 向 +X 侧倾 / 抬左尾，`rz` 正 = 朝 +X 转。前长尾从胸口垂下（指向 `−Z` 并略向 `+X`），所以 `ry` 负 = 向左上掀起、`rx` 负 = 从肚皮表面向前剥离；侧后尾指向 `−X/+Y/−Z`，`rx` 正和 `ry` 正 = 向后外侧抬尾。`scarf` 骨可小幅晃动整圈围巾环；`nose` 可左右 / 上下点动；`eye_L/R` 骨沿各自弹珠的脸部法线方向，可做很小的“弹珠轻晃”；`hat` 随头轻摆、`hat_pom` 相对帽身滞后摆动。
- **帽子与格子呢建模**：`build_snowman.py` 的 `SNOWMAN['hat']` 给出 8 点脊线、带 `fold=(0.34, 0.095, 0.080, 0.85)` 的梨形红帽、卷边帽檐和绒球；`build_snowman_hat()` 复用 `build_snanta.build_hat_cone()` / `build_hat_brim()` 与 `clay_studio.build_eye_ball()` 生成三个独立网格。`scarf_studio.py` 的 `_build_wrap_loop()` 与 `_build_scarf_band()` 在生成网格时写入 `plaid_u` / `plaid_v` 两个 FLOAT POINT 属性（`PLAID_PERIOD=0.36`、绕颈 10 个完整循环无缝）；`make_plaid_scarf_material()` 用 Attribute 节点读入，横竖同套锈红 / 琥珀 / 奶白细条格，叠 26 肋斜纹、杂色和绒面凹凸；暗黑分身传入自己的 `mats['scarf']`（纯黑），完全不受影响。
- **风摆**：`rig_scarf.scarf_wind_rotations(t, params)` 只产生抬升 / 向外剥离 / 侧甩 / 扭转：长尾 `ry = −(base·lift·env + wave·amount·puff)`、`rx = −(base_x·lift·env + wave_x·amount·puff_x)`、`puff, puff_x ∈ [0,1]`，5 节骨按 `0.56·lag` 依次滞后，形成从领口传到尾尖的波浪；侧后尾 4 节用正 `rx` / `ry` 向后外方抬起，`puff` 相位略领先。所有抬升项非负，所以阵风只会把围巾吹离雪球，不会反向压进身体。`ActorController` 通过 `bone_char` 把同一组旋转 K 到 `char_snowman_rig` 或 `prop_scarf_rig` 的同名骨上；`rig_snowman.breeze_rotations()` 额外给 `hat` / `hat_pom` 输出小幅滞后摆角，暗黑分身没有这两根骨时自动跳过。
- **暗黑分身变体（`char_snowman_dark` / `SnowmanDark_rig`）**：`build_snowman.py` 的 `SNOWMAN_DARK` 用同一套雪球 / 胡萝卜 / 围巾生成器，但不带 `hat` 配置：`eye_style='button'` 生成 `SnowmanDark_EyeButton_L/R`（椭圆黑纽扣车削体 + 4 个 EXACT 布尔穿线孔）与 `SnowmanDark_EyeThread_L/R`（骨白 X 缝线），`spec['mouth']` 生成 9 控制点、24 边扫掠的炭黑下撇嘴 `SnowmanDark_Mouth`（中心 `z=1.86`，两嘴角垂到 `z≈1.76`），`scarf_placement='worn_dark'` 让黑围巾整体再下移 0.185 BU 并重新贴合胸前 / 侧后的雪球表面。绑定仍在 `rig_snowman.build_rig`：暗黑版把 `EyeButton` + `EyeThread` 绑 `eye_L/R`，把 `Mouth` 刚性绑 `head`；没有帽骨，围巾骨名与可爱版一致，所以 `snowman_breeze` / `scarf_wind` 也能直接套用。独立 `.blend` 为 `SnowmanDark.blend`（集合 `SnowmanDark` + `Studio`，12 个网格 / 14 对象 / 53,558 顶点）。
- **独立性**：`char_snowman` 中帽子是 3 个独立网格（`Snowman_Hat` / `Snowman_HatBrim` / `Snowman_HatPom`），围巾是 4 个独立网格（`Snowman_Scarf_*`），两组都以各自前缀开头、可一键隐藏 / 删除，无任何几何与雪球或彼此融合；`char_snowman_dark` 只有 4 个围巾网格。`build_assets.py` 的 `char_snowman` 资产不含 `prop_scarf` 集合，`prop_scarf` 资产也没有雪人 / 雪球 / 帽子对象。`prop_scarf_Root` 带 `wearable_prop=True`、`worn_by=char_snowman`、`wind_clip=scarf_wind`、`rest_placement=display` 元数据；佩戴版不是刚体换位，而是由 `scarf_studio.build_scarf_meshes(..., placement='worn')` 生成。

## 动画片段（`assets/animations/clips.py`）

每个片段是 `fn(ctrl, t, params, rng)`，`t ∈ [0, 1]` 为镜头内归一化时间，`params` 是片段默认值与 `shot.yaml` 覆盖值的合并。当前提供：

| clip | 用途 | 主要参数 |
|---|---|---|
| `peek_curious` | 蜗牛抬头、眼柄交替前伸摆动、眨眼、身体轻晃 | `lift` `lean` `sway` `turn` `delay` `phase` `blink_at` |
| `idle_breath` | 安静待机：呼吸起伏、眼柄慢摆、偶尔眨眼 | `amount` `cycles` `phase` `blink_at` |
| `prop_wiggle` | 道具轻微挤压摇摆（袜子落定） | `amount` `beat_phase` |
| `penguin_akimbo` | **Wobble 专用**：踩着青柠绿棉拖鞋左右摇摆小跳，叉腰肘部交替外撑，下颚快速开合（油嘴滑舌）、舌头随下颚甩动、小鱼甩尾、墨镜弹跳、眉毛起伏、一拍二粘土眨眼（未知骨骼自动忽略，根节点摇摆对任何角色都有效） | `amount` `phase` `strut_rate` `fish_flop` `blink_at` |
| `penguin_waddle_walk` | **Wobble 专用**：沿 `+X` 边走边左右摇摆，骨盆随步频扭动、躯干/头部反向稳定、叉腰肘部对侧摆动，每次 `rant_at` 发射时下颚大张、头后仰；腿部由 `foot_lock:` 的 IK 烘焙接管，不在此片段里踢腿 | `amount` `phase` `step_period` `travel` `fish_flop` `burst_width` `rant_at` `blink_at` |
| `scarf_wind` | **通用围巾风摆**：5 节垂坠长尾与 4 节侧后尾按阵风从根到尖依次掀起 / 外剥 / 横向甩动，环骨轻颤；可用于 `prop_scarf` 单摆，也可直接作用于 `char_snowman` 的围巾骨 | `amount` `cycles` `phase` `direction` `lift` `lag` |
| `snowman_breeze` | **雪人专用（也适用于 Shadow）**：身体 / 头部随阵风轻摆，胡萝卜鼻点动，两只黑曜石弹珠眼轻晃，红色圣诞帽与绒球滞后轻摆（仅在存在 `hat` / `hat_pom` 骨时生效），独立格子呢围巾在 2 个阵风峰中从垂坠状态被掀起、横向甩动并沿 5+4 节骨链传波 | `amount` `cycles` `phase` `wind` `direction` |
| `snowman_shadow_fume` | **暗黑分身 Shadow 专用**：前倾跺脚弹跳、压低并左右摇晃的头、快速抽动的胡萝卜鼻、乱颤的扣子眼、更急更凶的黑围巾抽打（`wind` 默认 1.30） | `amount` `cycles` `phase` `wind` `direction` |
| `pip_sit_idle` | **Pip 专用**：坐姿呼吸、左右歪头、深咖虹膜转眼珠，眉毛随视线不对称好奇挑起并在眨眼时微顿，鳍肢轻摆、偶尔点脚趾 | `amount` `cycles` `phase` `gaze` `blink_at` |
| `pip_waddle_walk` | **Pip 专用**：wobbly 左右摇摆走路，双鳍反相扑扇、头反向稳定、虹膜领先转向、双眉随步频与领先脚弹性起伏；脚下由 `foot_lock:` 的 `walk_ik.py` 接管 | `amount` `phase` `step_period` `travel` `blink_at` |
| `pip_cheer` | **Pip 专用**：坐姿弹跳、双鳍举起、下喙张嘴啾啾、双眉高高上扬并眨眼 | `amount` `phase` `bounce_rate` `blink_at` |

`shot.yaml` 里演员的 `animation` 可写 `clip`、`params`，以及可选的 `start` / `end`（秒）把片段裁到镜头的一段。新增片段只需在 `CLIPS` 里加一个函数和默认参数。

### 锁脚步态（`shot.yaml` 的 `foot_lock:`）

`build_shot.py` 在烘焙完演员 clip 后，若 `shot.yaml` 含 `foot_lock:`，就调用 `scripts/walk_ik.py` 为每个 pose 求解真实步态：

1. **交替步态表**：每 `step_period` 秒换一步，每只脚占空比 `stance_frac`（含双支撑期）；支撑期脚踩在世界坐标固定点（零滑移），摆动期沿平滑弧线前迈、抬脚 `step_lift` 并翘脚尖 `toe_up_deg` 落地。
2. **骨盆起伏**：按「支撑脚到髋部的水平距离」求所需骨盆下沉量，自然形成落地压低、过时抬起的上下颠簸，全身腰/胸/头随步频反向配合。
3. **腿部求解与脚掌锁定**：旋转 `leg_*` 对准脚踝目标，用少量粘土式挤压拉伸精确对齐单骨腿长（`foot_*` 反向缩放补偿，棉拖鞋不变形），并把 `foot_*` 锁在水平朝向；全部烘成 CONSTANT 关键帧，无需 IK 约束或驱动器。

默认参数见 `scripts/walk_ik.py` 的 `DEFAULTS`、`films/2026-wobble-rant/shots/s010_spiral_swears/shot.yaml`（Wobble）与 `films/2026-pip-waddle/shots/s010_waddle/shot.yaml`（Pip）。

### 程序化 3D 字符（`shot.yaml` 的 `glyphs:`）

`build_shot.py` 在烘焙完演员后，若 `shot.yaml` 含 `glyphs:` 段，就调用 `scripts/glyphs.py` 生成 bold 字体转网格 + 粘土噪声的 3D 字符，并在每个 pose 上从角色 `head` 骨骼读取头部/嘴部世界坐标，烘焙三段轨迹：**嘴部弹出 → 绕头顶螺旋盘旋整一圈（wobble 抖动）→ 沿释放点螺旋外法线（`n_out`，与切向垂直，加少许轴向抬升）加速飞出画面**。`glyphs.emit_times` 会自动注入 `penguin_waddle_walk` 的 `rant_at`，让张嘴与吐字严格同步。可调项见 `scripts/glyphs.py` 的 `DEFAULTS` 和 `films/2026-wobble-rant/shots/s010_spiral_swears/shot.yaml`。

## 镜头与短片

`films/2026-pip-waddle/` 是 Pip 的三段动作演示（`s010_waddle` 锁脚 wobbly 走、`s020_sit` 坐姿待机、`s030_cheer` 开心啾啾）。

`films/2026-xmas-morning/` 是第一部测试短片：

- `film.yaml`：slug `2026-xmas-morning`、24 fps、look `stopmotion_tabletop`、镜头表（`s010_peek` 3.0 s 已实现，其余为计划）。
- `shots/s010_peek/shot.yaml`：布景 `set_tabletop_xmas`；相机 55 mm、从 `[0.42, -16.1, 4.72]` 缓推到 `[0.28, -14.55, 4.42]`，f/8 景深对焦前景蜗牛；两只袜子在后景左右（`x = ±4.05`），Terry 与 Pedro 在前景（`x = ∓1.95, y = −1.30`）做 `peek_curious`，袜子做 `prop_wiggle`；`poster_frame: 63`。

### 渲染命令

```bash
# 只组装并保存 build/shots/s010_peek/<quality>.blend（不渲染）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render none

# 渲染单帧静帧检查构图（animatic 画质 960×540 / 20 spp，约 2 秒）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render still --frame 63 --no-save

# 渲染 3 秒 animatic（72 帧 / 36 个唯一 pose，约 1 分钟）并导出到 exports/2026-xmas-morning/
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render animatic --export

# 渲染 1080p 海报帧（final 画质 1920×1080 / 160 spp，约 12 秒）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render poster

# 渲染整条 final 镜头（1080p / 160 spp）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_peek --render final --export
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

**飘雪 `snowfall:`**：在 `shot.yaml` 顶层写 `snowfall:`（`count`、`seed`、`area.x/y/z`、`wind`、`size`、`near_count`、`near_size`），`build_shot.py` 会调用 `scripts/snow_fx.py` 生成 `Snowfall` 集合，并按 `pose_frames` 逐 pose K 出 `CONSTANT` 定格关键帧；不写该段则镜头里没有飘雪。雪景布景用 `set: set_snow_scene`，配套 look 用 `look: snowy_breeze`。

## 当前测试镜头 `s010_peek`

- 时长 3.0 s（72 帧 @ 24 fps，36 个唯一 pose），animatic 960×540 / 20 spp，海报 1920×1080 / 160 spp。
- 画面：暖光炭色桌面上，黄绿格纹袜（左）与粉色袜（右）立在后方，Terry（左前）与 Pedro（右前）朝右前方抬头；相机缓慢推近。
- 动作：两只袜子轻微挤压摇摆后稳住；Terry 先抬头、眼柄前伸交替摆动，Pedro 晚约 0.09 s 跟上、摆幅更大；两只蜗牛各眨眼两次（Terry 约 1.1 s / 2.4 s，Pedro 约 0.9 s / 2.0 s）；全程带相机微颤与灯光闪烁。
- 产物：`exports/2026-xmas-morning/s010_peek_animatic.mp4`、`s010_peek_animatic_poster.png`、`s010_peek_poster.png`。

## 短片 `2026-wobble-rant`（Wobble 的螺旋脏话）

- `films/2026-wobble-rant/shots/s010_spiral_swears/shot.yaml`：5.0 s（120 帧 @ 24 fps，一拍二 60 个 pose），沿用 `stopmotion_tabletop` look，相机 55 mm 轻微推近。
- 动作：Wobble 以 `foot_lock` 锁脚步态从左侧一步步抬脚、迈步、落地走到右侧（支撑脚世界坐标固定、骨盆随步频起伏、腰胸头反向配合），同时 8 个粘土遮蔽符 `#@!%&*#!` 从嘴里依次弹出、绕头顶螺旋盘旋一圈后沿外法线飞出画面；步态与轨迹数学见该片 `story.md`。
- 产物：可编辑镜头 `shots/wobble-spiral-rant.blend`、`exports/2026-wobble-rant/s010_spiral_swears_animatic.mp4`、海报与 12 帧联系表 `s010_spiral_swears_sheet.png`。
- 重建：`../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_spiral_swears --render animatic --export`。

## 测试镜头 `2026-snowman-breeze` / `s010_breeze`（独立围巾随风飘动）

- `films/2026-snowman-breeze/shots/s010_breeze/shot.yaml`：4.0 s（96 帧 @ 24 fps，一拍二 48 个 pose），animatic 960×540 / 24 spp，海报帧 `poster_frame: 17`（阵风峰值）。
- 布景与 look：`set: set_snow_scene`（冰蓝背景 + 雪毯 + 6 个雪堆 + 4 棵积雪云杉）、`look: snowy_breeze`（曝光 -0.32，暖白主光 + 冷蓝天空补光 + 冰蓝轮廓光）、`snowfall:` 170 片六角星雪花（14 片近景 + 156 片中远景，风漂 `[3.0, 0.10, -0.55]` BU/s，seed 7）。
- 画面：戴红圣诞帽、围珊瑚格子呢围巾的雪人站在左侧雪地（位置 `[-1.25, 0.25, 0.0]`，微侧身 10°），右侧雪地上单独平铺 `prop_scarf`（同款格子呢，位置 `[2.35, -0.15, 0.012]`，旋转 -16°）；相机 55 mm 从 `[0.60, -11.90, 4.05]` 缓慢推近到 `[0.56, -11.25, 3.92]`，目标 `z` 从 1.86 到 1.84，给帽顶绒球留出余量；焦点落在雪人与围巾道具之间（f/7.1）。
- 动作：`snowman_breeze`（`wind=1.18`）驱动雪人身体 / 头 / 鼻子 / 弹珠眼、`hat` / `hat_pom` 与 `scarf_tail_01–05`、`scarf_end_01–04` 骨链；`scarf_wind`（`phase=0.10`）独立驱动右侧 `prop_scarf_rig`。两个阵风峰出现在约 t≈0.17 与 0.67（帧 17、65 附近）；阵风间歇（如帧 37）前长尾自然垂回胸前。
- 产物：`exports/2026-snowman-breeze/s010_breeze_animatic.mp4`、`s010_breeze_animatic_poster.png`、8 帧联系表 `s010_breeze_sheet.png`。
- 重建：`../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_breeze --render animatic --export`，再用 `python3 scripts/make_shot_sheets.py` 重新合成联系表（需先重建 `set_snow_scene`、`char_snowman`、`prop_scarf` 资产）。

## 双子 Demo `2026-snowman-twins` / `s010_twins`（可爱 Snowman + 暗黑 Shadow）

- `films/2026-snowman-twins/shots/s010_twins/shot.yaml`：4.0 s（96 帧 @ 24 fps，一拍二 48 个 pose），`set: set_snow_scene`、`look: snowy_breeze`、`snowfall:` 170 片、animatic 960×540 / 24 spp，海报帧 17。
- 画面：戴红圣诞帽、围珊瑚格子呢围巾的可爱版 Snowman 在左（`[-1.32, 0.22, 0.0]`，侧身 8°）走 `snowman_breeze`（`wind=0.82`：轻晃、帽尖绒球滞后、格子呢围巾被微风掀起）；暗黑分身 Shadow 在右（`[1.62, 0.22, 0.0]`，侧身 -8°）走 `snowman_shadow_fume`（`wind=1.35`，前倾跺脚 / 摇头 / 鼻子抽动 / 扣子眼乱颤 / 黑围巾猛抽）。55 mm 相机由 `[0.38, -11.90, 4.06]` 推近到 `[0.34, -11.25, 3.93]`，目标 `z` 从 1.93 到 1.91，焦点在两者之间。
- 产物：`exports/2026-snowman-twins/s010_twins_animatic.mp4`（4 s 定格 animatic）、`s010_twins_poster.png`（1920×1080 / 160 spp 高质量海报，同时复制为 `renders/snowman_twins_hero.png`）、`s010_twins_animatic_poster.png`、8 帧联系表 `s010_twins_sheet.png`。
- 重建：`build_assets.py -- char_snowman_dark`（及 `char_snowman`、`set_snow_scene`），`manifest.json` 中 `char_snowman_dark` 为 12 网格 / 14 对象 / 53,558 顶点。动画：`--shot s010_twins --render animatic --export`（约 1 分 35 秒），海报：`--shot s010_twins --render poster --quality final --frame 17`（约 25 秒）并复制到 `renders/snowman_twins_hero.png`，最后 `python3 scripts/make_shot_sheets.py` 合成两张联系表。

## 独立 Demo `2026-coda-piano`（Coda 弹钢琴《Coda's Lemon Waltz》）

- 物种更正：Coda 是**鱿鱼（squid）**，不是章鱼；10 条附肢 = 8 条腕 + 2 条触腕。生理结构调研与建模映射见 `docs/squid-anatomy.md`。
- 不走 `build_shot.py` 的资产链接流水线，而是专用的单脚本流水线（Coda 没有骨架，演奏靠形态键）：`scripts/build_squid_piano.py` 一步搭景、做动画、保存 `Squid_Piano.blend`、渲染与 VSE 编码；`scripts/coda_piano_score.py` 是画面与音轨共用的唯一时间源（62 个音符事件 + 各演奏腕形态键权重）；`scripts/make_piano_music.py` 离线合成钢琴音轨；`scripts/make_piano_sheet.py` 用成片帧合成 12 帧联系表。
- 规格：13.5 s（324 帧 @ 24 fps，一拍二 162 个 pose），1920×1080，Cycles 48 spp + OIDN（Khronos PBR Neutral，曝光 +0.42）；8 小节 G 大调 3/4 玩具钢琴华尔兹（120 bpm）+ 3 拍尾声；所有关键帧 CONSTANT 插值。
- 演员与布景：Coda 坐在 `CODA_POS = (0.28, 0.68, 0.50)`，四只演奏腕 08（低音）/ 01（和弦低音）/ 02（和弦高音）/ 03（旋律）用绝对姿态形态键（每键 `<key>_up` / `<key>_down`）按总谱落键，表演腕 04–07 与两条长触腕 09 / 10 用 `sway_out` / `sway_in` / `cheer` / `tuck` 挥摆（共 50 个形态键）；`Squid_Root` 全程不动（演奏手不离开琴键），身体 / 眼 / 高光 / 腮红作为一组绕根底座做每拍点头与每小节摇摆（鳍、衣领、漏斗、喙挂在 `Squid_Body` 下一起动），尾声整组上抬后仰「ta-da」；手捏樱桃红玩具立式钢琴（C4–B5，14 白键 + 10 黑键，CODA 名牌，节拍器，圆凳）；19 个漂浮粘土音符在画面左右留白列按乐句弹出；相机 50.5 mm 缓慢推近 + boil，五盏面光 flicker。
- 声画同步：`coda_piano_score.py` 的音符时间同时驱动琴键旋转、附肢形态键与音轨 MIDI 化合成（48 kHz 16-bit 立体声 WAV，13.5 s），编码时 WAV 从第 1 帧对齐。
- 产物：`Squid_Piano.blend`、`exports/2026-coda-piano/coda_piano_waltz.mp4`（H.264 + AAC 192 kbps）、`coda_piano_waltz.wav`、`coda_piano_poster.png`、`coda_piano_sheet.png`、`renders/coda_piano_poster.png`。
- 重建：只重建 `.blend` 约 5 秒；`--mode final` 一次渲染 + 编码约 21 分钟，也可 `--mode final --range 0:40 / 41:81 / 82:121 / 122:161` 分四段只渲帧（奇数帧渲染、偶数帧复制），再 `--mode encode` 只做 VSE 编码；海报 `--mode poster --pose 132` 约 15 秒。完整命令见 README「重新生成」。
