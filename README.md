# Terry & Pedro — 两只手捏粘土蜗牛的程序化建模

照着小朋友手捏的两只粘土蜗牛（照片未收录）做的 Blender 粘土模型与整套可复现脚本。
两只蜗牛的角色建模、材质、灯光、摄影棚和相机全部由 Python 生成，没有手工摆放的场景文件依赖。
仓库里还有给它们的**圣诞袜道具**（下面单独一章）：两种配色、真正中空能装礼物的手捏粘土袜。
以及一套**粘土定格短片生产流水线**（见 [PRODUCTION.md](PRODUCTION.md)）：可复用资产库、程序化绑定与动画片段、按镜头组装渲染，已产出 3 秒测试镜头 `s010_peek` 的 animatic 与海报。

![Terry 与 Pedro](renders/duo_hero.png)

## 两只蜗牛

### Terry

- 细长流线型奶油色身体，尾巴收尖并略微上翘。
- 赤陶色（terracotta）扁圆厚壳，**2.15 圈**刻入式螺旋；顶部外圈有手捏收口的小缺口。
- 两根眼柄一前一后、一低一高，黑炭色粘土眼球在壳的中段高度附近。

![Terry](renders/terry_hero.png)

![Terry 四视图](renders/terry_sheet.png)

### Pedro

- 更胖、更凹凸的手捏身体：圆鼓鼓的尾叶、微收的腰、起伏的脚底；奶油色略浅。
- 焦糖橙（caramel）近圆形壳，只有 **1.5 圈**粗壮螺旋，中央是明显的**深凹坑**。
- 两根眼柄更短更粗，向两侧张得更开；炭灰色眼球更大、更雾面。

![Pedro](renders/pedro_hero.png)

![Pedro 四视图](renders/pedro_sheet.png)

## 给 Terry 和 Pedro 的圣诞袜道具

照着照片里两双装饰过的圣诞袜做的粘土道具，一对两只、两种配色，是 Terry 和 Pedro 的圣诞礼物袋。

![两只圣诞袜](renders/stockings_hero.png)

### Terry 的袜子（黄绿 / 蓝格纹）

- 黄绿 + 中蓝 + 深蓝 + 奶油细线 + 橄榄绿缝线的**手捏格纹粘土**（程序化材质，格线带轻微歪斜和色斑）。
- 浅黄绿**粗罗纹卷边袖口**（26 道竖向罗纹、外鼓 + 卷唇），内壁为深青绿粘土。
- 脚踝：蓝星（中心嵌一颗金水钻）+ 粉紫蝴蝶；小腿：黄绿水钻排 + 金水钻排各 6 颗。
- 脚面：手捏笑脸、白色脚尖 / 脚跟折角贴片、脚底一排 6 颗金水钻。

### Pedro 的袜子（粉色）

- 灰粉（dusty pink）手捏粘土袜身，浅粉卷唇，内壁为暗玫瑰色粘土。
- 腿部和脚面各贴一个“脾气古怪的绿色送礼小精灵”低浮雕（红帽红袍白绒边、绿脸、皱眉、伸手指人），是原创造型，不照搬版权角色。
- 粉色扇贝形贝壳贴纸（白边 + 5 道放射肋）、黄绿水钻排 + 金水钻排各 6 颗、沿脚踝弯向脚面的 8 颗金水钻拖尾。
- 白色脚尖 / 脚跟折角贴片。

### 可以真的放礼物

袜体不是实心摆件，而是**顶部敞口、内部中空**的封闭厚壁壳：外表面 → 卷唇 → 内表面 → 内脚尖封口，整只用一张流形网格做出（没有布尔、没有贴图假内腔）。

![剖切图](renders/stockings_cutaway.png)

*剖切图：切掉黄绿格纹袜的前半，露出壁厚、一直通到脚尖的内腔，以及上下两只礼物盒的截面。*

每只袜子默认摆着上下叠放的两只圆角粘土礼物盒（十字缎带 + 蝴蝶结）：下半截放在嘴里的腿部，上半截露在袜口外。

| 检查项（脚本自动验证） | 结果（每只袜子） |
|---|---|
| 外壳网格 | 42,330 顶点 / 42,432 面；非流形边 0、开放边界边 0、欧拉数 2（封闭流形，唯一开口是袜口） |
| 壁厚 / 外形尺寸 | 壁厚 0.115（手捏噪声 ±0.011）；黄绿格纹 3.12 × 0.99 × 3.68，粉色 3.10 × 0.99 × 3.68 |
| 开口 | 0.77 × 0.58；从袜口上方垂直射入的光线直达内腔（z≈0.4–0.6，无遮挡） |
| 内腔 | 体积 1.876 单位³，深 3.46（袜口 z=3.58 → 内腔底 z=0.12），x 从 −0.48 一直到脚尖内腔 x=2.29，y ±0.38 |
| 礼物盒 | 下层 0.45 × 0.28 × 0.62 + 上层 0.30 × 0.23 × 0.56（粉色 0.44×0.27×0.60 / 0.29×0.22×0.55） |
| 不穿模 | 袜口以下的 1,542 个礼物网格顶点全部在内腔内、0 个在外；距内壁最小净距 0.054（黄绿格纹）/ 0.058（粉色） |

两只袜子和 Terry、Pedro 同框（黄绿格纹是 Terry 的，粉色是 Pedro 的）：

![Terry、Pedro 和他们的圣诞袜](renders/stockings_props.png)

四视图转面图（正面 / 四分之三 / 俯视看进袜口 / 脚尖正侧）：

![Terry 的圣诞袜四视图](renders/stockings_plaid_sheet.png)

![Pedro 的圣诞袜四视图](renders/stockings_pink_sheet.png)

## 仓库内容

| 路径 | 说明 |
|---|---|
| `scripts/clay_studio.py` | 共享建模库：粘土材质、放样身体、眼柄、眼球、螺旋壳、摄影棚、相机、灯光、渲染设置 |
| `scripts/build_scene.py` | Terry / Pedro 造型参数 + 构建、保存 `.blend`、渲染入口 |
| `scripts/export_game_assets.py` | 把 Blender 模型减面并烘焙成 Three.js 可用的紧凑网格（`dist/clay-snails-data.js`） |
| `scripts/make_sheets.py` | 把四视图渲染拼成带标签的转面图 |
| `scripts/stocking_studio.py` | 圣诞袜建模库：中空袜体、卷唇 / 罗纹袖口、格纹材质、前投影贴饰、水钻、小精灵 / 蝴蝶 / 笑脸 / 贝壳、礼物盒、镜像、剖切、自动验证 |
| `scripts/build_stockings.py` | 构建 / 渲染两色圣诞袜、双袜合影、与蜗牛同框、剖切图 |
| `scripts/make_stocking_sheets.py` | 把圣诞袜四视图拼成带标签的转面图 |
| `scripts/yaml_lite.py` | 无第三方依赖的 YAML 子集解析器（供 Blender 内置 Python 读取资产 / 镜头配置） |
| `scripts/rig_snails.py` | Terry / Pedro 通用蜗牛骨架与权重绑定 |
| `scripts/anim_lib.py` | 程序化姿态烘焙（on twos）、相机 boil、灯光 flicker |
| `scripts/build_assets.py` | 按 `assets/registry.yaml` 构建 5 个可复用资产库到 `build/assets/` |
| `scripts/build_shot.py` | 链接资产、组装并渲染镜头（still / animatic / final / poster） |
| `assets/` | 资产与外观配置：`registry.yaml`、角色 / 道具 / 布景、look 预设、`animations/clips.py` |
| `films/2026-xmas-morning/` | 首部短片《The Night Before Christmas》的 `film.yaml`、`story.md` 与 `s010_peek` 镜头 |
| `exports/2026-xmas-morning/` | 测试镜头 `s010_peek` 的 animatic mp4 与海报 |
| `PRODUCTION.md` | 短片流水线说明：目录约定、资产 / 绑定 / 动画 / 镜头命令与新增方法 |
| `renders/duo_hero.png` · `terry_hero.png` · `pedro_hero.png` | 蜗牛主视觉渲染 |
| `renders/terry_sheet.png` · `pedro_sheet.png` | 蜗牛四视图 |
| `renders/stockings_hero.png` · `stockings_props.png` · `stockings_cutaway.png` | 双袜合影、与 Terry & Pedro 同框、剖切证明 |
| `renders/stockings_plaid_hero.png` · `stockings_pink_hero.png` | 两只袜子各自的主视觉 |
| `renders/stockings_plaid_sheet.png` · `stockings_pink_sheet.png` | 两只袜子的四视图 |

`.blend` 文件、`build/`、四视图单张渲染和 `stockings_specs.json` 不提交，可由脚本重新生成。

## 造型做法

- **身体**：沿 X 轴采样 17 个截面，超椭圆放样；上部较圆、底部较平以稳稳落在桌面；再叠加沿法线的手捏噪声，脚底自动压平在地面。
- **壳**：极坐标封闭网格，正面 / 圆润侧缘 / 背面连续一体。螺旋槽用极坐标近似距离场刻入（槽深、槽宽、圈数、起始角、手捏缺口、中央凹坑都可调），正反两面都有螺旋。没有用布尔或贴图伪造，槽是真实几何。
- **眼柄**：Catmull-Rom 样条扫掠管，半径从根部 0.23 逐渐收到 0.10，截面带轻微不规则。
- **眼球**：UV 球加非球面团块与表面噪声，略有不同的三轴半径和随机朝向。
- **材质**：多层噪声混合的色斑 + 细颗粒，双层凹凸（手捏起伏 + 干粘土颗粒），高粗糙度、低高光、少量 sheen；Cycles + AgX。
- **灯光**：暖色大柔光主灯 + 冷色补光 + 暖轮廓光；暗炭色无缝背景，呼应原照片里的黑色桌面。

## 重新生成

需要 **Blender 4.x**（推荐 4.5 LTS，带 Cycles、OpenImageDenoise；有 CUDA 时自动用 GPU，否则回退 CPU）。`make_sheets.py` 需要 Pillow。

```bash
# 只重建并保存 .blend（Terry.blend / Pedro.blend / Terry_And_Pedro.blend）
blender -b -P scripts/build_scene.py -- terry --render none
blender -b -P scripts/build_scene.py -- pedro --render none
blender -b -P scripts/build_scene.py -- duo --render none

# 重建 + 渲染主视觉与全部视图（单只约 35 秒，合影约 16 秒）
blender -b -P scripts/build_scene.py -- terry --render all
blender -b -P scripts/build_scene.py -- pedro --render all
blender -b -P scripts/build_scene.py -- duo --render all
python3 scripts/make_sheets.py

# 先构建 .blend，再烘焙游戏用低模数据 -> dist/clay-snails-data.js
blender -b -P scripts/export_game_assets.py
# 也可指定输出路径
blender -b -P scripts/export_game_assets.py -- --out path/to/clay-snails-data.js
```

`build_scene.py` 选项：

- `--render none|hero|all`：`none` 只保存 `.blend`，`hero` 只渲染主视觉（默认），`all` 渲染主视觉 + 四视图。
- `--test`：半分辨率、低采样，输出 `renders/_test_*.png`，用于快速预览。
- `--no-save`：不保存 `.blend`，只渲染。

圣诞袜道具用另一个入口（自动验证不合格会以非零退出码中止）：

```bash
# 重建 + 渲染全部：两色主视觉与四视图单张、双袜合影、与蜗牛同框、剖切（约 1.5 分钟）
blender -b --python-exit-code 1 -P scripts/build_stockings.py -- all --render all
python3 scripts/make_stocking_sheets.py

# 只重建 / 渲染其中一项：plaid | pink | duo | props | cutaway
blender -b --python-exit-code 1 -P scripts/build_stockings.py -- duo --render hero
```

`build_stockings.py` 选项：目标 `plaid | pink | duo | props | cutaway | all`（默认 `plaid`），`--render none|hero|all`（默认 `hero`），`--test`，`--no-save`。`all` 会把剖切/空心/礼物贴合验证结果写到 `stockings_specs.json`。

## 对象结构（.blend 内）

每个角色集合以空物体为根（`Terry` / `Pedro` / `Terry_Root` / `Pedro_Root`），子物体：

- `*_Body` — 奶油色身体
- `*_Shell` — 赤陶 / 焦糖色螺旋壳
- `*_EyeStalk_L`（角色左侧，+Y）、`*_EyeStalk_R`（角色右侧，-Y）
- `*_EyeBall_L`、`*_EyeBall_R`

材质独立命名（`Clay_Body_*`、`Clay_Shell_*`、`Clay_Eyes_*`），修改色带 / 粗糙度 / 凹凸强度即可整体调色。

相机：`Cam_Hero`（保存时的活动相机）、`Cam_Front`、`Cam_ThreeQuarter`、`Cam_Side_HeadOn`、`Cam_Top`、`Cam_Back`。

### 圣诞袜（`.blend` 内）

- `Stocking_Plaid.blend` / `Stocking_Pink.blend`：集合 `Stocking_Plaid` / `Stocking_Pink` + `Gifts` + `Studio`；`Stockings_Duo.blend`、`Stockings_Props.blend`、`Stocking_Cutaway.blend` 中两只袜子同场（`Props` 还包含 `Terry`、`Pedro` 集合）。
- 每只袜子以空物体 `*_Root` 为根（所有部件都在根下，方便整体搬动），子物体：
  - `Stocking_*_Shell` — 中空袜体（材质槽：袜身 / 卷唇 / 袖口 / 内壁）
  - `Stocking_*_Patch_Toe`、`Stocking_*_Patch_Heel` — 白色脚尖 / 脚跟折角贴片
  - `Stocking_*_GemRowA_*`（黄绿）、`Stocking_*_GemRowB_*`（金）、`Stocking_*_GemRowFoot_*`（格纹脚底）、`Stocking_*_GemTrail_*`（粉色拖尾）— 多面水钻
  - 格纹：`Stocking_Plaid_Smiley_*`、`Stocking_Plaid_Star*`、`Stocking_Plaid_Butterfly_*`
  - 粉色：`Stocking_Pink_GrouchLeg_*`、`Stocking_Pink_GrouchFoot_*`、`Stocking_Pink_Shell_*`
  - `Stocking_*_Gift_Lower_*`、`Stocking_*_Gift_Upper_*`（`Gifts` 集合）— 每只礼物盒拆成 `_Box` / `_RibbonA` / `_RibbonB` / `_Bow*`
- 相机（单人场景）：`Cam_Hero`、`Cam_Front`、`Cam_ThreeQuarter`、`Cam_TopLookIn`、`Cam_Side_ToeOn`、`Cam_Back`，剖切场景另有 `Cam_Cutaway`。
- 合影 / 同框里粉袜沿 X 轴镜像（翻转顶点并翻面法线，脚尖朝左），礼物贴合检查也按镜像坐标复核。材质统一以 `Clay_Stocking_*`、`Gem_Stocking_*` 命名。

## 游戏用低模导出

`scripts/export_game_assets.py` 会打开生成的 `Terry.blend` / `Pedro.blend`，按部件减面并烘焙成 base64 打包的紧凑网格（每只约 6,100 顶点 / 12,200 三角面；壳 6,500、身体 3,200、眼柄各 750、眼球各 500 面），输出 `dist/clay-snails-data.js`，供 Three.js 端以粘土定格动画质感加载使用。

数据格式：每个 part 的 blob 依次为 `uint32 vertexCount`、`uint32 indexCount`、`float32 xyz` 顶点位置（Blender x,z,-y；脚底 y=0、XZ 居中）、`uint16` 三角面索引。
