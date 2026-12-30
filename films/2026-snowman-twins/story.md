# Snowman & Shadow（双子同框 Demo）

4 秒（24 fps，一拍二）雪地同框 Demo：正常可爱版 **Snowman** 与他的暗黑分身 **Shadow** 并排站在雪地里，验证两套造型与动作对比。

- **布景与 look**：`set: set_snow_scene`（冰蓝背景 + 雪毯高度场 + 6 个雪堆 + 4 棵带厚雪帽的手捏云杉）、`look: snowy_breeze`（曝光 -0.32，暖白主光 + 冷蓝天空补光 + 冰蓝轮廓光 + 柔和顶光）、`snowfall:` 170 片六角星雪花（seed 11，沿 +X 风漂 + 缓慢下落 + 自旋，按 pose 一拍二定格）。
- **角色站位**：可爱版 Snowman（`char_snowman`）在左，位置 `[-1.32, 0.22, 0.0]`，侧身 8°；暗黑版 Shadow（`char_snowman_dark`）在右，位置 `[1.62, 0.22, 0.0]`，侧身 -8°。55 mm 相机从 `[0.36, -11.05, 3.38]` 慢慢推近到 `[0.32, -10.45, 3.28]`，焦点落在两者之间，f/7.1。
- **可爱版 Snowman**：白色雪球身躯、沿用既有的半嵌黑曜石玻璃弹珠眼、亮橙胡萝卜鼻，外加独立建模的红色软塌圣诞帽（`Snowman_Hat*`）与暖珊瑚格子呢垂坠围巾（`Snowman_Scarf_*`，`Clay_Scarf_Plaid_Coral`）；动作 `snowman_breeze`（`wind=0.82`）：轻晃、歪头、鼻子点动、弹珠眼轻晃、帽尖与绒球滞后轻摆，格子呢围巾被微风轻轻掀起又垂回。
- **暗黑分身 Shadow**：同款雪球轮廓但换成灰烬灰身体、黑色垂坠围巾（围裹整体再松垮 0.185 BU 露出下巴和嘴）、向内下倾的黑色扣子眼 + 骨白 X 缝线、余烬橘胡萝卜鼻，以及一条独立的炭黑下撇厚弧线嘴（中间拱起、两嘴角下垂，正面与四分之三视角都清晰可见）；动作 `snowman_shadow_fume`（`wind=1.35`）：身体前倾、左右跺脚弹跳、低头左右摇晃、胡萝卜鼻快速抽动、扣子眼乱颤，黑围巾被更急的阵风抽得上下翻飞。
- **对比节奏**：4 秒内两个阵风峰（约 t≈0.17、0.67，帧 17、65 附近）同步吹动两条围巾：可爱版轻轻掀起，暗黑版凶猛抽打；阵风停歇时（如帧 37）两条围巾都垂回胸前，Shadow 的下撇嘴清楚可见。
- **产物**（`exports/2026-snowman-twins/`）：
  - `s010_twins_animatic.mp4`：4 秒 / 96 帧 / 48 个唯一 pose，960×540 / 24 spp；
  - `s010_twins_poster.png`：1920×1080 / 160 spp 高质量海报（帧 17，同时复制为 `renders/snowman_twins_hero.png`）；
  - `s010_twins_animatic_poster.png`：animatic 画质海报；
  - `s010_twins_sheet.png`：8 帧联系表（f001 / f013 / f037 / f049 / f061 / f073 / f085 等）。

重建：

```bash
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_assets.py -- set_snow_scene char_snowman char_snowman_dark
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_twins --render animatic --export
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_twins --render poster --quality final --frame 17
```
