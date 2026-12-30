# Wobble's Spiral Rant（Wobble 的螺旋脏话）

无对白粘土定格小 gag，5 秒 / 24 fps / 一拍二（12 pose/s）。沿用 `stopmotion_tabletop` look。

## 故事

Wobble 踩着青柠绿棉拖鞋，从画面左侧**一步步**左右摇摆地走到右侧：每一脚都先离地翘起脚尖、向前迈出、脚掌放平踩实，支撑脚在地面上钉住不动，身体随落脚压低、过时抬起；骨盆、躯干、叉腰鳍肢、脑袋和呆毛层层错拍配合。他一边走一边下颚一开一合地骂骂咧咧，每骂一句，嘴里就「啵」地飞出一个 3D 粘土漫画遮蔽符（`# @ ! % & *`）。字符一边左右 wobble，一边绕着他的头顶盘旋整整一圈，然后沿螺旋在该点的外法线方向猛地射出画面；最后一颗飞走后，Wobble 继续走完最后几步。

## 步态（`scripts/walk_ik.py`）

- 步频 `step_period = 0.625 s`，每步前进 `0.45 BU`，占空比 `1.25` 步（约 62.5% 支撑 + 双支撑期），抬脚 `0.20 BU`、摆动期翘脚尖 `24°`、落地脚掌放平。
- 支撑脚踝锁在固定世界坐标（实测单段支撑最大漂移 ≤ 0.026 BU，踝高 0.246–0.265 BU，不穿地）；骨盆下沉量由支撑脚到髋部的水平距离求解，形成落地压低 / 过时抬起的自然起伏。
- 腿部是单骨，双脚同时着地时用少量粘土挤压拉伸补偿骨长，脚掌反向缩放让棉拖鞋保持原尺寸；所有结果烘成 CONSTANT 关键帧，可在 Blender 里直接编辑。
- 全身由 `penguin_waddle_walk` 按同一 `step_period` 驱动：骨盆扭向迈步侧，脊柱/胸腔反向稳定，头部滞后回正并在吐字时后仰，叉腰肘部与对侧脚交替外撑，小鱼、墨镜、呆毛、尾巴、眉毛做 follow-through。

## 轨迹数学（`scripts/glyphs.py`）

螺旋轴朝相机倾斜 `axis_tilt_deg = 38°`，使正面机位能看清头顶的整圈轨迹：

- `axis = (0, -sin t, cos t)`，`e1 = (1,0,0)`，`e2 = axis × e1 = (0, cos t, sin t)`
- 螺旋点：`P(u) = C + axis·(pitch·u) + R(u)·(cos θ·e1 + sin θ·e2)`，`θ = θ0 + 2πu`（u: 0→1 恰好一圈）
- 在释放点 `θ_r = θ0 + 2π`，切向 `T = normalize(axis·pitch/2π + r1·(-sin θ_r·e1 + cos θ_r·e2))`
- 外法线 `n_out = cos θ_r·e1 + sin θ_r·e2`，与切向严格垂直（`T·n_out = 0`）
- 飞出方向 `D = normalize(n_out + lift_axis·axis)`，加速飞出画面

头部中心与嘴部位置每个 pose 都从 `char_wobble_rig` 的 `head` 骨骼实时读取，因此螺旋随 Wobble 的边走边摇自然跟随。`shot.yaml` 的 `glyphs.emit_times` 同时驱动字符发射与 `penguin_waddle_walk` 的下颚张口。

## 产物

- 可编辑镜头：`shots/wobble-spiral-rant.blend`
- animatic：`exports/2026-wobble-rant/s010_spiral_swears_animatic.mp4`、海报 `s010_spiral_swears_animatic_poster.png`、12 帧联系表 `s010_spiral_swears_sheet.png`
- 重建：`../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_spiral_swears --render animatic --export`
