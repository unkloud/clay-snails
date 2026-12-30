# 动手做粘土动画：练习场 + AI 辅助

给 Terry & Pedro 做 **Pingu 式**定格粘土短片：无对白、固定机位、强剪影、一拍二节奏、简单欲求 + 反转 + 温暖结尾。
这份文档讲怎么用已经装好的「AI 辅助 + 练习场」做 3 秒到 30 秒的小片子。

## 已经装好的东西

| 东西 | 位置 | 说明 |
|---|---|---|
| Blender 5.2.6 LTS | `../blender/bin/blender`，且 `~/.local/bin/blender` 已软链到它 | 终端里直接敲 `blender` 就是 5.2 LTS |
| 空白练习镜头 | `stage_template.blend`（生成物，git-ignored） | 布景 + Terry/Pedro + 两只袜子 + 灯光相机就位，无预置动画，24 fps / 72 帧 / frame_step=2 |
| 生成脚本 | `scripts/build_stage.py` + `assets/stages/practice.yaml` | 改站位 / 相机 / 时长后重新生成模板 |
| 出片脚本 | `scripts/render_stage.py` | 按一拍二渲 PNG 帧 + VSE 压 MP4；`--quality final` 出 1080p |
| 动画 skill | `~/.config/opencode/skills/keyframe-coach/SKILL.md` | keyframe-coach（MIT，上游 Guilherme-M-Mateus/keyframe-coach），教 AI 12 原则 / blocking→polish / 自检；底部追加了本机适配说明 |
| Blender MCP | 官方便携版 add-on「MCP」1.0.3 + OpenCode server `blender` | AI 可实时读场景 / 执行 bpy / 截图；add-on 在 5.2 用户配置里已启用并开启自动启动 |
| 默认关键帧插值 | Blender 5.2 用户偏好 `Constant` | 手动 K 帧默认就是定格感；想平滑可到 Dope Sheet 选中按 T → Bezier |

> 5.2 用户偏好已打开 System → Network → Allow Online Access（MCP add-on 需要联网权限，只是本机 socket 权限门槛）。
> 模板链接 `build/assets/*.blend`，首次或重建资产后运行 `scripts/build_assets.py`；重新生成模板运行 `scripts/build_stage.py`。

## 玩法一：自己在 Blender 里 K 帧（练手）

```bash
cd /home/ew/projects/unkloud/ai_research/clay-snails
blender stage_template.blend
```

1. 打开后先看 Text Editor 里的 `START_HERE`（同一个脚本写的说明），时间线有 0s / 1s / 2s 标记。
2. **一拍二**：`frame_step = 2`，播放/方向键每次跳 2 帧；在奇数帧（1, 3, 5 … 71）摆姿势、按 `I` 插关键帧。新关键帧默认 Constant。
3. 对象怎么选：
   - 整只蜗牛：根空物体 `char_terry_Root` / `char_pedro_Root`（缩放 = 挤压拉伸）
   - 身体 / 眼柄 / 眨眼：骨架 `char_terry_rig` / `char_pedro_rig`，Ctrl+Tab 进 Pose Mode，选骨骼 R 旋转
     - `body_rear` / `body_mid` / `body_head` 身体三段（抬头、前倾、扭）
     - `stalk_L_1/2`、`stalk_R_1/2` 左右眼柄两段（跟随时比身体慢半拍 = follow-through）
     - `eye_L` / `eye_R` 眼球（缩放压扁 = 眨眼）
     - `shell` 壳（一般不动）
     - 轴向语义详见 `PRODUCTION.md`「骨骼旋转语义」
   - 袜子：`prop_stocking_plaid_Root` / `prop_stocking_pink_Root`，缩放做挤压 / 回弹
4. 预览：`Space` 播放（视口切 Solid / Material Preview 更快）；`F12` 渲当前帧（960×540 / 20 spp，约 2 秒）。
5. **另存**成自己的文件名（如 `shots/my-gag.blend`），不要覆盖 `stage_template.blend`。

出成片 MP4（在 `clay-snails/` 下）：

```bash
# 3 秒 animatic（36 个唯一 pose，约 1 分钟，CPU）
../blender/bin/blender -b --python-exit-code 1 -P scripts/render_stage.py -- --blend shots/my-gag.blend --name my-gag

# 1080p / 160 spp 最终版（明显更久，先确认 animatic 满意再渲）
../blender/bin/blender -b --python-exit-code 1 -P scripts/render_stage.py -- --blend shots/my-gag.blend --name my-gag --quality final
```

产物：`build/stage/<name>/<quality>/frames/frame_####.png` 与 `<name>_<quality>.mp4`。
注意：`render_stage.py` 默认假设动画 K 在奇数帧上（按一拍二复制奇数帧到偶数帧）；相机与灯光是静止的，没有 pipeline 里的相机微颤 / 灯光闪烁。

## 样例：The stocking twitched!（袜子动了！）

用这套流程做的 3 秒无对白小 gag，可作为第一个参考：

- **故事**：Terry 抬眼偷看自己的格纹袜 → Pedro 注意到 Terry → 格纹袜先下压蓄力，突然「啪」地弹起来 → Terry 吓得往后缩、瞪大眼，Pedro 慢半拍跟着弹起 → 两只蜗牛回过神，眨眼，转头对视，定格。
- **规格**：3.0 s / 72 帧 @24fps / 一拍二 36 个 pose / 固定机位 + 轻微 camera boil + 灯光 flicker / 960×540 20 spp animatic
- **文件**：
  - 生成脚本（参考写法：`KF` 关键姿势表 + 眼柄 / 眨眼 / 挤压拉伸 + `anim_lib` 烘焙）：`scripts/make_sample_gag.py`
  - 可打开继续编辑的镜头：`shots/first-gag.blend`
  - 成片：`exports/practice/first-gag_animatic.mp4`，海报帧 `first-gag_poster.png`，12 帧联系表 `first-gag_sheet.png`
- **重新生成 / 重渲**：

```bash
../blender/bin/blender -b --python-exit-code 1 -P scripts/make_sample_gag.py
../blender/bin/blender -b --python-exit-code 1 -P scripts/render_stage.py -- --blend shots/first-gag.blend --name first-gag
```

**试出来的 rig 小抄**（和 `PRODUCTION.md` 里「x 正 = 抬头」的字面意思相反，实际渲染验证）：
- `body_head x` **取负** = 眼柄竖起来、瞪大/警觉（取正会把眼柄压到壳后面，画面里看不见）
- `body_head z` 正 = 往左转（朝格纹袜 / Terry 那边），负 = 往右转（朝粉袜 / Pedro 那边）
- 眼柄 `stalk_* rx` 负 = 向左/后倒，正 = 向右/前倒；`ry` 正 = 向前伸；惊吓时左右眼柄做 V 字外张（L 负 / R 正）+ 略回收
- 眨眼：`eye_L/eye_R` 局部 Y 缩放压到 0.28；瞪大眼：Y 放到 1.16、X/Z 收到 0.94
- 挤压拉伸：整只蜗牛/袜子的根空物体非等比缩放 + 小位移；预备下压 → 过冲 → 回弹

## 玩法二：让 AI 帮你动画（OpenCode）

- **先试 headless**（最稳）：直接对 OpenCode 说，例如
  > 用 keyframe-coach 给 clay-snails/stage_template.blend 做一个 3 秒小片段：Terry 先眨眼，然后抬头看袜子，Pedro 慢半拍跟上。按一拍二，先出 animatic 给我看。

  AI 会读 `keyframe-coach` skill + `PRACTICE.md` / `PRODUCTION.md`，写 bpy 脚本（或复用 `clips.py` + `build_shot.py`），用 `blender -b` 跑并渲几帧自检。
- **实时联动**（可选）：用 GUI 打开 Blender（`blender` 或 `blender stage_template.blend`），MCP add-on 会自动在 `localhost:9876` 起服务；OpenCode 里的 `blender` MCP 工具可用：
  - `execute_blender_code`（在打开的 Blender 里跑 bpy）
  - `get_objects_summary` / `get_object_detail_summary`
  - `render_viewport_to_path` / `get_screenshot_of_window_as_image`（看图自检）
  - `search_api_docs` / `search_manual_docs`（内置 5.2 API + 手册全文，写脚本不用猜 API）
  如果 OpenCode 里 MCP 工具没出现，重启 OpenCode 会话即可（配置在 `~/.config/opencode/opencode.json` 的 `mcp.servers.blender`）。
- keyframe-coach 原本面向游戏角色（会问 Unity/Unreal/Godot 导出），拍短片时直接忽略 / 告诉它「不导出引擎，做 3 秒定格短片」。它的强项是：先计划帧数、blocking → breakdown → polish、最后渲染拼图看结果。它的 `scripts/audit.py` 主要查脚滑 / 地面穿插，对无腿蜗牛用处有限。

## 玩法三：流水线成片（可复现）

已有的脚本化流程更适合做「最终版 / 系列镜头」：在 `films/<film>/shots/<shot_id>/shot.yaml` 里写演员 + clip 参数，`build_shot.py` 自动做 on-twos 烘焙、相机 boil、灯光 flicker、并出 animatic / poster / final。详见 `PRODUCTION.md`。手动练习满意后，可以让 AI 把动作改写成 clip 参数，或直接用你的 `.blend`（加进 `films/` 时注意 `render_stage.py` 不会加 boil）。

## Pingu 式练习阶梯（建议顺序）

Pingu 好看的关键不是画得多细，而是：**没有对白也能读懂**、**一个动作接一个反应**、**停顿和节奏**、**夸张但克制**。先固定机位，不急着运镜。

| # | 练习 | 时长 | 要练什么 | 成功标准 |
|---|---|---|---|---|
| 1 | 眨眼 + 抬头 | 2 秒（24 帧 = 12 poses） | 一拍二节奏、预备与缓冲 | 不看镜头也知道蜗牛「注意到了」 |
| 2 | 袜子弹一下 | 2 秒 | Squash & Stretch、anticipation → 回弹、眼柄延迟 | 袜子像有重量、有弹性 |
| 3 | Terry 看 Pedro，Pedro 装作没看见 | 3 秒 | 视线引导、眼神交替、身体先动眼柄后到 | 有「他在偷看」的潜台词 |
| 4 | 30 秒无对白小 gag | 30 秒 | 欲求 + 障碍 + 反转 + 温暖结尾 | 小孩能说出发生了什么 |

**30 秒 gag 点子（可直接当作业）**

- 袜子里的礼物自己跳出来 → 两只蜗牛追 → 发现是 Terry 的尾巴勾到了蝴蝶结。
- 两只蜗牛都想先看自己的袜子 → 互相遮挡 → 最后一起看到礼物，各分一半。
- Pedro 假装不怕黑 → 灯一灭（灯闪烁）→ 躲到 Terry 壳后面 → 灯亮装作无事发生。

**镜头语言**：固定 55 mm 桌台机位（模板已摆好，别急着动）；一个镜头只放一个重点；动作给足停顿（停 2–4 拍再反应）；眼柄永远慢半拍、壳可以微微滞后，观众就觉得「活」；无对白，用身体和眼睛演；需要声音时用轻的脚步 / 挤压音效或简单音乐即可。

## 深入资料

- `PRODUCTION.md`：骨骼语义、clip 参数、`build_shot.py` 命令、如何新增镜头 / 资产
- `README.md`：模型造型、材质与重新生成命令
- `../blender/README.md`：本地 Blender 5.2 LTS、Blender Lab MCP 服务说明
- keyframe-coach 的 12 原则：`~/.config/opencode/skills/keyframe-coach/references/principles.md`
