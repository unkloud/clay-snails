# Terry、Pedro、Snanta、Wobble、Pip、Snowman、Shadow & Coda — 手捏粘土角色与蜗牛的程序化建模

照着小朋友手捏的粘土蜗牛（照片未收录）、作者提供的南极企鹅连体衣照片、作者手捏的小企鹅照片、作者手捏的**雪人**照片，以及作者手捏的黄色黏土章鱼照片做的 Blender 粘土角色与整套可复现脚本。
Terry、Pedro、戴圣诞帽的蜗牛 **Snanta**，喜剧角色——傻乎乎的手捏粘土企鹅 **Wobble**，照着手捏小企鹅照片做的圆滚滚可爱企鹅 **Pip**，戴着红色软塌圣诞帽、围着暖珊瑚色**格子呢**围巾、沿用半嵌黑曜石玻璃弹珠眼的 **Snowman（雪人）** 和他的暗黑分身 **Shadow**（灰色身躯、黑围巾、扣子眼、下撇嘴），以及照着黄色黏土章鱼照片重新设计的可爱版钢琴**鱿鱼** **Coda**（柠檬黄软陶；按鱿鱼结构重做为头 + 衣领 + 长锥形外套膜 + 成对肉鳍 + 腹侧漏斗 + 角质喙 + 色素细胞斑点，以及 **10 条附肢 = 8 腕 + 2 触腕**、391 个吸盘杯；详见 [docs/squid-anatomy.md](docs/squid-anatomy.md)）——的建模、材质、灯光、摄影棚和相机全部由 Python 生成，没有手工摆放的场景文件依赖。
Pip 还主演了一张独立的手捏黏土场景 **《Pip's Late-Night Level》**（`Pip_Arcade.blend` → `renders/pip_arcade.png`）：他坐在手捏拼布地毯上，双鳍捧着游戏手柄，专注地盯着对面荧光闪烁的老式电视机；镜头越过电视机顶部后方，蓝绿色荧光铺满 Pip 的脸，旁边是一台插着《MOON HOPPER》卡带的复古游戏机。
Coda 还主演了一支完全由脚本生成的 **13.5 秒定格音乐短片《Coda's Lemon Waltz》**（`Squid_Piano.blend` → `exports/2026-coda-piano/coda_piano_waltz.mp4`，带原创合成钢琴音轨）：柠檬黄鱿鱼用四条腕在一架手捏樱桃红玩具立式钢琴上弹出 8 小节 G 大调华尔兹，另外四条腕与两条长触腕随拍摇摆，节拍器打拍、粘土音符漂浮，结尾高举触腕「ta-da」并轻点一个高音 B5 `ding`。
仓库里还有给雪人的**可随风飘动的独立格子呢围巾道具 `prop_scarf`**（暖珊瑚色格子呢、薄款垂坠，可在雪地单摆，也可戴在雪人脖子上，带自己的 10 骨风摆骨架）、一座简单的**手捏雪景布景 `set_snow_scene`**（雪地、雪堆、积雪云杉与程序化飘雪），以及给蜗牛们的**圣诞袜道具**（下面单独一章）：两种配色、真正中空能装礼物的手捏粘土袜。
以及一套**粘土定格短片生产流水线**（见 [PRODUCTION.md](PRODUCTION.md)）：可复用资产库、程序化绑定与动画片段、按镜头组装渲染，已产出 3 秒测试镜头 `s010_peek` 的 animatic 与海报。
想自己练手或让 AI 帮忙做 Pingu 式小短片：看 [PRACTICE.md](PRACTICE.md)（空白练习舞台 `stage_template.blend` + keyframe-coach skill + Blender MCP 的开箱用法）。

## 模型总览

| 类别 | 数量 | 内容 |
|---|---|---|
| 独立角色模型 | **8** | Terry、Pedro、Snanta、Wobble、Pip、Snowman、Shadow（`SnowmanDark.blend`）、Coda（`Squid.blend`，鱿鱼） |
| 独立道具模型 | **4** | 围巾 `Scarf.blend`、墨镜 `Sunglasses.blend`、圣诞袜 `Stocking_Plaid.blend` / `Stocking_Pink.blend` |
| 顶层 `.blend` 交付文件 | **19** | 8 个角色 + 4 个道具 + 3 个圣诞袜组合 / 剖切场景（`Stockings_Duo` / `Stockings_Props` / `Stocking_Cutaway`）+ `Terry_And_Pedro.blend` 合影 + `stage_template.blend` 练习舞台 + `Squid_Piano.blend` 钢琴演奏 Demo 场景 + `Pip_Arcade.blend` 独立场景 |
| 可复用资产 `build/assets/*.blend` | **13** | 7 个角色（`char_terry` / `pedro` / `snanta` / `wobble` / `pip` / `snowman` / `snowman_dark`）+ 4 个道具（`prop_scarf` / `sunglasses` / `stocking_plaid` / `stocking_pink`）+ 2 个布景（`set_tabletop_xmas` / `set_snow_scene`） |
| **全部 `.blend` 模型**（不含 `.blend1` 备份） | **39** | 顶层 19 + `shots/` 练习镜头 2 + `build/assets/` 13 + `build/shots/` 镜头 5（`s010_breeze` / `s010_spiral_swears` / `s010_twins` 的 animatic 与 final / `s010_waddle`） |
| 脚本 | **43** | `scripts/*.py`：建模、绑定、动画、音乐合成、镜头、渲染、导出与拼图 |
| 带音轨 Demo 短片 | **1** | 《Coda's Lemon Waltz》（`exports/2026-coda-piano/coda_piano_waltz.mp4`，13.5 s，1920×1080，24 fps 一拍二，H.264 + AAC 48 kHz 立体声） |
| 独立场景静帧 | **1** | 《Pip's Late-Night Level》（`renders/pip_arcade.png`，1920×1080，Cycles 224 spp + OIDN + Bloom） |

> **版权与使用 / Copyright & Usage**：本项目全部原创内容（包括 Snanta、Terry、Pedro、Wobble、Pip、Snowman、Shadow、Coda 的角色、名称、模型、脚本、渲染图与动画）的知识产权均归作者 **ew (Longmarch)** 所有；**未经作者事先书面许可，不得用于任何商业目的**。详见 [COPYRIGHT.md](COPYRIGHT.md)。`Snanta.blend`、`Wobble.blend`、`Pip.blend`、`Snowman.blend`、`SnowmanDark.blend`、`Squid.blend`、`Squid_Piano.blend`、`Pip_Arcade.blend`、`Scarf.blend` 与 `build/assets/` 中每个构建出的资产 `.blend` 都内嵌了 `COPYRIGHT` 文本块与自定义属性。

![Terry 与 Pedro](renders/duo_hero.png)

## 三只蜗牛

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

### Snanta（新角色 · 独立模型 `Snanta.blend`）

照着作者提供的 Snanta 手捏粘土照片做的第三个原创角色：一只戴着**歪向一侧的圣诞帽**的蜗牛，可作为独立模型使用，也已登记为可复用资产 `char_snanta`（带骨架，可直接进镜头）。

![Snanta](renders/snanta_hero.png)

- **身体**：低矮的长胶囊形奶油色粘土块，没有单独脖子；头尾圆润，表面有明显手捏起伏。
- **壳**：厚实的肉桂棕色圆盘（侧面近圆、正面略厚），**1.85 圈**粗绳状凸起螺旋 + 深窄刻槽，正反两面都有真实几何螺旋（不是贴图）。
- **眼柄**：两根粗奶油色眼柄从头顶两侧向外、向前扇形伸出，末端是炭黑色粘土眼球；从正面看像两撇小胡子。
- **圣诞帽**：坐在壳顶偏前；梨形红色帽身 + 粗卷白色帽檐 + 大号白色绒球。帽尖向角色左侧（`+Y`）大幅弯折成钩状——正面看是标志性的歪帽轮廓，侧面看是直立的软帽。
- **材质**：奶油白 `Clay_Body_Snanta_Cream`、肉桂棕 `Clay_Shell_Snanta_Cinnamon`、炭黑 `Clay_Eyes_Snanta_Charcoal`、圣诞红 `Clay_Hat_Snanta_SantaRed`、雪白帽檐/绒球 `Clay_Hat_Snanta_SnowWhite`。

![Snanta 四视图](renders/snanta_sheet.png)

## Wobble（喜剧企鹅 · 独立模型 `Wobble.blend`）

照着作者提供的企鹅连体衣照片做的粘土动画版：保留了黑色毛绒连体衣、白衬衫前那条黑领带、白脸、亮绿色棉拖鞋，以及照片里双手叉腰的经典姿势；嘴巴改成按真实企鹅比例设计的亮橙黄色短喙（上喙带钩 + 更亮的黄橙下喙），加上歪嘴坏笑、卷出喙尖的珊瑚色舌头和卡在嘴角的小鱼；手臂只保留两只纯黑鳍肢，没有手、手套或手指。整体是“傻乎乎但油嘴滑舌”的喜剧企鹅。可作为独立模型使用，也已登记为可复用资产 `char_wobble`（带 25 根骨骼的企鹅骨架 + 专用动画片段 `penguin_akimbo`）。

![Wobble](renders/wobble_hero.png)

- **身体**：梨形炭黑色粘土身体（大肚腩 + 明显收腰 + 大脑袋）；正面是两块鼓鼓的白色衬衫 / 肚皮贴片，在正中相接。**中间那条黑线就是他的领带**：它不是黑色缝隙，也不是单独的物体，而是直接长在 `Wobble_Body` 网格上的加厚领带浮雕（第 2 个材质槽）——从喙下方一直垂到裆部，上端有藏在喙 / 脸罩后的厚结头，带身越往下越宽并略微歪向画面右侧，末端收成圆润的尖角；正面鼓起、边缘有真实的圆角厚度，在胸口和裆部能看到它压在衬衫上的侧壁和阴影。
- **脸**：干净的白色爱心形脸罩，**没有黑色眼罩块**。两只眼睛一大一小：左眼大而圆、眼神飘忽，右眼小一号、带厚厚半垂的黑眼皮；两条黑色粘土眉毛一高一低，头顶三撮乱翘的呆毛。纯手捏的“不太聪明但很自信”表情。
- **墨镜（独立道具）**：粗黑粘土威法者（wayfarer）镜框 + 墨蓝色亮面镜片 + 两条绕到脑后的镜腿。它是和身体分开的独立道具 `prop_sunglasses`，在 Wobble 身上由单独的 `glasses` 骨骼带着（`Wobble_Sunglasses_*` 网格）；戴上时压在喙顶、略歪一点，摘掉就能看到完整的大小眼。单独的道具版见下面「墨镜道具」一章。
- **企鹅嘴（油嘴滑舌）**：不是鹈鹕喉囊，而是按真实企鹅比例做的亮橙黄色短喙——上喙是饱和的亮橙黄、结实侧扁、微微向下勾成钩，下面是一截更亮的黄橙色下喙；两片喙都是带手捏色斑和细颗粒的暖色粘土，没有黑色上喙。嘴默认半张并歪成坏笑：下颚绕铰链张开 8.5°、再侧倾 4°，露出暗酒红色口腔和一条卷到喙尖外面、往上翘的珊瑚色舌头；嘴角（角色右侧）还卡着一条只露出脑袋和叉尾的小青鱼（可单独隐藏）。下颚有独立 `jaw` 骨，`penguin_akimbo` 里会像油嘴滑舌的推销员一样碎嘴开合。
- **鳍肢和脚（只有 flipper，没有手；肩膀与身体无缝融合）**：每侧只有一只连续的纯黑粘土鳍肢——从肩膀向外顶出肘部，再收回来按在腰侧，末端收成扁平、圆润、略尖的鳍尖（像真实企鹅的桨状鳍），没有任何手掌、手套、手指或拇指网格，也没有对应的手骨。**鳍肢根部和躯干不再是插接的两块**：身体和两只鳍肢先用肩部软垫块桥接，再经体素重网格融合成一整张连续的黑色粘土皮，静止时肩头完全顺滑、没有任何缝；肩膀转动时由肩部混合权重把皮肤顺滑地拉过去，也不会裂开。下面是两根短短的白腿和两只比例夸张的亮绿色棉拖鞋：青柠绿绒面粘土鞋身 + 深苔绿鞋底 + 卷边鞋口，保留原来的颜色和粘土质感；鞋面透气孔和鞋带等多余小饰物已经全部清理掉，只留下圆润饱满的拖鞋本体，两只鞋大小和朝向仍略不对称。
- **尾巴**：屁股后面一撮三瓣黑色小尾羽。
- **材质**：炭黑 `Clay_Body_Wobble_Charcoal`、雪白 `Clay_Belly_Wobble_Snow`、亮橙黄上喙 `Clay_Beak_Wobble_Orange`、亮黄橙下喙 `Clay_Beak_Wobble_Yellow`、暗红口腔 `Clay_Mouth_Wobble_Maroon`、珊瑚色舌头 `Clay_Tongue_Wobble_Coral`、蛋壳白眼白 `Clay_Eyes_Wobble_Eggshell`、浓缩咖啡瞳孔 `Clay_Pupils_Wobble_Espresso`、青绿小鱼 `Clay_Fish_Wobble_Teal` + 珊瑚尾鳍 `Clay_Fish_Wobble_Coral`、青柠绿棉拖鞋 `Clay_Clogs_Wobble_Lime` + 苔绿鞋底 `Clay_Clogs_Wobble_Moss`、墨镜框 `Clay_Sunglasses_Wobble_Frame` + 亮面镜片 `Clay_Sunglasses_Wobble_Lens`、缎面斜纹领带 `Clay_Tie_Wobble_Satin`。
- **资产**：`build/assets/char_wobble.blend`，集合 `char_wobble`、根空物体 `char_wobble_Root`、骨架 `char_wobble_rig`。45 个网格 / 126,232 顶点，包围盒约 2.62 × 2.36 × 3.40 BU（1 BU = 10 cm），鞋底落在 z = 0。骨骼列表与旋转语义见 [PRODUCTION.md](PRODUCTION.md)。

![Wobble 四视图](renders/wobble_sheet.png)

摘掉墨镜后的白脸和大小眼（`--render all` 会自动多渲这张）：

![Wobble 摘掉墨镜](renders/wobble_no_shades.png)

## Pip（圆滚滚的小粘土企鹅 · 独立模型 `Pip.blend`）

照着作者提供的手捏小企鹅照片做的可爱版，沿用同一套炭黑 / 雪白 / 橘橙手捏粘土材质与灯光，可作为独立模型使用，也已登记为可复用资产 `char_pip`（24 骨骨架 + 坐姿 / 站姿 / 走路 / 表情片段）。

![Pip 主视觉（坐姿）](renders/pip_hero.png)

- **造型**：头和圆鼓鼓的肚子连成一整块炭黑粘土（没有细脖子），正面是贴合身体曲面的雪白爱心形脸罩和大肚皮厚贴片；两侧两只细长黑色桨状鳍肢向下垂，屁股后一小撮三瓣尾羽；橙黄色短钝喙向前下方伸出，末端圆润。鳍肢和尾巴都与身体**体素融合成一整张连续粘土皮**，肩部与尾根配软过渡垫和细桶平滑权重，没有插接缝或断裂。
- **眼睛与眉毛（按需求改造）**：不再是照片里的黑点，而是真正分开的蛋壳白粘土**眼白** + 压在眼白前的大号**深浓缩咖啡色虹膜** + 一小一大两颗白色高光点，外缘有极细的炭黑粘土眼皮卷边；`eye_*` / `iris_*` / `lid_*` / `brow_*` 各自独立骨骼。眉毛常驻在白脸上，用略浅的石板灰粘土捏成柔和上拱的活泼眉形（不会像生气的倒八字），并**随表情与动作实时变化**：坐姿待机随视线一高一低地好奇挑眉、眨眼时微微一顿，走路时随左右摇摆和每一步弹性起伏，开心双眉上扬、惊讶高挑、害羞/困倦怠眉、较真时压低皱起。
- **脚（独立建模，支持坐姿 / 站姿 / wobbly 走路）**：两只橘橙色三趾蹼脚是**独立网格**（`Pip_Foot_L/R`）：脚掌中段饱满、厚度向趾缘与脚跟圆润收薄，前缘是三个柔和的趾瓣与两道手捏趾沟，像真正企鹅的蹼而不是被截断的厚块；各自绑定 `leg_L → foot_L` / `leg_R → foot_R`。长橙色腿根藏进身体内部，无论坐姿还是迈步都不会露缝：
  - **站姿**：骨架 rest 姿态，双脚平踩 `z = 0`，肚子离地约 0.14 BU。
  - **坐姿**（独立 `.blend` 的默认展示姿态，也是照片里的姿势）：`rig_pip.apply_pose(arm, 'sit')` 降低骨盆并把双脚向前送出、脚尖上翘约 45°，两只大脚掌稳稳压在肚皮前方、脚跟贴地。
  - **wobbly 走路**：`pip_waddle_walk` + `shot.yaml` 的 `foot_lock:`（见 `films/2026-pip-waddle/`）由 `walk_ik.py` 解算锁脚、抬脚、摆腿与骨盆起伏，边走边左右摇摆、双鳍反相扑扇、眼珠先转向。
- **身体连接自然**：躯干、两只鳍肢和肩部软垫经 **0.017 BU 体素重网格融合成一整张连续黑色粘土皮**（和 Wobble 相同做法），肩部用 0.002 步长细桶混合权重 + Preserve Volume，抬鳍/摇摆时不会裂开或出现插接感；白脸罩、白肚皮是贴合前表面的封闭厚粘土贴片，腿根埋入体内，喙根埋入脸罩。
- **表情姿态**：`rig_pip.apply_pose(arm, name)` 提供 `stand` / `sit` / `waddle_mid` / `happy` / `shy` / `surprised` / `sleepy` / `curious`（单眉高挑）/ `determined`（压眉较真）；所有姿态的眉毛都有独立的抬压与倾角。动画片段 `pip_sit_idle` / `pip_waddle_walk` / `pip_cheer` 通过 `rig_pip.set_brow_offsets()` 按 pose K 帧，眉毛随视线、步频、跳跃与眨眼一起动。
- **材质**：炭黑 `Clay_Body_Pip_Charcoal`、雪白 `Clay_Belly_Pip_Snow`、橘橙脚 `Clay_Feet_Pip_Tangerine`、亮橙喙 `Clay_Beak_Pip_Orange` / `Clay_Beak_Pip_Apricot`、暗红口腔 `Clay_Mouth_Pip_Maroon`、蛋壳白眼白 `Clay_Eyes_Pip_Eggshell`、深咖虹膜 `Clay_Iris_Pip_Espresso`、白色高光 `Clay_Glints_Pip_White`、石板灰眉毛 `Clay_Brows_Pip_Slate`。
- **资产**：`build/assets/char_pip.blend`，集合 `char_pip`、根空物体 `char_pip_Root`、骨架 `char_pip_rig`（24 骨）。22 个网格 / 107,422 顶点，rest 包围盒约 2.12 × 2.00 × 2.52 BU（1 BU = 10 cm），脚底落在 `z = 0`。

![Pip 四视图](renders/pip_sheet.png)

![Pip 姿态：站姿 / wobbly 走 / 开心 / 害羞](renders/pip_poses_sheet.png)

![Pip 表情与眉毛动作：好奇 / 惊讶 / 困倦 / 较真](renders/pip_expressions_sheet.png)

## 独立场景：Pip 的深夜关卡《Pip's Late-Night Level》（`Pip_Arcade.blend`）

![Pip 的深夜关卡](renders/pip_arcade.png)

一张完全由脚本搭建的手捏黏土小场景：Pip 坐在手编地毯上，双鳍捧着一只奶油色复古手柄专注打游戏。摄像机藏在老式电视机的顶部后方，越过电视的木纹柜顶看向 Pip——对面屏幕的蓝绿色荧光（主光）与淡紫 / 暖橙两路屏幕溢光铺在他脸上和手柄上，电视机自身只露出带散热格栅、`LUMO` 铭牌和兔耳天线的背壳。

- **构图**：40 mm 相机位于电视机右后上方（`(4.40, 9.60, 5.90)` 看向 `(-0.10, -1.80, 1.95)`，f/5.6 景深）。电视占据左下前景，Pip 在画面中右，游戏机在右下；后景是拱形夜窗、小串灯、窗帘、搁板上的仙人掌 / 熔岩灯 / 旧书与手印星星墙纸。
- **Pip**：复用 `build/assets/char_pip.blend` 的 24 骨角色；坐姿上叠加前倾（spine 6° / chest 4° / head 4°）、压低的专注眉与半垂眼睑，双鳍向内合拢夹住手柄（上臂 `-58°, ±25°`，下臂 `-8°, ±5°`），眼睑 15° 微眯、视线锁定屏幕。
- **手柄**：奶油骨色圆角手柄 + 深色十字键、珊瑚 A / 芥末黄 B 按键、Start / Select 小胶囊键、绿色 LED；原点挂在 Pip 根节点下，绕 X 轴抬起 24° 朝向镜头，线缆从顶部防折套引出，在拼布地毯和游戏机前绕出一个松圈后插入 1P 手柄口。
- **复古游戏机 `ORBIT`**：奶油色机身 + 青蓝面板 + 胡桃木底座，正面两个黄铜圈手柄口、电源 LED 和 `ORBIT` 字牌；顶面有珊瑚电源键、芥末黄重置键、卡槽与斜插的《MOON HOPPER》卡带（落日圆标 + 8-BIT SPACE JUMP 小字）。全部以空物体 `Console_Root` 为父级，整体可移动。
- **老式电视 `LUMO`**：胡桃木纹手捏柜体 + 梯形收分的深褐 CRT 后壳；背面有双列散热槽、边框压条、黄铜螺丝、`LUMO / COLOR 12 · SOLID STATE` 奶油铭牌、电源插座与向下垂落的电源线；顶部是兔耳天线、遥控器和木纹顶盖。正面也建了木框、发光屏幕（`Screen_Phosphor` 材质）、三颗旋钮和扬声器槽供其他机位使用；镜头只看到背面。
- **房间与氛围**：126 块手捏地板木条、深青壁纸 + 手印金色 / 青色星星与圆点、护墙板与奶油色腰线；拱形夜窗（深蓝渐变夜空 + 月牙 + 8 颗小星 + 11 个暖光小灯泡绕拱）；灰粉窗帘与黄铜窗帘杆；胡桃木搁板、三本旧书、陶盆仙人掌与自发光熔岩灯；12 圈手编地毯 + 中心圆垫（靛蓝 / 米白 / 铁锈 / 芥末黄 / 青绿 / 紫李循环）。
- **灯光**：8 盏灯——电视荧光青蓝主光（1050 W）+ 淡紫辅光（430 W）+ 暖橙屏幕溢光（210 W）+ 电视背面冷色反弹（点光 65 W）+ 暖色轮廓光（650 W）+ 月光窗冷色背光（180 W）+ 极弱房间补光（14 W）+ 熔岩灯暖光（26 W）；`FX_Haze` 体积散射密度 0.011，`AgX - Medium High Contrast`，曝光 +0.10。
- **合成与规模**：Blender 5.x 合成器节点组 `PipArcade_Comp` 加一层柔和 Bloom（Threshold 0.85 / Strength 0.26 / Size 0.58），让串灯、熔岩灯和荧光带一点晕光。场景共 **465 个对象**（433 mesh、8 curve、8 font、6 empty、8 light、1 armature、1 camera）、约 13.9 万新增网格顶点，10 个集合：`Room` / `Rug` / `char_pip` / `TV_Set` / `Console` / `Controller` / `Cables` / `Lighting` / `Camera` / `FX`；`COPYRIGHT` 文本块与自定义属性已写入场景、对象和材质，字体已打包。
- **源文件与重建**：`Pip_Arcade.blend`、`renders/pip_arcade.png`、`scripts/build_pip_arcade.py`；重建约 1 秒，1920×1080 / 224 spp 最终渲染约 35 秒（RTX 4060 Ti，Cycles + OIDN）。

```bash
# 只重建并保存 Pip_Arcade.blend（约 1 秒）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_pip_arcade.py
# 快速预览 960×540 -> build/pip_arcade/preview.png
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_pip_arcade.py -- --mode preview
# 1920×1080 / 224 spp 最终渲染 -> renders/pip_arcade.png
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_pip_arcade.py -- --mode final --samples 224
```

## 雪人 Snowman（独立模型 `Snowman.blend`）

照着作者提供的手捏粘土雪人照片做的第六个角色：两颗手揉雪球（圆脑袋坐在敦实雪球身体上）、亮橙色胡萝卜鼻、沿用上一版可爱版**既有的半嵌黑曜石玻璃弹珠（marble）眼球**，外加**分别建模**的红色软塌圣诞帽（`Snowman_Hat*`：帽身 / 卷边帽檐 / 绒球）和一条暖珊瑚色**格子呢**薄款垂坠围巾（`Snowman_Scarf_*`）。可作为独立模型使用，也已登记为可复用资产 `char_snowman`（17 骨骨架 + 专用 `snowman_breeze` 风摆片段）。

![雪人 Snowman](renders/snowman_hero.png)

- **身体与头**：`Snowman_Body` 是半径 `0.92 × 0.86 × 0.86` 的雪球（中心 `z=0.82`），底部用 softplus 软压平、自然落在 `z=0`；`Snowman_Head` 是 `0.68 × 0.66 × 0.64` 的圆雪球（中心 `(0, -0.05, 1.98)`）。两颗雪球都叠了低频手揉不规则鼓包 + 少量高斯“拇指按痕”（身体 5 处、头 3 处）+ 表面噪声，保持参考照片那种不太圆、带手温的白粘土质感。
- **胡萝卜鼻**：`Snowman_Nose` 沿 8 个截面控制点的弧线扫掠椭圆截面，根部宽约 `0.356`，从脸前伸出约 `0.60` BU，缓缓向下收成圆润小尖；`Clay_Nose_Snowman_Carrot` 亮橙粘土，绑 `nose` 骨可左右点动。
- **弹珠眼（参照既有眼球，原样沿用）**：`Snowman_Eye_L/R` 直接复用上一版可爱雪人的两颗压扁椭圆黑曜石玻璃弹珠（横向半径 `0.148`、竖向 `0.130`、沿脸部法线厚 `0.090` BU；几何、位置、材质与绑定均未改动）。球心向雪球表面内压 `0.037` BU，**一半多埋进雪里**，只露出约 `0.053` BU 高的低圆顶，边缘自然陷进雪面、不鼓出。局部坐标系 +X 横向、+Y 向上、+Z 沿脸部法线，分别向外上方歪 7°（显得亲切），绑 `eye_L` / `eye_R` 骨，可绕法线做很小的晃动。材质 `Marble_Snowman_Eye_Obsidian` 是带清漆层的高光黑玻璃 / 黑曜石：深黑底 + 稀疏银灰烟纹（宽噪声 + 细噪声 + 窄亮色带），粗糙度 0.12、Coat 0.55，棚灯打上自然高光点；**没有镜框、没有缝线、没有交叉线**。
- **红色圣诞帽（独立网格；`Snowman_Hat*` 三个对象）**：
  - `Snowman_Hat`：梨形红色软帽身沿 8 点弯曲脊线扫掠椭圆截面（`n_per_seg=18`、64 边），底端收进帽檐，帽檐上方先鼓到约 `0.49 BU`，随后向上、向角色右后方（`-X / +Y`）弯折下垂；脊线上带一个手捏软褶（`t≈0.34` 处径向收 9.5%），表面再叠手捏起伏噪声。材质 `Clay_Hat_Snowman_SantaRed`（基色 `#AC1923`、暗 `#710C15`、亮 `#D03138`，粗糙度 0.90）。
  - `Snowman_HatBrim`：厚实的手搓白色卷边圆环（椭圆长轴 `0.480 × 0.458`、管径 `0.106 BU`，略前倾 2.5° 并微歪 1.5°），贴在雪球头顶、压在弹珠眼正上方；材质 `Clay_Hat_Snowman_SnowWhite`（基色 `#F1EDE5`）。
  - `Snowman_HatPom`：挂在帽尖的白色大绒球（半径约 `0.255 BU`，中心 `(-0.855, 0.43, 3.285)`），叠团块不规则与手捏噪声。
  - 三个对象都以 `Snowman_Hat` 开头、各自独立，**隐藏 `Snowman_Hat*` 就得到光头雪人**；它们与雪球、围巾均没有焊接或融合。
- **格子呢围巾（独立网格；薄款 · 有垂坠感）**：`Snowman_Scarf_Wrap`（两折围裹环：径向半厚 `0.122`、竖向半高 `0.176` 的扁超椭圆截面）+ `Snowman_Scarf_WrapDrape`（压在前侧、微微下坠的第二层围裹）+ `Snowman_Scarf_TailLong`（从右前侧探出、贴着胸口滑下并**自然垂到肚子下三分之一 `z≈0.36`** 的长尾；最宽约 `0.34`、厚仅 `0.11–0.12` BU）+ `Snowman_Scarf_TailBack`（从右侧后方自由垂到 `z≈0.53` 的副尾）。四块网格都以 `Snowman_Scarf` 开头，**隐藏这组物体就得到光脖子的光板雪人**；每一块都是单独网格，没有和雪球或帽子融合。
- **围巾材质 `Clay_Scarf_Plaid_Coral`（程序化格子呢 / tartan wool）**：暖珊瑚—柿橙底色 `#D66A4B`，宽幅锈红格 `#93372A`（交叉处加深到 `#63231E`，内有深巧克力细线 `#4D201C`），中幅暖琥珀格 `#E9A65A`（交叉处 `#F0B565`），再叠双道燕麦奶白细条 `#F5E0BD`，横竖同套色带交叉成经典格子呢。图案不靠物体空间硬投影：网格顶点带 `plaid_u` / `plaid_v` 属性（`PLAID_PERIOD=0.36 BU`，围裹环绕颈 10 个完整循环无缝闭合，尾巴沿弧长 / 带宽映射并随笔尖收窄），着色器据此取样再加轻微手织扰动。26 肋斜纹（twill）同时调制颜色和凹凸，叠低频杂色、毛毡团块凹凸与 185 尺度细绒毛凹凸；粗糙度 0.95、低高光、`Sheen 0.50`（绒面光泽），远看是格子呢、近看有斜纹织理与羊毛绒感。
- **材质汇总**：雪 `Clay_Snow_Snowman_White`、黑曜石弹珠 `Marble_Snowman_Eye_Obsidian`、胡萝卜 `Clay_Nose_Snowman_Carrot`、红帽 `Clay_Hat_Snowman_SantaRed`、帽檐 / 绒球 `Clay_Hat_Snowman_SnowWhite`、围巾 `Clay_Scarf_Plaid_Coral`。
- **骨架**：`char_snowman_rig` 共 17 根骨骼：`body → head → nose / eye_L / eye_R / hat → hat_pom`；`body → scarf → scarf_tail_01–05`（前长尾 5 节）与 `scarf → scarf_end_01–04`（侧后副尾 4 节）。雪球、鼻子和弹珠均为刚性权重；帽身沿 `hat_t` 在 `hat` 与 `hat_pom` 间 smoothstep 平滑过渡（0.56–0.98），帽檐刚性跟 `hat`、绒球刚性跟 `hat_pom`，所以帽尖和绒球能随阵风滞后轻摆；两条围巾尾巴沿自身的 `scarf_s` 弧长属性在各自骨链间用 smoothstep 平滑分配权重。
- **规模**：12 个网格 / 14 个对象 / 69,020 顶点；包围盒约 `2.07 × 2.22 × 3.75 BU`（约 21 × 22 × 38 cm，含帽高），底部落在 `z=0`。
- **动作**：`snowman_breeze`（身体 / 头部随阵风摇摆、胡萝卜鼻点动、弹珠眼轻晃、圣诞帽与绒球滞后轻摆、格子呢围巾双尾随风抬起和甩动），以及通用 `scarf_wind` 风摆片段。暗黑分身 Shadow 没有帽子骨骼，仍是 15 骨。
- **源文件**：`Snowman.blend`；资产 `build/assets/char_snowman.blend`。

![Snowman 四视图](renders/snowman_sheet.png)

![Snowman 弹珠眼、帽檐与格子呢围巾特写](renders/snowman_closeup.png)

![Snowman 围巾随风飘动四帧](renders/snowman_wind_sheet.png)

## Coda（黏土风钢琴鱿鱼 · 独立模型 `Squid.blend`）

> **物种更正（2026-12-31）**：Coda 是**鱿鱼（squid）**，不是章鱼（octopus）。鱿鱼有 **10 条附肢 = 8 条腕（arms）+ 2 条触腕（feeding tentacles）**，而不是章鱼的 8 条腕。完整的生理结构调研、证据来源与逐项建模映射见 [docs/squid-anatomy.md](docs/squid-anatomy.md)；旧版 `Octopus.blend` / 八触手模型已由 `Squid.blend` 取代。

照着作者手捏的黄色黏土章鱼照片重新设计的「可爱版」钢琴**鱿鱼** **Coda**：保留明亮柠檬黄软陶、两颗黑炭色椭圆眼睛和淡淡的杏色腮红，但按真实鱿鱼的结构重做——独立的头段、卷边衣领、长锥形外套膜、外套膜上部成对肉鳍、腹侧带深色管口的漏斗、腕环中央的小角质喙、皮肤上的琥珀橙色素细胞斑点，以及完整的 10 条附肢（8 条较短、内侧两排吸盘的腕 + 2 条细长、末端带 4 排吸盘 club 的触腕）。

![Coda 总览](renders/squid_sheet.png)

![Coda 主视觉](renders/squid_hero.png)

- **身体（头 + 衣领 + 外套膜）**：单个放样网格 `Squid_Body`（168 × 128 采样，超椭圆指数 2/2.02），分三段：头段 `z 0.56–1.14`（圆润，略窄于外套膜）→ 颈部收腰 + 衣领 `z≈1.14` → 长锥形外套膜 `z 1.18–3.345`（最宽在 `z≈1.85`，半宽 `0.578 BU`，向尖端收细并轻微后仰）。带手揉不圆度、低 / 中频噪声位移、颈部折痕、拇指凹痕（前 / 后 / 侧共 12 处）、4 个投影在表面的**按压指纹**印章（极坐标环纹 + 偏心抖动 + 噪声遮罩，不是全局程序纹理），以及 10 条附肢根部的环形隆起。
- **鱿鱼专属部件**（都挂在 `Squid_Body` 下，身体表演时一起动）：
  - `Squid_Fin_L` / `Squid_Fin_R`：外套膜上部两侧向外下方扫出的圆润披针形肉鳍（鳍翼），黏土厚片 + 手捏波动 + 色素斑点。
  - `Squid_Collar`：颈部 `z 1.14` 处的一圈软陶卷边环（外套膜口 / 衣领）。
  - `Squid_Funnel` + `Squid_FunnelOpening`：衣领下方沿腹侧（角色正面）向前伸出的短喇叭状漏斗 / 虹管，末端外翻，管口是内凹的深褐色 `Clay_Squid_FunnelDark` 开口。
  - `Squid_Beak_Upper` / `Squid_Beak_Lower`：腕环中央前下方的一对鹦鹉喙状小颚片（深胡桃褐 `Clay_Squid_ChitinBeak`），略微缩小的 Q 版比例。
- **眼睛与腮红**：`Squid_Eye_L/R` 是贴在头段曲面的黑炭色椭圆「泥片」透镜（不是球体），每只带一主一小两颗暖白黏土高光点（`Squid_Glint_{L,R}_{1,2}`）；`Squid_Blush_L/R` 是可单独隐藏的杏色腮红贴片。
- **10 条独立附肢**（对象名统一为 `Squid_Tentacle_01…10`，自定义属性 `appendage_kind` 区分 `arm` / `tentacle`）：每个都是闭合网格对象，**独立原点**埋在根部，挂在空物体 `Squid_Root` 下；吸盘杯合并进同一网格作为第二材质槽 `Clay_Squid_SuckerCream`。中心线用向心 Catmull-Rom 平滑；腕截面对称（`0.935r / 1.055r`），触腕 club 段压扁变宽（`0.66r / 1.22r`）。

| 对象 | 类型 | 根部方位 | 弧长 (BU) | 吸盘 | 布局与姿态 |
|---|---|---|---|---|---|
| `Squid_Tentacle_01_front_right` | 腕 | −112° | 1.74 | 20 | 右前，前伸微翘；2 排 → 尖端 1 排 |
| `Squid_Tentacle_02_front_left` | 腕 | −68° | 1.91 | 22 | 左前，指尖上勾；2 排 → 尖端 1 排 |
| `Squid_Tentacle_03_side_left_raised` | 腕 | −16° | 2.27 | 26 | **钢琴手**，上抬并外翻露出吸盘带 |
| `Squid_Tentacle_04_back_left` | 腕 | 24° | 1.95 | 23 | 左后侧，近端滚转露出双排吸盘 |
| `Squid_Tentacle_05_back_left_rear` | 腕 | 68° | 2.08 | 25 | 左后，指尖上勾至 `z≈0.54` |
| `Squid_Tentacle_06_back_right_rear` | 腕 | 112° | 1.92 | 23 | 右后，贴地舒展 |
| `Squid_Tentacle_07_back_right` | 腕 | 158° | 1.97 | 23 | 右后侧，修长外伸 |
| `Squid_Tentacle_08_side_right_front` | 腕 | 202° | 2.14 | 25 | 右前侧，向内弯出 S 形 |
| `Squid_Tentacle_09_feeding_left` | 触腕 | 6° | 3.43 | 100 | 左侧长触腕：光滑细柄 → 上卷，末 24% 为扁平 club + 4 排小吸盘 |
| `Squid_Tentacle_10_feeding_right` | 触腕 | 174° | 3.53 | 104 | 右侧长触腕：同上，镜像上卷；club 朝向镜头 |

- **吸盘与皮肤纹理**：合计 **391 个**带凹心、凸缘和裙边的吸盘杯 = 8 腕 **187** + 2 触腕 club **204**。腕：`s∈[0.135,0.80)` 下侧 ±21° 两排交错，`s∈[0.835,0.960]` 过渡为下侧正中单排，吸盘半径 `0.445×腕半径`（0.010–0.075 BU）。触腕：`s<0.76` 光滑无吸盘，`s∈[0.76,0.975]` 的 club 上 4 排（±33°、±11°）小吸盘，半径 `0.17×触腕半径`（0.008–0.026 BU），间距按吸盘直径自适应。附肢上侧叠加 `fbm` 细微皮肤乳头；贴地截面自动抬到 `z = r·rd + 0.010`，不穿地也不悬空。
- **规模**：26 个网格 + 1 个根空物体，合计 **150,956 顶点 / 155,736 面**；包围盒约 `x∈[-2.31,2.33]`、`y∈[-1.72,1.65]`、`z∈[0.02,3.35]`（约 33 cm 高、46 × 34 cm 占地）。集合 `char_squid`，根空物体 `Squid_Root`。
- **材质**：身体 `Clay_Squid_ButterYellow`（基色 `#F6D011`，暗 `#DDB10A`，亮 `#FFE848`；Roughness 0.84、Sheen 0.10、Subsurface 0.07；四层凹凸：手揉大起伏 → 细橘皮 → 4 个按压指纹 → 细陶土颗粒）、附肢 `Clay_Squid_ButterYellow_Tentacle`、鳍 / 衣领 / 漏斗 `Clay_Squid_ButterYellow_Fin`、吸盘 `Clay_Squid_SuckerCream`（`#FFE68C / #DDAE4D / #FFF8D8`）、眼睛 `Clay_Squid_CharcoalEye`（哑光黑炭 `#25211E`）、高光 `Clay_Squid_WarmGlint`（弱自发光 0.25）、腮红 `Clay_Squid_ApricotBlush`、喙 `Clay_Squid_ChitinBeak`、漏斗内壁 `Clay_Squid_FunnelDark`。身体 / 附肢 / 鳍的黄色黏土材质里加入 Voronoi 点状遮罩 + 噪声门控的**色素细胞斑点**（琥珀橙 `#DE8A0E`，强度 0.62–0.80），叠在原有手揉色斑上。影棚 `Studio_DeepTeal` 是深青炭色斑驳背景，和柠檬黄形成对比。
- **灯光与渲染**：深青无缝弧形影棚（`floor_r=12.5`、`cove_r=7.0`），暖主光 1550 W + 冷补光 430 W + 琥珀轮廓光 1550 W + 冷轮廓辅光 640 W + 顶柔光 320 W；Cycles，**Khronos PBR Neutral**，曝光 +0.42，主图 1500×1200 / 160 spp，特写 1320×1100 / 144 spp，转面 100 spp。
- **机位**：`Cam_Hero`（右前 3/4，58 mm）、`Cam_TentacleCloseup`（头、漏斗、前腕与抬起的钢琴手，70 mm）、`Cam_SuckersMacro`（触腕 club 4 排吸盘微距，82 mm）、`Cam_Face`（眼睛、漏斗口、衣领与喙，84 mm）、`Cam_Front` / `Cam_Side` / `Cam_Back`（略俯视的正交转面，`ortho_scale=5.7`）、`Cam_Top`（正交顶视，正方形，`ortho_scale=5.6`）、`Cam_ThreeQuarter`（备用正交 3/4）。
- **骨骼**：**暂无骨架**；10 条附肢已是带干净根原点的独立对象，可逐条继续绑定；钢琴 Demo 用绝对姿态形态键实现演奏（不依赖骨架）。
- **源文件**：`Squid.blend`；脚本 `scripts/build_squid.py`、`scripts/make_squid_sheet.py`；渲染 `renders/squid_*.png`；研究文档 `docs/squid-anatomy.md`。`Squid.blend` 内嵌 `COPYRIGHT` 文本块与自定义属性。

![Coda 细节：脸、漏斗、前腕与吸盘手](renders/squid_closeup.png)

![Coda 触腕 club 吸盘微距（4 排）](renders/squid_suckers.png)

![Coda 脸部：眼睛、漏斗口、衣领与角质喙](renders/squid_face.png)

## Coda 弹钢琴 Demo：《Coda's Lemon Waltz》（`Squid_Piano.blend`）

![Coda's Lemon Waltz 海报](renders/coda_piano_poster.png)

![Coda's Lemon Waltz 12 帧联系表](exports/2026-coda-piano/coda_piano_sheet.png)

**成片**：`exports/2026-coda-piano/coda_piano_waltz.mp4` — 13.5 秒（324 帧 @ 24 fps，一拍二 162 个 pose），1920×1080，H.264 + AAC 48 kHz 立体声；同一目录下还有音轨 `coda_piano_waltz.wav`、1080p 海报 `coda_piano_poster.png`（= `renders/coda_piano_poster.png`）和 12 帧联系表 `coda_piano_sheet.png`。

- **音乐**：原创 8 小节 G 大调 3/4 拍玩具钢琴华尔兹（120 bpm，24 拍 = 12.0 s）+ 3 拍尾声。和弦 `| G | Em | C | D | G | C | D | G |`；低音根音 `G4 E4 C4 D4 G4 C4 D4 G4`，中声部双音 `B4+D5` / `B4+E5` / `G4+E5` / `A4+D5`，旋律 `B5 A5 G5 | G5 F#5 G5 | A5 G5 A5 | A5 F#5— | B5 A5 G5 | G5 A5 B5 | A5 F#5 A5 | G5—`；尾声最终 G 大三和弦继续鸣响，第 25 拍旋律臂轻点高音 B5「叮」一声。总谱 62 个音符事件写在 `scripts/coda_piano_score.py`，是画面与声音共用的唯一时间源。
- **钢琴**（`scripts/piano_studio.py`）：樱桃红手捏粘土玩具立式钢琴，奶油白琴键边、金色装饰钉 / 脚箍、前下方金色浮雕 **CODA** 名牌、琴顶左侧黄铜摆锤节拍器（每拍 ±15° 摆一次）、琴后玫红圆凳。键盘两个八度 C4–B5，**14 白键 + 10 黑键**，每键独立对象、原点在键尾铰链，绕本地 +X 转 `0.10 / 0.105 rad` 即琴键前缘压下；附肢尖的下压目标跟随键面下沉量 `|top_y − HINGE_Y|·sin(angle)`。
- **附肢形态键绑定**（`scripts/squid_piano_rig.py`）：不新增骨架，而是复用 `build_squid.build_tentacle()` 为 10 条附肢重建**绝对姿态形态键**（共 50 个）——演奏腕 08（低音 `C4 D4 E4 G4`）、01（和弦低音 `G4 A4 B4`）、02（和弦高音 `D5 E5`）、03（旋律 `Fs5 G5 A5 B5`）各持有每个键的 `<key>_up` / `<key>_down` 形态键（`down` 的指尖落在下沉后的键面上）；表演腕 04–07 与两条长触腕 09 / 10 各持有 `sway_out` / `sway_in` / `cheer` / `tuck`。所有姿态共用同一套吸盘布局（`sucker_plan` + `norm_total`），因此同一附肢各姿态顶点数完全一致（腕 9,230–10,308；触腕 16,586，含 club 4 排吸盘）；`Basis` 保持 0，权重按总谱 `arm_schedule()` / `show_arm_weights()` / `show_feed_weights()` 每 pose 给出、CONSTANT 插值。
- **演奏动作**（`scripts/build_squid_piano.py`）：演奏腕按「落指保持（低音 3 pose、和弦 2 pose、旋律 3–18 pose、尾声 B5 2 pose）→ 抬指 → 两个目标键 `_up` 姿态 50/50 线性混合移向下一个键 → 提前 1 个 pose 到位」循环；琴键在按下 pose 转下、放键 pose 回弹；每个 pose 的全部通道都是 CONSTANT 关键帧（on twos）。
- **角色表演**：`Squid_Root` 全程不动（四只演奏手牢牢粘在琴键上）；身体 / 眼睛 / 高光 / 腮红作为一组绕根底座做每拍点头起伏 `-0.022·cos` + 每小节左右摇摆 `±0.032 BU`、侧倾 `±2.4°`、缓慢张望，肉鳍、衣领、漏斗与喙挂在 `Squid_Body` 下随之一起动；04 / 07 后腕在琴身后方随小节挥摆，每小节强拍给一次 `cheer` 重音；**两条长触腕 09 / 10** 在身体两侧随小节缓慢起伏、每小节强拍抬升一次，尾声一起高举 club 欢呼；尾声（pose 144 起，手已全部离键）整组上抬 `0.06 BU`、后仰 `2.8°` 并开心地小摆动，04 / 07 高举「ta-da」；05 / 06 轻摆；节拍器摆锤每拍 ±15° 正弦；相机 50.5 mm 缓慢推近（`al.bake_camera`，带 boil）；五盏面光每 pose 轻微 flicker。
- **漂浮粘土音符**：19 个出生事件（`♩` ×7、`♪` ×6、`♫` ×6），用三套手捏黏土音符网格（奶油 / 珊瑚 / 金色，`ps.build_note_meshes`）按乐句在画面左右两侧留白列（世界 x ≈ −3.2 / +3.2）弹出、摇摆上升、末尾缩小消失；尾声三枚音符庆祝飘散。同形状复用池中对象，`hide_render` 关键帧控制显隐。
- **音轨**（`scripts/make_piano_music.py`，纯 Python 标准库 + NumPy，不依赖 scipy 或 ffmpeg 命令行）：加法合成玩具钢琴 / 钢片琴音色（基频 + 泛音 + 轻微失谐 + 琴槌噪声 + 快起慢衰），按琴键横坐标做左右声像、FFT 卷积混响、`tanh` 软限幅；输出 48 kHz 16-bit 立体声 WAV，13.5 s，62 个音符，峰值 0.89、RMS −12.6 dBFS。
- **规模与耗时**：`Squid_Piano.blend` 场景 `CodaPiano` 共 104 个网格对象（Coda 本体 + 10 条形态键附肢 + 钢琴 72 网格 + 音符池），约 55.0k 静态顶点 + 64.9 万形态键顶点，62 个音符事件，324 帧，重建约 5 秒。渲染 1920×1080 / Cycles 48 spp + OIDN（Khronos PBR Neutral，曝光 +0.42）：单帧约 8 秒，一拍二只渲 162 个奇数帧（偶数帧复制）约 21 分钟；海报 96 spp。
- **源文件**：`Squid_Piano.blend`、`exports/2026-coda-piano/`、`renders/coda_piano_poster.png`；脚本 `scripts/piano_studio.py`、`scripts/squid_piano_rig.py`、`scripts/coda_piano_score.py`、`scripts/make_piano_music.py`、`scripts/build_squid_piano.py`、`scripts/make_piano_sheet.py`。

## 围巾道具 `prop_scarf`（独立小道具 · 可随风飘动）

雪人脖子上的那条暖珊瑚色格子呢薄围巾同时也是一个独立小道具：同一套 `scarf_studio.py` 生成器可按 `placement='display'` 在桌面 / 雪地平铺，产出 `Scarf.blend` / `build/assets/prop_scarf.blend`，材质同样是 `Clay_Scarf_Plaid_Coral`（程序化格子呢，`plaid_u` / `plaid_v` 属性随平铺几何重新生成，不再依赖雪人坐标）。它带有自己的 10 骨风摆骨架 `prop_scarf_rig`——`scarf`（围巾环 / 脖子根）+ `scarf_tail_01–05`（前长尾 5 节）+ `scarf_end_01–04`（侧后尾 4 节），**骨骼命名与 `char_snowman` 里的围巾骨完全一致**，同一段 `scarf_wind` 片段可互换使用。

![围巾道具](renders/scarf_hero.png)

- **独立资产**：集合 `prop_scarf`、根空物体 `prop_scarf_Root`、骨架 `prop_scarf_rig`；4 个网格：`Scarf_Wrap`（薄围裹环）、`Scarf_WrapDrape`（外层围裹）、`Scarf_TailLong`（长尾）、`Scarf_TailBack`（侧后尾）；6 个对象 / 21,166 顶点，单摆尺寸约 `2.56 × 1.72 × 0.42 BU`，底部落在 `z=0`。
- **戴在雪人上**：`char_snowman` 内的 `Snowman_Scarf_*` 是用同一生成器的 `placement='worn'` 版本；`prop_scarf_Root` 上存有 `wearable_prop=True`、`worn_by=char_snowman`、`wind_clip=scarf_wind` 与 `rest_placement=display` 元数据。与墨镜不同，围巾的“平铺展示姿态”和“围在脖子上的姿态”不是刚体变换关系，所以佩戴版由 `scarf_studio.build_scarf_meshes(..., placement='worn')` 直接生成（`build_snowman.py` / `build_assets.py` 自动完成）。
- **随风飘动**：`scarf_wind` 片段通过 `rig_scarf.scarf_wind_rotations()` 在骨链上生成从根到尖依次滞后的阵风波动——挂在胸前的长尾用负 `ry` 向左上方掀起、负 `rx` 从肚皮表面向外剥离，侧后副尾用正 `rx` / `ry` 向后外侧抬起，`rz` 负责横向甩动；全部抬升项都是非负量（`puff = 0.5 + 0.5·sin(...)`），阵风只会把围巾吹离身体、不会压进雪球。参数 `amount` / `cycles` / `phase` / `direction` / `lift` / `lag` 可调。既可在 `prop_scarf` 单摆时使用，也可直接作用于 `char_snowman` 的围巾骨。

![围巾道具四视图](renders/scarf_sheet.png)

![雪人独立帽子 / 围巾对照：隐藏帽子、隐藏围巾、独立围巾道具、全套佩戴](renders/snowman_scarf_sheet.png)

## 简单雪景 `set_snow_scene`、`snowy_breeze` look 与飘雪 `snowfall`

为了让围巾迎风飘动更有冬天的氛围，新增了一套可复用的**手捏雪景布景**和配套的冷调冬日 look：

- **资产 `set_snow_scene`**（`assets/sets/snow_scene/asset.yaml`，`builder: snow_scene`，由 `scripts/snow_scene_studio.py` 生成）：44 个对象 / 44 个网格 / 40,990 顶点。
  - `Snow_Cyclorama`：冰蓝色无缝背景（`Set_Snow_Cyclorama` 淡蓝灰黏土材质，作为天空 / 远景雾气）。
  - `Snow_Ground`：121×121 高度场雪毯（`Set_Snow_Blanket`）；演员活动区 `x∈[-3.2,4.4], y∈[-2.0,1.8]` 附近保持平坦，外侧用平滑遮罩逐渐过渡到起伏雪坡，并在方形网格边缘淡回地面。
  - `Snow_Drift_01..06`：6 个半埋的压扁椭球雪堆，用低频噪声捏出手工雪堆的软边。
  - `Tree_01..04_Trunk / _Tier_0..3 / _Snow_0..3`：4 棵手捏黏土云杉 —— 逐渐收细的深棕树干 + 4 层下缘呈波浪裙边、略下垂的深云杉绿圆锥（`Set_Pine_Spruce`）+ 每层顶部盖一块更厚、外沿悬垂出雪檐的白色雪帽（`Set_Snow_Blanket`）。树在演员后方 `y≈6.2–7.9`，高 `2.65–3.45 BU`，树间留出天空空隙，只作简单远景。
- **Look `snowy_breeze`**（`assets/looks/snowy_breeze.yaml`）：曝光 `-0.32`、AgX Medium High Contrast；冷蓝天下用暖白主光 + 冷蓝天空补光 + 冰蓝轮廓光 + 柔和顶光，光照比炭色桌面 look 更亮更冷，让雪地保持白而不过曝、红帽与珊瑚格子呢围巾保持饱和。相机微颤 `0.003 / 0.028°`、灯光闪烁 `0.009`，仍是一拍二定格节奏。
- **飘雪 `snowfall`**（`scripts/snow_fx.py`，由 `build_shot.py` 在镜头含 `snowfall:` 配置时调用）：在独立的 `Snowfall` 集合里生成 170 片六角星形白色小黏土雪花（14 片近景大雪花 + 156 片中远景雪花）；雪花沿 +X 方向（与围巾受风方向一致）漂移、缓慢下落并轻轻旋转，在 `pose_frames` 上逐 pose 写 `location` / `rotation_euler` 关键帧并设为 `CONSTANT`，与角色同步一拍二。水平方向在画面外的 `x∈[-9.5, 7.8]` 边界循环，避免镜头内出现跳变。
- **雪地测试镜头** `films/2026-snowman-breeze/shots/s010_breeze/shot.yaml` 已整体重做：`set: set_snow_scene`、`look: snowy_breeze`、`snowfall:` 170 片；戴红帽、围格子呢围巾的雪人站在左侧雪地（`[-1.25, 0.25, 0.0]`，微侧 10°），独立围巾 `prop_scarf` 平铺在右侧（`[2.35, -0.15, 0.012]`，旋转 -16°）；55 mm 相机从 `[0.60, -11.90, 4.05]` 缓慢推近到 `[0.56, -11.25, 3.92]`（目标 `z≈1.86`，已为帽顶留出画面余量）。4.0 秒 / 96 帧 / 48 个 pose，animatic 960×540 / 24 spp。导出 `exports/2026-snowman-breeze/s010_breeze_animatic.mp4`、海报与 8 帧联系表 `s010_breeze_sheet.png`（由 `scripts/make_shot_sheets.py` 从 animatic 帧合成）。

![雪地风摆测试镜头 8 帧联系表](exports/2026-snowman-breeze/s010_breeze_sheet.png)

## 暗黑分身 Shadow（`SnowmanDark.blend` / `char_snowman_dark`）与双子 Demo

按需求做的“可爱版的分身”：与 Snowman 同一套雪球身体与垂坠围巾轮廓，但改为暗黑版造型，并存为独立角色资产 `char_snowman_dark`，可与 `char_snowman` 同场。

![Snowman 与 Shadow 雪地 Demo](renders/snowman_twins_hero.png)

- **灰色身躯**：`Clay_Body_Shadow_Ash` 灰烬色黏土（基色 `#7F858C`、暗 `#565B63`、亮 `#B4B9BF`），与可爱版的雪白形成对比；身体 / 头部几何和手揉起伏与 Snowman 完全相同（同款雪球与按痕），一眼看出是同一个人的分身。
- **黑色围巾**：`Clay_Scarf_Shadow_Black`（`#14161B / #06070A / #2E323B`，粗糙度 0.84、带一点缎面反光和褶皱凹凸）；沿用薄款垂坠围巾的 4 块独立网格（`SnowmanDark_Scarf_*`）。版式 `worn_dark` 把围巾整体**再往下松垮 0.185 BU**（围裹环中心降到 `z≈1.43`），同时把 5 节前长尾与 4 节侧后尾重新贴合到更低位置的雪球表面（前长尾垂到 `z≈0.20`、侧后尾到 `z≈0.36`），既保持垂坠感又露出下巴和嘴。骨架同样 15 骨（含 `scarf_tail_01–05` / `scarf_end_01–04`）。
- **扣子眼睛**：`SnowmanDark_EyeButton_L/R` 是车削椭圆黑纽扣（宽 0.316、高 0.268、厚约 0.11 BU），每颗用 4 个 EXACT 布尔圆柱打出真实穿线孔，再由 `SnowmanDark_EyeThread_L/R` 用骨白色线缝出立体 X 形线迹（`Clay_EyeButton_Shadow_Black` + `Clay_EyeThread_Shadow_Bone`）；两颗纽扣绕脸部法线各向内下倾 8°（内眼角更低），配合嘴形显得更凶。
- **愤怒的嘴**：`SnowmanDark_Mouth` 是一条独立的炭黑黏土厚弧线（`Clay_Mouth_Shadow_Charcoal`，`n_ref=+Z` 扫掠 24 边圆截面，沿 9 个中心线控制点），中间拱起、两端明显下垂，像倒扣的 U；位置在鼻子下方、围巾上沿之上，正面与四分之三视角都能清楚看到下撇的嘴角。
- **胡萝卜鼻**：同样 8 截面扫掠体，但换成“余烬”橘（`Clay_Nose_Shadow_Ember`，`#A8441A / #6E2909 / #D06A2C`），比可爱版的亮橙更深、更阴郁。
- **规模与骨架**：12 个网格 / 14 个对象 / 53,558 顶点；包围盒约 `2.04 × 2.22 × 2.63 BU`（黑围巾低垂使左侧略窄）；`char_snowman_dark_rig` 15 骨（`body → head → nose / eye_L / eye_R`；`body → scarf → scarf_tail_01–05` / `scarf_end_01–04`）。`SnowmanDark_Mouth` 与雪球、鼻子刚性跟随 `head`；纽扣与骨白 X 缝线分别跟随 `eye_L/R`。
- **源文件**：`SnowmanDark.blend`；资产 `build/assets/char_snowman_dark.blend`。

![Shadow 四视图](renders/snowman_dark_sheet.png)

![Shadow 纽扣眼与愤怒嘴角特写](renders/snowman_dark_closeup.png)

### 双子 Demo：`films/2026-snowman-twins/` / `s010_twins`

- **画面**：雪地布景 `set_snow_scene` + `snowy_breeze` look + 170 片飘雪；戴红帽、围格子呢围巾的可爱版 Snowman 站在左侧（`[-1.32, 0.22, 0.0]`，侧身 8°），暗黑版 Shadow 站在右侧（`[1.62, 0.22, 0.0]`，侧身 -8°），正面朝向镜头。55 mm 相机从 `[0.38, -11.90, 4.06]` 慢慢推近到 `[0.34, -11.25, 3.93]`（目标 `z≈1.93`，完整收进红帽绒球）。
- **动作**：可爱版（红圣诞帽 + 珊瑚格子呢围巾）走 `snowman_breeze`（`wind=0.82`）——轻晃、歪头、帽尖与绒球滞后轻摆、格子呢围巾被微风轻轻掀起又垂回；暗黑版走新片段 `snowman_shadow_fume`——身体前倾、左右跺脚弹跳、头压低下并左右摇晃、胡萝卜鼻快速抽动、纽扣眼乱颤、黑围巾用更急的阵风（`wind=1.35`）抽打；4 秒内两个阵风峰同步吹动两条围巾。
- **产物**（`exports/2026-snowman-twins/`）：4 秒 animatic `s010_twins_animatic.mp4`、1080p 高质量海报 `s010_twins_poster.png`（= `renders/snowman_twins_hero.png`）、animatic 海报 `s010_twins_animatic_poster.png`、8 帧联系表 `s010_twins_sheet.png`。animatic 960×540 / 24 spp，48 个唯一 pose，一拍二。

![双子 Demo 8 帧联系表](exports/2026-snowman-twins/s010_twins_sheet.png)

## 墨镜道具 `prop_sunglasses`

从 Wobble 的墨镜独立出来的可复用道具，也可以给别的角色或直接单摆。造型是粗黑粘土威法者墨镜：两片略带梯形的圆角方框 + 加粗眉梁 + 钥匙孔鼻桥 + 一对外鼓的亮面墨蓝镜片；两条镜腿按 Wobble 的头型弯曲并带耳勾，单摆时镜腿向后上方翘起。整副 8 个网格 / 13,460 顶点，单摆尺寸约 1.45 × 1.33 × 0.59 BU，底部镜框落在 z = 0。

![墨镜道具](renders/sunglasses_hero.png)

- **独立资产**：`build/assets/prop_sunglasses.blend`，集合 `prop_sunglasses`、根空物体 `prop_sunglasses_Root`，对象 `Sunglasses_Rim_L/R`、`Sunglasses_Lens_L/R`、`Sunglasses_Temple_L/R`、`Sunglasses_FrameBrowBar`、`Sunglasses_FrameBridge`。
- **戴在 Wobble 上**：`char_wobble` 里是同一套几何体，名字为 `Wobble_Sunglasses_*`，全部刚性绑定到 `glasses` 骨骼（`head` 的子骨骼）。根空物体上存有佩戴元数据 `wear_origin = [0.0, -0.985, 2.735]`、`wear_tilt_x_deg = -17.0`、`wear_askew_y_deg = -2.5`，需要把独立道具版戴到 Wobble 脸上时套用 `T(wear_origin) · R_y(askew) · R_x(tilt)` 即可；用 `build_assets.py` / `build_wobble.py` 重建时自动按这个姿态装好。
- **动作**：`penguin_akimbo` 中 `glasses` 骨骼有独立的小幅弹跳，Wobble 蹦跳时墨镜会跟着晃。

![墨镜四视图](renders/sunglasses_sheet.png)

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
| `scripts/build_snanta.py` | Snanta 造型参数 + 粗绳盘壳 / 歪圣诞帽 / 绒球构建 + 独立 `Snanta.blend` 与渲染入口 |
| `scripts/build_wobble.py` | Wobble 造型参数 + 身体与叉腰鳍肢无缝融合（无手；含一体缎纹领带）/ 白衬衫贴片 / 脸罩 / 大小眼 / 亮橙黄色企鹅短喙（上喙 + 下颚 + 口腔 + 卷出的舌头）/ 亮绿色棉拖鞋（无透气孔、无鞋带饰物）/ 小鱼 / 佩戴墨镜构建 + 独立 `Wobble.blend` 与渲染入口 |
| `scripts/rig_wobble.py` | Wobble 企鹅骨架（25 根骨骼，含 `jaw` 下颚骨与 `glasses` 墨镜骨；没有 hand 骨）+ 融合身体的肩部平滑权重 `_body_pairs`（躯干 ↔ 鳍肢上 / 下段，0.002 精度分组） |
| `scripts/build_pip.py` | Pip 小圆企鹅造型参数 + 无缝融合身体 / 双鳍 / 白脸白肚 / 白眼白+深虹膜 / 短钝橙喙 / 独立三趾橙脚构建 + 独立 `Pip.blend` 与渲染入口 |
| `scripts/rig_pip.py` | Pip 24 骨企鹅骨架 + 融合肩部平滑权重 + `apply_pose()` 坐姿 / 站姿 / wobbly 走 / 表情姿态预设 + `set_location_offsets()`（供动画片段调用） |
| `scripts/sunglasses_studio.py` | 墨镜建模库：镜框 / 镜片 / 镜腿 / 眉梁 / 鼻桥、亮面镜片材质、单摆姿态与佩戴变换；`prop_sunglasses` 与 Wobble 身上用的是同一套几何 |
| `scripts/build_sunglasses.py` | 独立墨镜道具 `Sunglasses.blend` + 主视觉 / 四视图渲染入口 |
| `scripts/build_snowman.py` | 雪人造型参数 + 手揉雪球（softplus 软平底）/ 8 截面胡萝卜鼻 / 两种眼睛（可爱版沿用既有半嵌黑曜石弹珠；暗黑版布尔打孔黑纽扣 + 骨白 X 缝线）/ 独立红色圣诞帽（梨形软帽身 + 卷边帽檐 + 绒球）/ 暗黑版愤怒下撇嘴 / 高版独立摄影棚与 `Snowman.blend` 渲染入口 |
| `scripts/rig_snowman.py` | 雪人骨架：可爱版 17 骨（`body → head → nose / eye_L / eye_R / hat → hat_pom` + 独立围巾 `scarf → scarf_tail_01–05 / scarf_end_01–04`）、暗黑版 15 骨（无帽骨）+ `apply_pose('breeze')` 预览姿态 |
| `scripts/scarf_studio.py` | 垂坠薄围巾建模库：扁超椭圆围裹环 / 外层围裹 / 贴胸垂到 `z≈0.36` 的长尾 / 侧后垂尾、`_build_scarf_band()` 超椭圆带截面 + 纵向褶皱、`scarf_s` 弧长属性、`plaid_u` / `plaid_v` 格子呢坐标属性、`worn` / `display` 两套版式、`Clay_Scarf_Plaid_Coral` 格子呢羊毛材质；`char_snowman` 与 `prop_scarf` 共用 |
| `scripts/rig_scarf.py` | 围巾骨链构建 / 弧长平滑权重 / 独立 `prop_scarf_rig`（10 骨）+ `scarf_wind_rotations()` 阵风波动（前长尾 5 节、侧后尾 4 节；抬升 / 剥离项非负，不穿进雪球） |
| `scripts/build_scarf.py` | 独立围巾道具 `Scarf.blend` + 展示 / 主视觉 / 多角度渲染入口 |
| `scripts/build_snowman_dark.py` | 暗黑分身 Shadow 独立模型 `SnowmanDark.blend`（灰身 / 黑围巾 / 扣子眼 / 愤怒下撇嘴）+ 主视觉 / 特写 / 五视图渲染入口 |
| `scripts/build_squid.py` | Coda 黏土钢琴鱿鱼独立模型 `Squid.blend`：头段 + 衣领 + 长锥形外套膜放样身体 + 成对肉鳍 / 漏斗 / 角质喙 / 色素细胞斑点 + 4 个投影指纹印章 / 12 个拇指凹痕 + **10 条独立附肢**（8 腕 2→1 排吸盘 + 2 触腕光滑柄 & 4 排吸盘 club，共 391 个吸盘杯）+ 深青影棚、灯光与 9 台相机 |
| `scripts/make_squid_sheet.py` | 把 Coda 主视觉、细节和转面拼成 `renders/squid_sheet.png` |
| `docs/squid-anatomy.md` | 鱿鱼生理结构研究：10 条附肢（8 腕 + 2 触腕）、肉鳍 / 漏斗 / 衣领 / 喙 / 色素细胞等证据来源与逐项建模映射 |
| `scripts/piano_studio.py` | 手捏粘土玩具立式钢琴（樱桃红琴体、24 个独立琴键、CODA 名牌、摆锤节拍器、玫红圆凳）、三套粘土音符网格与材质 |
| `scripts/squid_piano_rig.py` | Coda 演奏姿态与附肢形态键构建：`key_world_target()`、`playing_pose()`、`swaying_poses()`、`feeding_poses()`、`build_posed_tentacles()`（10 条附肢共 50 个形态键：26 个按键抬 / 落腕姿态 + 16 个表演腕姿态 + 8 个长触腕舞动姿态，吸盘布局一致） |
| `scripts/coda_piano_score.py` | 《Coda's Lemon Waltz》总谱与时间：62 个音符事件、8 小节 + 尾声、`arm_schedule()` 形态键权重（画面与音轨共用） |
| `scripts/make_piano_music.py` | 离线加法合成玩具钢琴音轨（Python 标准库 + NumPy）→ `build/audio/coda_piano_wav.wav` |
| `scripts/build_squid_piano.py` | 组装 `Squid_Piano.blend`、全部演奏动画（琴键 / 形态键 / 身体表演 / 节拍器 / 音符 / 相机 / 灯光）、分段渲染与 VSE H.264 + AAC 编码 |
| `scripts/make_piano_sheet.py` | 用成片帧拼出 12 帧联系表 `exports/2026-coda-piano/coda_piano_sheet.png` |
| `scripts/snow_scene_studio.py` | 简单雪景布景 `set_snow_scene`：冰蓝背景 / 雪毯高度场 / 6 个雪堆 / 4 棵带厚雪帽的手捏云杉 |
| `scripts/snow_fx.py` | 镜头级程序化飘雪 `snowfall`：六角星雪花、风漂 + 下落 + 自旋、按 pose 逐帧 K 成 CONSTANT 定格 |
| `scripts/copyright_notice.py` | 版权元数据：把作者、许可与「禁止商用」写入 `.blend` 的场景属性、对象 / 网格 / 材质属性和 `COPYRIGHT` 文本块 |
| `scripts/export_game_assets.py` | 把 Blender 模型减面并烘焙成 Three.js 可用的紧凑网格（`dist/clay-snails-data.js`） |
| `scripts/make_sheets.py` | 把四视图渲染拼成带标签的转面图 |
| `scripts/make_shot_sheets.py` | 用雪地 Demo 的 animatic 帧合成两张 8 帧联系表（`s010_breeze_sheet.png` / `s010_twins_sheet.png`） |
| `scripts/stocking_studio.py` | 圣诞袜建模库：中空袜体、卷唇 / 罗纹袖口、格纹材质、前投影贴饰、水钻、小精灵 / 蝴蝶 / 笑脸 / 贝壳、礼物盒、镜像、剖切、自动验证 |
| `scripts/build_stockings.py` | 构建 / 渲染两色圣诞袜、双袜合影、与蜗牛同框、剖切图 |
| `scripts/make_stocking_sheets.py` | 把圣诞袜四视图拼成带标签的转面图 |
| `scripts/yaml_lite.py` | 无第三方依赖的 YAML 子集解析器（供 Blender 内置 Python 读取资产 / 镜头配置） |
| `scripts/rig_snails.py` | Terry / Pedro 通用蜗牛骨架与权重绑定；Snanta 追加 `hat_base` / `hat_tip` / `hat_brim` / `pom` 四根帽子骨骼 |
| `scripts/anim_lib.py` | 程序化姿态烘焙（on twos）、相机 boil、灯光 flicker |
| `scripts/build_assets.py` | 按 `assets/registry.yaml` 构建 13 个可复用资产库到 `build/assets/`（含 `set_snow_scene`、`char_snowman`、`char_snowman_dark`、`prop_scarf`、`char_wobble`、`prop_sunglasses` 等） |
| `scripts/build_shot.py` | 链接资产、组装并渲染镜头（still / animatic / final / poster） |
| `scripts/build_stage.py` + `assets/stages/practice.yaml` | 生成空白练习舞台 `stage_template.blend`（无预置动画，供手动 / AI 练习） |
| `scripts/render_stage.py` | 把手动 K 帧的舞台文件按一拍二渲 PNG + VSE 压 MP4（animatic / final） |
| `assets/` | 资产与外观配置：`registry.yaml`、角色（`terry` / `pedro` / `snanta` / `wobble` / `pip` / `snowman` / `snowman_dark`）/ 道具（圣诞袜 / 墨镜 / `scarf`）/ 布景（`tabletop_xmas`、`snow_scene`）、look 预设（含 `snowy_breeze.yaml`）、`animations/clips.py`、`stages/` |
| `films/2026-xmas-morning/` | 首部短片《The Night Before Christmas》的 `film.yaml`、`story.md` 与 `s010_peek` 镜头 |
| `films/2026-snowman-breeze/` | 雪地风摆测试镜头 `s010_breeze`（雪人 + 雪地单摆 `prop_scarf` + 雪景布景 + 飘雪；使用 `snowy_breeze` look） |
| `exports/2026-snowman-breeze/` | 雪地版 `s010_breeze` 的 animatic mp4、海报与 8 帧联系表 |
| `films/2026-snowman-twins/` | 双子 Demo `s010_twins`：可爱 Snowman 与暗黑 Shadow 雪地同框，`snowman_breeze` vs `snowman_shadow_fume` |
| `exports/2026-snowman-twins/` | `s010_twins` 的 animatic mp4、1080p 高质量海报、animatic 海报与 8 帧联系表 |
| `exports/2026-coda-piano/` | Coda 弹钢琴 Demo《Coda's Lemon Waltz》：成片 `coda_piano_waltz.mp4`（13.5 s，1080p，H.264 + AAC）、音轨 `coda_piano_waltz.wav`、海报 `coda_piano_poster.png` 与 12 帧联系表 `coda_piano_sheet.png` |
| `PRODUCTION.md` | 短片流水线说明：目录约定、资产 / 绑定 / 动画 / 镜头命令与新增方法 |
| `PRACTICE.md` | 动手练习 + AI 辅助：空白练习舞台、手动 K 帧操作、Pingu 式 30 秒 gag 练习阶梯 |
| `COPYRIGHT.md` | clay-snails 项目版权与使用声明（全部 IP 归作者、禁止未经许可商用；也内嵌在 `Snanta.blend`、`Wobble.blend`、`Snowman.blend`、`Squid.blend`、`Squid_Piano.blend`、`Scarf.blend` 与每个构建出的资产 `.blend` 中） |
| `renders/duo_hero.png` · `terry_hero.png` · `pedro_hero.png` · `snanta_hero.png` | 蜗牛主视觉渲染 |
| `renders/wobble_hero.png` · `wobble_no_shades.png` | Wobble 主视觉渲染（戴墨镜 / 摘掉墨镜看大小眼） |
| `renders/snowman_hero.png` · `snowman_closeup.png` · `snowman_no_scarf.png` · `snowman_no_hat.png` | 雪人主视觉、弹珠眼 / 胡萝卜鼻 / 格子呢围巾特写、隐藏围巾（只戴红帽）与隐藏红帽（只围格子呢围巾）的独立部件对照 |
| `renders/snowman_dark_hero.png` · `snowman_dark_closeup.png` · `snowman_dark_sheet.png` | 暗黑分身 Shadow 主视觉、扣子眼与愤怒嘴角特写、四视图 |
| `renders/snowman_twins_hero.png` | 双子 Demo 1080p 高质量海报（= `exports/2026-snowman-twins/s010_twins_poster.png`） |
| `renders/scarf_hero.png` · `scarf_sheet.png` | 独立围巾道具主视觉与多角度转面图 |
| `renders/snowman_sheet.png` · `snowman_wind_sheet.png` · `snowman_scarf_sheet.png` | 雪人四视图、围巾随风四帧、独立帽子 / 围巾对照图（隐藏帽子 / 隐藏围巾 / `prop_scarf` / 全套佩戴） |
| `renders/sunglasses_hero.png` · `sunglasses_sheet.png` | 独立墨镜道具主视觉与四视图 |
| `renders/terry_sheet.png` · `pedro_sheet.png` · `snanta_sheet.png` | 蜗牛四视图 |
| `renders/wobble_sheet.png` | Wobble 四视图（正面 / 四分之三 / 侧面短喙轮廓 / 背面） |
| `renders/wobble_front.png` · `wobble_threequarter.png` · `wobble_side.png` · `wobble_top.png` · `wobble_back.png` | Wobble 转面单张 |
| `renders/pip_hero.png` · `pip_sheet.png` | Pip 主视觉（坐姿）与四视图转面图 |
| `renders/pip_pose_*.png` · `pip_poses_sheet.png` · `pip_expressions_sheet.png` | Pip 站姿 / wobbly 走 / 开心 / 害羞 / 好奇 / 惊讶 / 困倦 / 较真姿态与眉毛表情图 |
| `renders/sunglasses_front.png` · `sunglasses_threequarter.png` · `sunglasses_side.png` · `sunglasses_top.png` · `sunglasses_back.png` | 墨镜道具转面单张 |
| `renders/snowman_front.png` · `snowman_threequarter.png` · `snowman_side.png` · `snowman_top.png` · `snowman_back.png` · `snowman_wind_a–d.png` | 雪人转面单张与风摆四帧 |
| `renders/snowman_dark_front.png` · `snowman_dark_threequarter.png` · `snowman_dark_side.png` · `snowman_dark_top.png` · `snowman_dark_back.png` | Shadow 转面单张 |
| `renders/scarf_front.png` · `scarf_threequarter.png` · `scarf_threequarter2.png` · `scarf_side.png` · `scarf_top.png` · `scarf_back.png` | 围巾道具转面单张 |
| `renders/stockings_hero.png` · `stockings_props.png` · `stockings_cutaway.png` | 双袜合影、与 Terry & Pedro 同框、剖切证明 |
| `renders/stockings_plaid_hero.png` · `stockings_pink_hero.png` | 两只袜子各自的主视觉 |
| `renders/stockings_plaid_sheet.png` · `stockings_pink_sheet.png` | 两只袜子的四视图 |
| `renders/squid_hero.png` · `squid_sheet.png` | Coda 钢琴鱿鱼主视觉（1500×1200）与总览图 |
| `renders/squid_closeup.png` · `squid_suckers.png` · `squid_face.png` | Coda 头 / 漏斗 / 前腕、触腕 club 4 排吸盘微距、眼 / 漏斗口 / 衣领 / 角质喙特写 |
| `renders/squid_front.png` · `squid_side.png` · `squid_back.png` · `squid_top.png` | Coda 正交转面与顶视 |
| `renders/coda_piano_poster.png` | Coda 弹钢琴 Demo《Coda's Lemon Waltz》1920×1080 海报（= `exports/2026-coda-piano/coda_piano_poster.png`） |

所有 `.blend` 模型（根目录、`shots/`、`build/assets/`、`build/shots/`）、脚本、渲染图和导出视频（含 `exports/2026-coda-piano/`）均随仓库提交；只有 `*.blend1` 备份、`build/` 里的中间帧 / 视频 / 音频（含 `build/squid_piano/` 与 `build/audio/`，均可由脚本重建）、`stockings_specs.json` 和圣诞袜四视图的单张侧视图被忽略。`Squid_Piano.blend` 已烘焙全部动画，可直接在 Blender 中打开播放。

## 造型做法

- **身体**：沿 X 轴采样 17 个截面，超椭圆放样；上部较圆、底部较平以稳稳落在桌面；再叠加沿法线的手捏噪声，脚底自动压平在地面。
- **壳**：极坐标封闭网格，正面 / 圆润侧缘 / 背面连续一体。螺旋槽用极坐标近似距离场刻入（槽深、槽宽、圈数、起始角、手捏缺口、中央凹坑都可调），正反两面都有螺旋。没有用布尔或贴图伪造，槽是真实几何。Snanta 的壳使用加粗版「绳圈」浮雕剖面：两圈凸起绳圈 + 深窄刻槽，而不是 Terry/Pedro 的平滑刻槽。
- **Snanta 的圣诞帽**：红色帽身沿 Catmull-Rom 空间曲线放样（底部梨形鼓起 → 向上收窄 → 向 `+Y` 弯成钩状），截面沿曲线做平行传输保持椭圆；白色帽檐是手捏粗细不均、略前倾的厚圆环；白色绒球是带团块噪声的球体。帽身顶点带 `hat_t` 属性（帽檐 0 → 帽尖 1），供骨架在 `hat_base` / `hat_tip` 间平滑分配权重。
- **Wobble 的身体与贴片**：身体沿 Z 轴采样超椭圆截面（172 × 96 网格）；白衬衫贴片和爱心脸罩都是「贴合身体前表面的封闭粘土厚片」——背面按身体轮廓后缩、正面鼓起并在边缘收薄，再叠加手捏噪声，不是悬浮的平面贴图；眼球直接长在白脸罩上，不再有黑色眼罩块。
- **Wobble 的领带（一体建模，不是独立对象）**：`build_tie_relief()` 按 15 个截面控制点扫出闭合领带厚片——每行沿领带宽度取 25 个采样，正面是「平鼓中心 + 圆角包边」的截面：边缘离身体 `0.068` BU、中心最厚 `0.146` BU（喙后的结头）/ `0.128` BU（带身），中间再加一道低矮的纵向折脊；背面嵌入身体 `0.035` BU，四周封闭。生成后经 `cs.add_surface_noise` 加手捏起伏，再用 bmesh 直接并入 `Wobble_Body` 网格并标记 `material_index = 1`（`Clay_Tie_Wobble_Satin`），所以对象清单里没有单独的 `Wobble_Tie`；两次白衬衫贴片在正中略微交叠、接缝完全藏在领带后面，让领带尖角始终压在白色上而不是黑身体上。领带顶点的权重和其他身体顶点一样按 Z 高度在 `hips→spine→chest→neck→head` 间平滑分配，会跟着扭身 / 摇摆自然弯折。
- **领带材质 `Clay_Tie_Wobble_Satin`**：墨黑底色 + 宽色斑噪声；斜向缎纹用 `sin((x + z + 0.16·noise) × 168)` 生成，同时驱动颜色微差和一级凹凸，再叠细颗粒凹凸；粗糙度 0.33、Sheen 0.52、Coat 0.22，比哑光毛绒身体更亮更滑，远看是黑缎带、近看有清晰的斜纹织物感。
- **墨镜道具**：两片镜框是闭合超椭圆管沿「上宽下窄 + 外眼角上挑」的威法者轮廓放样，镜片是嵌在框内、略微外鼓的封闭亮面厚片（低粗糙度 + Clearcoat + 轻微起伏，用来接住棚灯高光）；眉梁、鼻桥和镜腿都是带手捏粗细变化的椭圆截面扫掠管。同一套规范坐标通过「单摆矩阵」或「佩戴矩阵」烘焙到顶点，所以独立道具和 Wobble 脸上的墨镜完全一致。
- **Wobble 的企鹅短喙（油嘴滑舌）**：上喙、下喙、口腔、舌头和鳍臂都沿 Catmull-Rom 曲线扫掠椭圆截面。亮橙黄上喙从脸前只伸出约 0.8 BU（不是鹈鹕长嘴），根部略鼓、中段饱满、末端收窄并向下勾；上侧加脊、下侧压平，和更亮的黄橙下喙一起使用偏缎面的暖橙黄粘土材质。下喙按闭合姿态建模，再整体乘以「斜嘴矩阵」`T(hinge)·R_y(4°)·R_x(8.5°)·T(-hinge)`：下颚张开 8.5°、向一侧歪 4°（靠近小鱼的左侧嘴角挑起），形成永久坏笑；暗酒红口腔内衬从口腔深处一直填到上下喙之间，避免穿帮；珊瑚色舌头按张开后的世界坐标建模，从下颚一路伸到喙尖外侧再向上卷起，正面、侧面和主视觉都能看到这截“油嘴滑舌”的舌头。下颚、口腔、舌头 100% 绑在 `jaw` 骨上，舌头会跟着下颚一起开合。
- **Wobble 的鳍肢与无缝肩部**：每侧鳍肢是一条 8 个控制点（肩 → 上臂 → 肘 → 前臂 → 手腕位 → 鳍尖）的 Catmull-Rom 椭圆截面扫掠体：肩膀厚 `0.150×0.210`、肘部外顶到 `x=±1.07` 并加宽到 `0.160×0.240`，回收到腰侧时厚度收到 `0.115`、宽度收到 `0.165`，最后两段继续收细到 `0.085×0.115` 和 `0.045×0.055`，末端压成圆润的扁平鳍尖按在衬衫腰侧。它不再作为独立物体存在：`build_character()` 把两只鳍肢网格并入 `Wobble_Body`，在两侧肩点（约 `x=±0.61, z≈1.94`）各加一个 `0.245×0.205×0.245` 的软垫椭球把肩头填成圆滑过渡，再用 **0.019 BU 体素 Remesh** 把躯干 + 双鳍肢 + 肩垫融合成一张连续封闭的黑色粘土皮（约 5.7 万顶点的主体）；融合后再叠一层很轻的手捏噪声，然后才并入领带。
- **Wobble 的肩部权重**：`rig_wobble._body_pairs()` 用每条鳍肢的 8 点样条中心线做最近点查询：距离在鳍肢局部半径 `1.45r` 以内时鳍肢影响为 1，到 `2.30r` 平滑衰减为 0；沿鳍肢弧长 `u` 在 `-0.08 → 0.28 BU` 内从躯干权重平滑过渡到 `flipper_*_upper`，再在弧长比例 `0.27–0.63` 间从 `flipper_*_upper` 过渡到 `flipper_*_lower`。躯干部分仍按 Z 高度在 `hips→spine→chest→neck→head` 间混合。权重不按 0.01 粗分桶，而是用 0.002 步长写入顶点组，并对身体 Armature 修改器打开 Preserve Volume；因此肩头在静止时完全无缝，抬肩 / 摆鳍时融合处像一整块粘土一样顺滑拉伸，不会出现缝隙或插接感。没有 `flip_s` 属性，也没有手掌 / 手套 / 手指 / 拇指与 `hand_*` 骨。
- **Wobble 的眼睛与绿色棉拖鞋**：大小眼是手捏椭球 + 压扁的深色瞳孔 + 小白高光点，外面扣一个带卷唇的粘土眼皮壳；绿色棉拖鞋由三件组成——青柠绿粘土鞋面（8 个截面放样、圆鼓鼓的鞋头）、深苔绿鞋底、鞋口卷环，整体按脚位旋转/缩放；鞋底顶点强制压到 z = 0。原先鞋面上的四个透气孔和可翻折鞋带属于视觉上多余的“小饰物”，已全部删除；鞋面颜色（`Clay_Clogs_Wobble_Lime`）和颗粒质感原样保留。
- **眼柄**：Catmull-Rom 样条扫掠管，半径从根部 0.23 逐渐收到 0.10，截面带轻微不规则。
- **眼球**：UV 球加非球面团块与表面噪声，略有不同的三轴半径和随机朝向。
- **雪人的弹珠眼与胡萝卜鼻**：眼睛是压扁的 UV 椭球（沿脸部法线短轴仅 `0.090`），球心沿法线向雪球内压 `0.037` 后再叠极轻表面噪声——不和雪球布尔或融合，也没有镜框 / 线迹，只靠低圆顶和自然弧形交界形成“半嵌在雪里”的效果；局部 (+X 横向、+Y 向上、+Z 法线) 基架先对齐脸表面法线，再绕法线滚 7°。黑曜石玻璃材质把宽噪声与细噪声相加后驱动一条窄银灰烟纹色带，再叠清漆高光。雪球噪声函数里所有 `ph` 谐波都取整数，避免 `0.5·ph` 这类项在 `ph=0/2π` 接缝处产生半周期相位跳变（否则会在侧面出现一条竖折痕）。
- **雪人圣诞帽（与身体 / 围巾分开建模）**：帽身复用 Snanta 的 `build_hat_cone()` 脊线扫掠器，沿 8 点空间曲线做平行传输椭圆截面，新增可选 `fold` 参数在帽身开始弯折处做一圈带相位变化的软捏褶；`hat_t` 顶点属性既记录帽檐到帽尖的弧长参数，也驱动 `hat → hat_pom` 的 smoothstep 权重。帽檐是粗细不均、略倾斜的手搓卷环，绒球是带团块噪声的独立椭球；三者均为独立网格，不加布尔、不并入雪球。
- **格子呢羊毛材质**：`scarf_studio.make_plaid_scarf_material()` 用两个自定义点属性 `plaid_u` / `plaid_v` 驱动横竖同套的锈红宽格、琥珀中格、深巧克力细线、双道奶白细条，再以 `sin(2π·26·(u+v))` 生成 26 肋斜纹，同时乘以颜色、驱动 Bump 高度；噪声扰动让格线略微手织歪斜，围裹环用整数 10 个循环无缝闭合并加轻微手织扰动，低频杂色 + 毛毡团块 + 185 尺度绒毛凹凸叠出羊毛呢的绒面感。
- **垂坠薄围巾与风摆权重**：围巾改用 `_build_scarf_band()` 沿 Catmull-Rom 曲线（`n_ref=+Z` 使宽面贴住雪人前表面，`display` 摆法用 `n_ref=+Y` 让宽面平躺）扫掠**超椭圆薄带截面**（`flat=0.80`，正面扁、四角圆），径向厚度减到 `0.112–0.122`（围裹环）与 `0.08–0.12`（尾巴），再沿长度叠加强度 `±10%` 的厚度波纹和 `±4%` 的边缘波浪，让带面有布料软褶而不是圆管感；前长尾的中心线按雪球表面 `y_front(x,z)` 逐点外移半厚 + 约 `0.007` 贴合胸口，从领口一路滑到 `z≈0.36` 自然下垂。顶点带 `scarf_s` 归一化弧长属性；骨链在内部关节处以 ±0.04 弧长窗口做 smoothstep 单位分解权重，所以 5 节长尾 + 4 节侧后尾弯折时像一条连续软布带。`scarf_wind_rotations()` 把“抬升 / 向外剥离 / 波动”都写成非负量（`puff = 0.5 + 0.5·sin(...)`），阵风再大也只会把围巾吹得更高、更横，不会把它反向压进雪球里。
- **简单雪景与飘雪**：`snow_scene_studio.py` 用高度场（雪毯）+ 半埋压扁椭球（雪堆）+ 递归裙边圆锥（云杉层与雪帽）拼出克制的冬日小景；所有雪材质共用冷白 `Set_Snow_Blanket`、冰蓝背景 `Set_Snow_Cyclorama` 与深云杉绿 `Set_Pine_Spruce`。`snow_fx.py` 的六角星雪花只做轻微发光和投影，在 `pose_frames` 上直接 K 位置与旋转并强制 `CONSTANT` 插值，保持和角色一致的定格节奏。
- **材质**：多层噪声混合的色斑 + 细颗粒，双层凹凸（手捏起伏 + 干粘土颗粒），高粗糙度、低高光、少量 sheen；Cycles + AgX。
- **灯光**：暖色大柔光主灯 + 冷色补光 + 暖轮廓光；暗炭色无缝背景，呼应原照片里的黑色桌面。

## 重新生成

需要项目本地 **Blender 5.2.6 LTS**（统一入口 `../blender/bin/blender`，见 `../blender/README.md`；带 Cycles、OpenImageDenoise；有 CUDA 时自动用 GPU，否则回退 CPU）。`make_sheets.py`、`make_stocking_sheets.py`、`make_squid_sheet.py` 和 `make_piano_sheet.py` 需要 Pillow。原 4.5 LTS 也兼容。

```bash
# 只重建并保存 .blend（Terry.blend / Pedro.blend / Terry_And_Pedro.blend）
../blender/bin/blender -b -P scripts/build_scene.py -- terry --render none
../blender/bin/blender -b -P scripts/build_scene.py -- pedro --render none
../blender/bin/blender -b -P scripts/build_scene.py -- duo --render none

# 重建 + 渲染主视觉与全部视图（单只约 35 秒，合影约 16 秒）
../blender/bin/blender -b -P scripts/build_scene.py -- terry --render all
../blender/bin/blender -b -P scripts/build_scene.py -- pedro --render all
../blender/bin/blender -b -P scripts/build_scene.py -- duo --render all

# Snanta 独立模型：重建 Snanta.blend + 渲染主视觉与五视图
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_snanta.py -- --render all
# 也可只预览：--render hero --test（半分辨率、低采样，写 renders/_test_snanta_*.png）

# Wobble 独立模型（含企鹅骨架 + 佩戴墨镜）：重建 Wobble.blend + 主视觉、五视图、摘镜版（约 45 秒）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_wobble.py -- --render all
# 也可只预览：--render hero --test（写 renders/_test_wobble_*.png）

# Pip 独立模型（含 24 骨骨架；默认摆照片里的坐姿；约 76 秒渲主视觉 + 四视图 + 8 张姿态表情图）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_pip.py -- --render all
# 也可只预览：--render hero --test（写 renders/_test_pip_hero.png）

# 独立墨镜道具：重建 Sunglasses.blend + 主视觉与四视图
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_sunglasses.py -- --render all

# 雪人独立模型（含 17 骨骨架、独立红圣诞帽与格子呢围巾；约 85 秒渲主视觉 + 特写 + 五视图 + 无围巾 / 无帽版 + 4 张风摆帧）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_snowman.py -- --render all
# 也可只预览：--render hero --test（写 renders/_test_snowman_hero.png）

# 独立围巾道具：重建 Scarf.blend + 主视觉与六张转面图（约 35 秒）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_scarf.py -- --render all

# 暗黑分身 Shadow 独立模型：重建 SnowmanDark.blend + 主视觉 / 特写 / 五视图（约 46 秒）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_snowman_dark.py -- --render all

# Coda 黏土钢琴鱿鱼独立模型：重建 Squid.blend + 8 张成品图（约 1 分钟）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid.py -- --render all
# 只重建 .blend / 快速预览 / 只重渲指定机位
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid.py -- --render none
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid.py -- --render test --views hero,top,closeup
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid.py -- --render all --views hero,suckers

# 把四视图拼成转面图（terry/pedro/snanta/wobble/pip/snowman/scarf/sunglasses_sheet.png 等）
python3 scripts/make_sheets.py
# 把 Coda 主视觉、细节和转面拼成总览图 renders/squid_sheet.png
python3 scripts/make_squid_sheet.py

# Coda 弹钢琴 Demo《Coda's Lemon Waltz》：只重建 Squid_Piano.blend（约 5 秒）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py
# 快速预览几个 pose（960×540 / 20 spp -> build/squid_piano/preview/）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode preview --poses 0,6,72,126,132,150
# 预览动画（1280×720 / 24 spp，带音轨 -> build/squid_piano/animatic/coda_piano_animatic.mp4）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode animatic
# 正式成片：可一次渲染 + 合成音轨（约 21 分钟），或分四段渲染后单独合成
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode final
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode final --range 0:40
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode final --range 41:81
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode final --range 82:121
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode final --range 122:161
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode encode
# 海报（pose 132）与 12 帧联系表；导出目录同时放音轨与海报副本
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_squid_piano.py -- --mode poster --pose 132
cp renders/coda_piano_poster.png exports/2026-coda-piano/coda_piano_poster.png
cp build/audio/coda_piano_wav.wav exports/2026-coda-piano/coda_piano_waltz.wav
python3 scripts/make_piano_sheet.py
# 只重生成音轨（build/audio/coda_piano_wav.wav；build 命令与成片编码也会自动重跑）
python3 scripts/make_piano_music.py

# 重建可复用资产库（含 set_snow_scene、char_snowman、char_snowman_dark、prop_scarf、char_snanta、char_wobble、char_pip、prop_sunglasses -> build/assets/*.blend）
# 只重建雪景布景 / 雪人 / 暗黑分身 / 围巾资产：
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_assets.py -- set_snow_scene char_snowman char_snowman_dark prop_scarf
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_assets.py

# 雪地风摆测试镜头（4 秒 animatic + 海报，导出到 exports/2026-snowman-breeze/；约 1 分 35 秒）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_breeze --render animatic --export

# 双子 Demo（戴红帽 / 格子呢围巾的可爱 Snowman + 暗黑 Shadow 同框；animatic 约 1 分 35 秒 + 1080p 海报约 25 秒）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_twins --render animatic --export
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_shot.py -- --shot s010_twins --render poster --quality final --frame 17
cp exports/2026-snowman-twins/s010_twins_poster.png renders/snowman_twins_hero.png
# 用 animatic 帧合成两张 8 帧联系表（exports/2026-snowman-*/s010_*_sheet.png）
python3 scripts/make_shot_sheets.py

# 先构建 .blend，再烘焙游戏用低模数据 -> dist/clay-snails-data.js
../blender/bin/blender -b -P scripts/export_game_assets.py
# 也可指定输出路径
../blender/bin/blender -b -P scripts/export_game_assets.py -- --out path/to/clay-snails-data.js
```

`build_scene.py` 选项：

- `--render none|hero|all`：`none` 只保存 `.blend`，`hero` 只渲染主视觉（默认），`all` 渲染主视觉 + 四视图。
- `--test`：半分辨率、低采样，输出 `renders/_test_*.png`，用于快速预览。
- `--no-save`：不保存 `.blend`，只渲染。

`build_snanta.py` 选项：`--render none|hero|all`（默认 `hero`）、`--test`、`--no-save`、`--out PATH`。产物：`Snanta.blend`、`renders/snanta_hero.png`、`snanta_front.png`、`snanta_threequarter.png`、`snanta_side.png`（头正面，展示帽尖歪向一侧与眼柄扇形）、`snanta_top.png`、`snanta_back.png`。

`build_wobble.py` 选项与 `build_snanta.py` 相同：`--render none|hero|all`（默认 `hero`）、`--test`、`--no-save`、`--out PATH`。产物：`Wobble.blend`（含 `Wobble_rig` 骨架和佩戴墨镜）、`renders/wobble_hero.png`、`wobble_front.png`、`wobble_threequarter.png`、`wobble_side.png`（企鹅短喙与卷舌侧影）、`wobble_top.png`、`wobble_back.png`，以及 `--render all` 额外生成的 `wobble_no_shades.png`（同一机位隐藏 `Wobble_Sunglasses_*`，展示无黑块的眼睛）。

`build_sunglasses.py` 选项同样是 `--render none|hero|all`（默认 `hero`）、`--test`、`--no-save`、`--out PATH`。产物：`Sunglasses.blend`、`renders/sunglasses_hero.png`、`sunglasses_front.png`、`sunglasses_threequarter.png`、`sunglasses_side.png`、`sunglasses_top.png`、`sunglasses_back.png`。

`build_snowman.py` 选项相同（`--render none|hero|all`、`--test`、`--no-save`、`--out PATH`）。产物：`Snowman.blend`（含 `Snowman_rig` 骨架）、`renders/snowman_hero.png`、`snowman_front.png`、`snowman_threequarter.png`、`snowman_side.png`、`snowman_top.png`、`snowman_back.png`、`snowman_closeup.png`、`snowman_no_scarf.png`（隐藏 `Snowman_Scarf_*`）、`snowman_no_hat.png`（隐藏 `Snowman_Hat*`），以及 `--render all` 额外生成的四张风摆帧 `snowman_wind_a/b/c/d.png`。

`build_scarf.py` 选项相同，产物：`Scarf.blend`（集合 `Scarf` + 骨架 `prop_scarf_rig` + `Studio`）、`renders/scarf_hero.png`、`scarf_front.png`、`scarf_threequarter.png`、`scarf_threequarter2.png`、`scarf_side.png`、`scarf_top.png`、`scarf_back.png`。

`build_squid.py` 选项：`--render none|hero|all|test`（默认 `hero`）、`--views view1,view2`（`hero,closeup,suckers,face,front,side,back,top,threequarter`）、`--test`、`--no-save`、`--out PATH`。产物：`Squid.blend`（集合 `char_squid` + 根空物体 `Squid_Root` + `Studio`，无骨架）、`renders/squid_hero.png`、`squid_closeup.png`、`squid_suckers.png`、`squid_face.png`、`squid_front.png`、`squid_side.png`、`squid_back.png`、`squid_top.png`；`--test` 写入 `renders/_test_squid_*.png`。

圣诞袜道具用另一个入口（自动验证不合格会以非零退出码中止）：

```bash
# 重建 + 渲染全部：两色主视觉与四视图单张、双袜合影、与蜗牛同框、剖切（约 1.5 分钟）
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_stockings.py -- all --render all
python3 scripts/make_stocking_sheets.py

# 只重建 / 渲染其中一项：plaid | pink | duo | props | cutaway
../blender/bin/blender -b --python-exit-code 1 -P scripts/build_stockings.py -- duo --render hero
```

`build_stockings.py` 选项：目标 `plaid | pink | duo | props | cutaway | all`（默认 `plaid`），`--render none|hero|all`（默认 `hero`），`--test`，`--no-save`。`all` 会把剖切/空心/礼物贴合验证结果写到 `stockings_specs.json`。

## 对象结构（.blend 内）

每个角色集合以空物体为根（`Terry` / `Pedro` / `Snanta` / `char_snanta_Root`），子物体：

- `*_Body` — 奶油色身体
- `*_Shell` — 赤陶 / 焦糖 / 肉桂色螺旋壳
- `*_EyeStalk_L`（角色左侧，+Y）、`*_EyeStalk_R`（角色右侧，-Y）
- `*_EyeBall_L`、`*_EyeBall_R`
- Snanta 另有 `Snanta_Hat`（红色帽身）、`Snanta_HatBrim`（白色卷边帽檐）、`Snanta_HatPom`（白色绒球）

材质独立命名（`Clay_Body_*`、`Clay_Shell_*`、`Clay_Eyes_*`、`Clay_Hat_*`），修改色带 / 粗糙度 / 凹凸强度即可整体调色。

相机：`Cam_Hero`（保存时的活动相机）、`Cam_Front`、`Cam_ThreeQuarter`、`Cam_Side_HeadOn`、`Cam_Top`、`Cam_Back`。

`Snanta.blend` 是独立模型（Snanta 集合 + Studio 灯光相机，无骨架）；可复用的 `build/assets/char_snanta.blend` 带骨架 `char_snanta_rig` 与全部子物体，命名规则和 Terry/Pedro 一致，因此现有动画片段可直接套用。`Snanta.blend` 与每个资产 `.blend` 的场景根属性、对象 / 网格 / 材质属性都带 `copyright` / `author` / `ip_owner` / `license` / `commercial_use` 字段，并内嵌 `COPYRIGHT` 文本块。

### Wobble（`.blend` 内）

- 根空物体 `Wobble` / `char_wobble_Root`（在原点），骨架 `Wobble_rig` / `char_wobble_rig`（25 根骨骼，见 `PRODUCTION.md`），45 个网格子物体。
- 身体与衣服：`Wobble_Body`（**身体 + 左右叉腰鳍肢 + 领带全部融合在同一个网格里**；材质槽 0 = `Clay_Body_Wobble_Charcoal`（身体与鳍肢），槽 1 = `Clay_Tie_Wobble_Satin`（领带）；对象清单里没有单独的领带或鳍肢物体）、`Wobble_Belly_L/R`（两块白色衬衫 / 肚皮贴片，仍只跟躯干权重）、`Wobble_FaceMask`（白脸罩）、`Wobble_Tuft_1..3`（呆毛）、`Wobble_Tail_0..2`（三瓣尾羽）。
- 五官：`Wobble_Eye_L/R`（眼白）、`Wobble_Pupil_L/R`、`Wobble_Glint_L/R`、`Wobble_Eyelid_L/R`（卷唇眼皮）、`Wobble_Brow_L/R`（一高一低的眉毛）。脸上没有黑色眼罩块。
- 企鹅嘴：`Wobble_Beak`（亮橙黄带钩上喙）、`Wobble_BeakLower`（亮黄橙下喙）、`Wobble_Mouth`（暗酒红口腔内衬）、`Wobble_Tongue`（珊瑚色舌头，卷到喙尖外）；后三者全部 100% 绑定 `jaw` 骨。`Wobble_Fish_Body` / `_TailUpper` / `_TailLower` / `_Eye` / `_Pupil` 五个网格绑 `fish` 骨，卡在左侧嘴角（想拿掉鱼可整组删除或隐藏）。
- 墨镜：`Wobble_Sunglasses_Rim_L/R`、`Wobble_Sunglasses_Lens_L/R`、`Wobble_Sunglasses_Temple_L/R`、`Wobble_Sunglasses_FrameBrowBar`、`Wobble_Sunglasses_FrameBridge`——8 个独立网格，全部 100% 绑定到 `glasses` 骨骼。想拍摘镜版就整组隐藏 / 删除，或反向旋转 `glasses` 骨把墨镜推上去；`Wobble_Sunglasses_*` 与独立道具 `Sunglasses_*` 是同一套几何。
- 腿脚：`Wobble_Leg_L/R`、`Wobble_ClogBody_L/R`（青柠绿拖鞋鞋面）、`Wobble_ClogSole_L/R`（苔绿鞋底）、`Wobble_ClogRim_L/R`（鞋口卷环）——每只鞋只剩这 3 个网格；原先的 `ClogVent_*`（透气孔小点）和 `ClogStrap_*`（鞋带）已删除。鳍肢没有独立网格（已并入 `Wobble_Body`），也没有 `HandPalm` / `HandFinger` / `HandThumb` 或任何手部网格、没有 `hand_*` 骨。
- 相机：`Cam_Hero`（活动相机）、`Cam_Front`、`Cam_ThreeQuarter`、`Cam_Side`、`Cam_Top`、`Cam_Back`。
- `penguin_akimbo` 动画片段（`assets/animations/clips.py`）专门调用 Wobble 的鳍臂、下颚、小鱼、墨镜、眼皮、眉毛与绿色棉拖鞋骨骼：左右摇摆、点地小跳、肘部交替外撑、下颚碎嘴开合（油嘴滑舌）、舌头随下颚甩动、小鱼甩尾、墨镜弹跳、眉毛起伏和一拍二的粘土眨眼。`char_wobble` 已链接进资产库，可通过 `build_shot.py` 的 library override 直接摆进镜头；用 `build_wobble.py` 单独重建时也会一并写入骨架与版权元数据。

### Pip（`.blend` 内）

- 根空物体 `Pip` / `char_pip_Root`（原点），骨架 `Pip_rig` / `char_pip_rig`（24 骨；`Pip.blend` 的第 1 帧烘焙了 `sit` 坐姿，`char_pip.blend` 保持站姿 rest 以便 `walk_ik` 直接驱动）。
- `Pip_Body`（躯干 + 左右鳍肢 + 肩部软垫 + 三瓣尾巴 + 尾根软垫经 0.015 BU 体素融合成一张连续黑粘土皮；肩部与尾根用 0.002 精度平滑权重，分别过渡到 `flipper_*` 与 `tail` 骨，摆动时不开裂）、`Pip_Belly`（白肚皮厚贴片，跟躯干链权重）、`Pip_FaceMask`（白脸罩，刚性跟 `head`）。
- 眼睛与眉毛：`Pip_Eye_L/R`（蛋壳白眼白）、`Pip_Iris_L/R`（深咖虹膜）、`Pip_Glint1_L/R` + `Pip_Glint2_L/R`（大小两颗白高光，跟 `iris_*`）、`Pip_Eyelid_L/R`（细炭黑眼皮边）、`Pip_Brow_L/R`（石板灰粘土眉毛，常驻并按表情抬压 / 倾斜）。
- 嘴：`Pip_Beak`（短钝橙上喙 → `beak`）、`Pip_BeakLower` / `Pip_Mouth`（下喙与暗红口腔 → `jaw`）。三瓣小尾巴已融合进 `Pip_Body`，由 `tail` 骨平滑带动。
- 独立腿脚：`Pip_Leg_L/R`（长橙腿根，埋入身体 → `leg_*`）、`Pip_Foot_L/R`（单独建模的三趾蹼脚 → `foot_*`）。
- 相机：`Cam_Hero`（活动相机）、`Cam_Front`、`Cam_ThreeQuarter`、`Cam_Side`、`Cam_Top`、`Cam_Back`。

### 雪人（`Snowman.blend` 内）

- 根空物体 `Snowman` / `char_snowman_Root`（原点），骨架 `Snowman_rig` / `char_snowman_rig`（17 根骨骼，见 `PRODUCTION.md`），12 个网格子物体。
- 雪球与五官：`Snowman_Body`（下雪球，软平底 → `body`）、`Snowman_Head`（上雪球 → `head`）、`Snowman_Nose`（胡萝卜鼻 → `nose`）、`Snowman_Eye_L/R`（沿用既有半嵌黑曜石玻璃弹珠 → `eye_L/R`）。
- 独立圣诞帽：`Snowman_Hat`（红色梨形软帽身，沿 `hat_t` 在 `hat` / `hat_pom` 间平滑权重）、`Snowman_HatBrim`（白色卷边帽檐，刚性 → `hat`）、`Snowman_HatPom`（白色绒球，刚性 → `hat_pom`）。整组 `Snowman_Hat*` 可一键隐藏 / 删除，与雪球和围巾完全分离。
- 独立围巾：`Snowman_Scarf_Wrap` + `Snowman_Scarf_WrapDrape`（刚性 → `scarf`）、`Snowman_Scarf_TailLong`（5 节骨链 `scarf_tail_01–05` 弧长权重）、`Snowman_Scarf_TailBack`（4 节骨链 `scarf_end_01–04`）。整组 `Snowman_Scarf*` 可一键隐藏 / 删除，材质 `Clay_Scarf_Plaid_Coral`（格子呢）。
- 相机：`Cam_Hero`（活动相机）、`Cam_Front`、`Cam_ThreeQuarter`、`Cam_Side`、`Cam_Top`、`Cam_Back`、`Cam_Closeup`（弹珠眼、胡萝卜鼻与格子呢围巾特写）；带帽雪人使用加高机位（`build_studio(scene, with_hat=True)`），Shadow 仍用原矮机位。

### 围巾道具（`prop_scarf`，`.blend` 内）

- `build/assets/prop_scarf.blend`：集合 `prop_scarf` + 根空物体 `prop_scarf_Root` + 骨架 `prop_scarf_rig`（10 骨：`scarf`、`scarf_tail_01–05`、`scarf_end_01–04`），4 个网格：`Scarf_Wrap`、`Scarf_WrapDrape`、`Scarf_TailLong`、`Scarf_TailBack`。
- 单摆（`placement='display'`）平铺在 `z=0`；根空物体带 `wearable_prop`、`worn_by=char_snowman`、`wind_clip=scarf_wind`、`rest_placement=display`、`wear_note` 元数据。独立 `.blend` 为 `Scarf.blend`（集合 `Scarf` + `Studio`，含 `Cam_ThreeQuarterLeft` 等展示相机）。
- 同一组骨骼名也存在于 `char_snowman_rig` 中，所以 `scarf_wind` 片段对两者通用。

### 墨镜道具（`prop_sunglasses`，`.blend` 内）

- `build/assets/prop_sunglasses.blend`：集合 `prop_sunglasses` + 根空物体 `prop_sunglasses_Root`，8 个网格：`Sunglasses_Rim_L/R`、`Sunglasses_Lens_L/R`、`Sunglasses_Temple_L/R`、`Sunglasses_FrameBrowBar`、`Sunglasses_FrameBridge`。
- 单摆时镜框底边落在 z = 0，镜腿向 +Y 弯曲上翘；根空物体带 `wearable_prop`、`worn_by = char_wobble`、`glasses_bone = glasses`、`wear_origin`、`wear_tilt_x_deg`、`wear_askew_y_deg` 元数据。独立 `.blend` 为 `Sunglasses.blend`（集合 `Sunglasses` + `Studio`）。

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

### Coda（`Squid.blend` 内）

- 集合 `char_squid`，根空物体 `Squid_Root`（原点）；26 个网格子物体——身体 `Squid_Body`（头 + 衣领收腰 + 长锥形外套膜）及其子物体：成对肉鳍 `Squid_Fin_L/R`、衣领 `Squid_Collar`、漏斗 `Squid_Funnel` + 深色管口 `Squid_FunnelOpening`、上下喙 `Squid_Beak_Upper` / `Squid_Beak_Lower`；眼睛 `Squid_Eye_L/R`、高光 `Squid_Glint_{L,R}_{1,2}`、腮红 `Squid_Blush_L/R`；以及 10 条各自独立、原点在根部的附肢 `Squid_Tentacle_01_front_right` … `Squid_Tentacle_08_side_right_front`（腕）+ `Squid_Tentacle_09_feeding_left` / `Squid_Tentacle_10_feeding_right`（触腕）。除身体专属部件挂在 `Squid_Body` 下，其余直接挂在 `Squid_Root` 下。
- 附肢自定义属性：`appendage_kind`（`arm` / `tentacle`）、`arc_length`、`base_radius`、`tip_radius`、`sucker_count`、`sucker_layout`（触腕另有 `club_start`）；吸盘杯合并进附肢网格（材质槽 1 = `Clay_Squid_SuckerCream`），上侧皮肤乳头起伏直接建在表面；身体 `Clay_Squid_ButterYellow`，附肢 `Clay_Squid_ButterYellow_Tentacle`，鳍 / 衣领 / 漏斗 `Clay_Squid_ButterYellow_Fin`，另有眼、高光、腮红、喙、漏斗内壁材质与色素细胞斑点。
- 无骨架；10 条附肢均已按独立对象组织，便于继续绑定或逐条摆姿势。
- 相机：`Cam_Hero`（活动相机）、`Cam_TentacleCloseup`、`Cam_SuckersMacro`、`Cam_Face`、`Cam_Front`、`Cam_Side`、`Cam_Back`、`Cam_Top`、`Cam_ThreeQuarter`。

### Coda 钢琴 Demo（`Squid_Piano.blend` 内）

- 场景 `CodaPiano`（1–324 帧 @ 24 fps，`pose_rate=12`，Scenes 仅此一个）。集合：`char_squid`（Coda —— `Squid_Body` 及其子物体鳍 / 衣领 / 漏斗 / 喙、`Squid_Eye_L/R`、`Squid_Glint_{L,R}_{1,2}`、`Squid_Blush_L/R` + 10 条形态键附肢 `Squid_Tentacle_01…10`）；`prop_piano`（`Piano_Root` 下 75 个对象：琴体、24 个琴键、节拍器、摆锤空物体 `Metronome_Pendulum`、圆凳、`Piano_Logo` 文字）；`clay_notes`（音符池，同形状对象共享网格、按需复制）；`Studio`（无缝影棚 + 5 盏面光 + `Cam_CodaPiano`，活动相机）。
- 附肢形态键（共 50 个）：演奏腕 01 `G4/A4/B4_up/down`；02 `D5/E5_up/down`；03 `Fs5/G5/A5/B5_up/down`；08 `C4/D4/E4/G4_up/down`；表演腕与长触腕 04–07 / 09–10 均持有 `sway_out` / `sway_in` / `cheer` / `tuck`。`Basis` 权重恒为 0；所有 F-Curve 为 CONSTANT 插值。
- 琴键对象：`Piano_Key_<Pitch>`（如 `Piano_Key_C4`、`Piano_Key_Fs5`），自定义属性 `pitch` 与 `kind`（`white` / `black`），原点在键尾铰链；`rotation_euler.x` 为下压通道。
- 音符对象：`Coda_Note_<kind>_<n>`（`quarter` / `eighth` / `beamed`），`hide_render` + `location` / `rotation_euler` / `scale` 关键帧逐 pose 切换。
- 相机：`Cam_CodaPiano`（活动相机，50.5 mm，f/8，`CAM_START = (3.86, −12.55, 3.92)` → `CAM_END = (3.22, −11.55, 3.70)`，目标 `(0.10, −0.15, 1.88)` → `(0.12, −0.15, 1.86)`，带 boil）。
- 元数据：场景自定义属性 `project` / `film = 2026-coda-piano` / `demo` / `music` / `pose_rate`，场景、Coda 根、钢琴根以及 `char_squid` / `prop_piano` / `clay_notes` 集合内的对象、网格与材质均盖 `COPYRIGHT` 元数据（`asset_id='Squid_Piano'` / `Squid` / `Piano` / `ClayNotes`）。

## 游戏用低模导出

`scripts/export_game_assets.py` 会打开生成的 `Terry.blend` / `Pedro.blend`，按部件减面并烘焙成 base64 打包的紧凑网格（每只约 6,100 顶点 / 12,200 三角面；壳 6,500、身体 3,200、眼柄各 750、眼球各 500 面），输出 `dist/clay-snails-data.js`，供 Three.js 端以粘土定格动画质感加载使用。

数据格式：每个 part 的 blob 依次为 `uint32 vertexCount`、`uint32 indexCount`、`float32 xyz` 顶点位置（Blender x,z,-y；脚底 y=0、XZ 居中）、`uint16` 三角面索引。
