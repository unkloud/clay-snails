# Snowman in the Snowy Breeze

4 秒（24 fps，一拍二）雪地测试镜头，验证**红圣诞帽 + 暖珊瑚格子呢垂坠围巾**与**简单雪景 + 飘雪**。

- **布景与 look**：`set: set_snow_scene`（冰蓝无缝背景 `Snow_Cyclorama` + 雪毯高度场 `Snow_Ground` + 6 个半埋雪堆 + 4 棵手捏积雪云杉）、`look: snowy_breeze`（曝光 -0.32；暖白主光 + 冷蓝天空补光 + 冰蓝轮廓光 + 柔和顶光）。
- **画面**：雪地左前方站着戴红色圣诞帽、围珊瑚格子呢围巾的雪人（位置 `[-1.25, 0.25, 0.0]`，微侧身 10°），右前方雪地上平铺同款格子呢独立围巾道具 `prop_scarf`（位置 `[2.35, -0.15, 0.012]`，旋转 -16°）；背景四棵带厚雪帽的云杉只在远景，树间留出淡蓝天空。55 mm 相机从 `[0.62, -10.40, 3.35]` 缓慢推近到 `[0.58, -9.80, 3.22]`，焦点落在雪人与围巾道具之间。
- **帽子与围巾**：红帽是三个独立网格 `Snowman_Hat`（带一道手捏软褶的梨形帽身）/ `Snowman_HatBrim`（白色卷边）/ `Snowman_HatPom`（白色绒球）；围巾仍是薄款超椭圆带截面的 4 块独立网格，前长尾贴胸垂到 `z≈0.36`、侧后尾垂到 `z≈0.53`。材质改为程序化暖珊瑚格子呢 `Clay_Scarf_Plaid_Coral`（`plaid_u` / `plaid_v` 属性驱动横竖格 + 26 肋斜纹羊毛质感）。骨架为前长尾 5 节 `scarf_tail_01–05` + 侧后尾 4 节 `scarf_end_01–04` + 帽子 `hat` / `hat_pom`（雪人整骨架 17 骨）。
- **雪人动作**（`snowman_breeze`，`wind=1.18`）：身体与头部随阵风轻摆，胡萝卜鼻左右轻点，两只沿用现有眼球的半嵌黑曜石弹珠眼轻微晃动，红帽与绒球滞后轻摆；格子呢围巾长尾在两个阵风峰（约 t≈0.17、0.67，帧 17、65 附近）被整体掀到近水平、逐节传波并横向甩动，风歇时受重力垂回胸前。
- **独立围巾**（`scarf_wind`，`phase=0.10`）：右侧 `prop_scarf` 由自己的 `prop_scarf_rig` 驱动，长尾与侧后尾被同一阵风周期性掀起、翻卷；说明围巾不依赖雪人身体也能单独表演。
- **飘雪**（`snowfall:`，`scripts/snow_fx.py`）：170 片六角星白色雪花（14 片近景 + 156 片中远景）在 `x∈[-9.5, 7.8]`、`y∈[-5.0, 4.4]`、`z∈[0.5, 5.9]` 的体积内沿 +X 风漂（3.0 BU/s）并缓缓下落，每个 pose 写位置 / 旋转关键帧并设 `CONSTANT`，与角色同步一拍二；水平循环边界在画面之外。
- **产物**：`exports/2026-snowman-breeze/s010_breeze_animatic.mp4`、海报 `s010_breeze_animatic_poster.png`（海报帧 17）、8 帧联系表 `s010_breeze_sheet.png`（animatic 画质 960×540 / 24 spp）。

重建：

```bash
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_assets.py -- set_snow_scene char_snowman prop_scarf
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_breeze --render animatic --export
```
