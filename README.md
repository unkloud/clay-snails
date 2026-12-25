# Terry & Pedro — 两只手捏粘土蜗牛的程序化建模

照着小朋友手捏的两只粘土蜗牛（照片未收录）做的 Blender 粘土模型与整套可复现脚本。
两只蜗牛的角色建模、材质、灯光、摄影棚和相机全部由 Python 生成，没有手工摆放的场景文件依赖。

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

## 仓库内容

| 路径 | 说明 |
|---|---|
| `scripts/clay_studio.py` | 共享建模库：粘土材质、放样身体、眼柄、眼球、螺旋壳、摄影棚、相机、灯光、渲染设置 |
| `scripts/build_scene.py` | Terry / Pedro 造型参数 + 构建、保存 `.blend`、渲染入口 |
| `scripts/export_game_assets.py` | 把 Blender 模型减面并烘焙成 Three.js 可用的紧凑网格（`dist/clay-snails-data.js`） |
| `scripts/make_sheets.py` | 把四视图渲染拼成带标签的转面图 |
| `renders/duo_hero.png` · `terry_hero.png` · `pedro_hero.png` | 主视觉渲染 |
| `renders/terry_sheet.png` · `pedro_sheet.png` | 正 / 四分之三 / 正侧 / 顶视四视图 |

`.blend` 文件和四视图单张渲染不提交，可由脚本重新生成。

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

## 对象结构（.blend 内）

每个角色集合以空物体为根（`Terry` / `Pedro` / `Terry_Root` / `Pedro_Root`），子物体：

- `*_Body` — 奶油色身体
- `*_Shell` — 赤陶 / 焦糖色螺旋壳
- `*_EyeStalk_L`（角色左侧，+Y）、`*_EyeStalk_R`（角色右侧，-Y）
- `*_EyeBall_L`、`*_EyeBall_R`

材质独立命名（`Clay_Body_*`、`Clay_Shell_*`、`Clay_Eyes_*`），修改色带 / 粗糙度 / 凹凸强度即可整体调色。

相机：`Cam_Hero`（保存时的活动相机）、`Cam_Front`、`Cam_ThreeQuarter`、`Cam_Side_HeadOn`、`Cam_Top`、`Cam_Back`。

## 游戏用低模导出

`scripts/export_game_assets.py` 会打开生成的 `Terry.blend` / `Pedro.blend`，按部件减面并烘焙成 base64 打包的紧凑网格（每只约 6,100 顶点 / 12,200 三角面；壳 6,500、身体 3,200、眼柄各 750、眼球各 500 面），输出 `dist/clay-snails-data.js`，供 Three.js 端以粘土定格动画质感加载使用。

数据格式：每个 part 的 blob 依次为 `uint32 vertexCount`、`uint32 indexCount`、`float32 xyz` 顶点位置（Blender x,z,-y；脚底 y=0、XZ 居中）、`uint16` 三角面索引。
