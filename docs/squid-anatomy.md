# 鱿鱼（squid）生理结构研究 · Coda 物种更正

> 结论：**Coda 是鱿鱼（squid，十腕类 Decapodiformes），不是章鱼（octopus）**。
> 鱿鱼共有 **10 条附肢 = 8 条腕（arms）+ 2 条触腕（feeding tentacles）**，而不是章鱼的 8 条腕。
> 本文整理真实鱿鱼的外形与可建模特征，并逐项对应到 `Squid.blend` / `scripts/build_squid.py` 的实现。
> 研究日期：2026-12-31。

## 1. 一句话解剖学

鱿鱼身体分为三段：**外套膜（mantle，长锥形肌肉囊，后尖端带一对肉鳍）**、**头部（head，带一对大眼睛）**、**围在口周围的 10 条附肢（8 腕 + 2 触腕）**；腹侧另有一根可喷水的**漏斗（funnel / siphon）**，口中央有一对鹦鹉喙状的**角质喙（beak）**，皮肤里有**色素细胞（chromatophores）**，体内有一片几丁质**内壳（gladius / pen）**。

## 2. 证据与来源

| # | 来源 | 关键事实 |
|---|---|---|
| 1 | Wikipedia, *Squid*（<https://en.wikipedia.org/wiki/Squid>） | "a mollusc with an elongated soft body, large eyes, eight arms, and two tentacles"；两条长触腕抓取猎物、八条腕抱住并控制；体内只有羽毛状几丁质内壳 gladius / pen；喙切碎食物；喷水推进。 |
| 2 | Lander University Invertebrate Anatomy, *Lolliguncula brevis*（<https://lanwebs.lander.edu/faculty/rsfox/invertebrates/lolliguncula.html>） | 十腕类共 **10 条附肢**：8 条较短的 arm（每条沿内侧有 **2 排吸盘**）+ 2 条长得多的 tentacle；tentacle 可收缩，末端膨大为 **club**，club 上有 **4 排吸盘**，除 club 外触腕没有吸盘；头部着生 10 条附肢与一对大眼；漏斗位于头的腹侧中线；内脏隆起是长锥形外套膜，后尖端有一对侧鳍；外套膜游离前缘为 collar / skirt；口位于腕环中央，具鹦鹉喙状上下颚；真皮中有含不同色素的 chromatophores。 |
| 3 | Te Papa, *The body of the colossal squid*（<https://tepapa.govt.nz/digital-museum/explore-digital-museum/colossal-squid/anatomy-colossal-squid/body-colossal-squid>） | 三大体部：mantle and fin、head、circle of arms and tentacles；成对尾鳍附着于外套膜后部，多数鱿鱼用来转向；漏斗是外套膜腹面的肌肉管，负责呼吸水流、排泄与喷水推进；色素细胞赋予肤色；内壳 gladius 由几丁质构成。 |
| 4 | NOAA, *Squidology*（<https://repository.library.noaa.gov/view/noaa/42224/noaa_42224_DS11.pdf>） | Arms = 8 条短腕；Tentacles = 2 条长触腕，像"手臂"一样工作；喙在腕的包围之中。 |
| 5 | Hopkins Marine Station / NOAA, *Humboldt Squid External Anatomy*（<https://gillylab.stanford.edu/sites/g/files/sbiybj20896/files/media/file/squids4kidsdgigasanatomy_0.pdf>） | 外形标注：fins、mantle、arms、tentacle、beak、funnel/siphon、eye（腹面观）。 |
| 6 | Smithsonian Ocean, *How Big is the Giant Squid?*（<https://ocean.si.edu/ocean-life/invertebrates/giant-squid>） | 所有鱿鱼共同特征：两只眼、喙、八条腕、两条取食触腕、一根漏斗。 |

术语说明：日常英文 / 中文里常把 10 条附肢都叫 "tentacles / 触手"，但动物学上只有 2 条是真正的 **tentacles（触腕）**，其余 8 条是 **arms（腕）**。本项目的对象命名 `Squid_Tentacle_01…10` 沿用"触手"这一通俗说法，其中 01–08 是腕、09–10 是触腕，对象自定义属性 `appendage_kind` 明确区分 `arm` / `tentacle`。

## 3. 真实结构 → Coda 模型映射

| 解剖结构 | 真实鱿鱼（证据） | Coda 模型实现（`Squid.blend`） |
|---|---|---|
| **10 条附肢 = 8 腕 + 2 触腕** | 十腕类：8 arms + 2 tentacles（来源 1/2/4/6） | `Squid_Tentacle_01…08`（腕）+ `Squid_Tentacle_09_feeding_left` / `10_feeding_right`（触腕），共 10 个独立网格对象，各自原点埋在根部 |
| **腕（arms）** | 较短；绕口排列；每条腕内侧有 2 排吸盘（来源 2） | 01–08 根部仍在 `z=0.80`、半径 `0.38 BU` 的环形口周（兼容钢琴指法）；弧长 `1.74–2.27 BU`；吸盘布局改为「大部分内侧 2 排交错 → 尖端单排」，静置共 187 个吸盘杯 |
| **触腕（feeding tentacles）** | 比腕长得多；可收缩；长而光滑、除末端外无吸盘；末端膨大为 club，有 4 排吸盘；位于第 3、4 对腕之间的腹侧（来源 2/4） | 09 / 10 号：弧长 `3.43 / 3.53 BU`（约为腕的 1.7–1.9 倍）；根部位于 ±X 两侧（约 6° / 174°），介于 03/04 与 08/07 腕根之间；细长光滑腕柄（无吸盘）→ 末 24% 为扁平的披针形 **club**（截面 `rd=0.66, rw=1.22`），其上 4 排小吸盘（±33°、±11°），静置各 100 / 104 个吸盘杯；共 204 个 |
| **头部（head）** | 独立的短头段，着生 10 条附肢与一对大眼睛（来源 2/3） | 身体放样下段 `z 0.56–1.14`：圆润头段，一对黑炭色椭圆眼 `Squid_Eye_L/R`（`cx=±0.242, cz=0.955`）带暖白高光，杏色腮红；10 条附肢根部围绕口周 |
| **角质喙（beak）** | 位于腕环中央、口内的一对鹦鹉喙状颚片，褐色几丁质（来源 1/2） | `Squid_Beak_Upper` / `Squid_Beak_Lower`：深胡桃褐色黏土小喙，位于头部前下方、腕环中央（`y≈-0.36…-0.49, z≈0.66…0.76`），材质 `Clay_Squid_ChitinBeak` |
| **漏斗 / 虹管（funnel / siphon）** | 位于头腹侧 / 外套膜口腹侧中线的肌肉管，用于喷水推进、呼吸水流与排泄（来源 2/3/6） | `Squid_Funnel`：从衣领下方沿腹侧（即角色正面）向前伸出的短喇叭状黏土管，末端外翻；`Squid_FunnelOpening`：管口内凹的深色开口，材质 `Clay_Squid_FunnelDark` |
| **套膜（mantle）** | 长而呈圆锥 / 子弹形的肌肉囊，包裹内脏，后尖端收尖（来源 2/3） | 身体放样中上段 `z 1.18–3.345`：长锥形外套膜，最宽在 `z≈1.85`（半宽 `0.578 BU`），向尖端逐渐收细，轻微后仰；取代了旧章鱼版的矮胖球囊 + 尖兜帽 |
| **外套膜口 / 衣领（collar / skirt）** | 外套膜游离前缘，围在颈部（来源 2） | 颈部 `z 1.14` 处收腰 + 独立黏土卷边环 `Squid_Collar`（椭圆环管，半径约 0.043 / 0.050 BU），像一圈软陶领口 |
| **成对肉鳍（fins）** | 附着于外套膜后尖端的一对侧鳍，薄片状肌肉，用于转向与低速推进（来源 2/3） | `Squid_Fin_L` / `Squid_Fin_R`：从外套膜上部两侧向外下方扫出的圆润披针形黏土鳍翼；有厚度、软陶不圆度与色素斑点 |
| **色素细胞（chromatophores）** | 真皮里的色素囊，可呈黄、橙、红、褐等色，使体表呈斑点状（来源 2/3） | 身体 / 附肢 / 鳍的黏土材质里加入 Voronoi 点状遮罩（琥珀橙 `#DE8A0E`），叠在原有奶油黄手揉色斑上，模拟稀疏的色素斑点 |
| **内壳（gladius / pen）** | 体内几丁质羽状内壳，支撑外套膜（来源 1/3） | **内部结构，不建模**；仅写入场景说明与本文档（外观上不可见） |
| 鳃、心脏、墨囊、生殖腺等 | 内脏团位于外套膜腔内（来源 2/3） | 不建模（本模型为外观角色） |

**静置规模**（`build_squid.py` 构建）：26 个网格对象（身体、2 眼、4 高光、2 腮红、2 鳍、衣领、漏斗、漏斗口、2 喙片、10 条附肢），**150,956 顶点 / 155,736 面**；包围盒约 `x∈[-2.31, 2.33]`、`y∈[-1.72, 1.65]`、`z∈[0.02, 3.35]` BU（≈ 46 × 34 × 33 cm）。全身 **391 个吸盘杯** = 8 腕 187 + 2 触腕 club 204。

## 4. 艺术取舍（保留 Coda 的可爱与粘土风格）

- **拟人直立姿势**：真实鱿鱼多水平游动（外套膜尖端朝后）；Coda 作为角色保持直立，外套膜尖端朝上，因此"后尖端肉鳍"位于头顶两侧，"腹侧漏斗"位于正面。
- **大眼睛前移**：真实鱿鱼眼睛位于头部两侧；为了镜头表情与粘土玩具的可爱感，眼睛仍放在头部偏前侧（但仍在头段上、腕环上方）。
- **体色**：保留参考玩具的柠檬黄 `#F6D011` 与奶油色吸盘，而不是写实的红褐 / 粉褐鱿鱼色；色素细胞用琥珀橙小点表现。
- **触腕姿态**：静置模型中两条触腕向外扫出并上卷、把 club 举到镜头前展示 4 排吸盘（真实鱿鱼常把触腕收在腕间囊内）；钢琴 Demo 里 09 / 10 作为两条随小节舞动的长飘带，不参与按键。
- **比例**：鳍略放大、喙略缩小以适配 Q 版比例；不区分雌雄 / 无茎化腕（hectocotylus）。

## 5. 与旧版（章鱼）的差异清单

| 项 | 旧版（误作章鱼） | 新版（鱿鱼） |
|---|---|---|
| 附肢数 | 8 条触手 | **10 条 = 8 腕 + 2 触腕** |
| 身体轮廓 | 矮胖球囊 + 尖兜帽（`z 0.32–3.00`） | 头段 + 收腰衣领 + 长锥形外套膜（`z 0.56–3.35`） |
| 肉鳍 | 无 | 外套膜上部成对鳍翼 `Squid_Fin_L/R` |
| 漏斗 | 无 | 腹侧喇叭状漏斗 + 深色管口 |
| 衣领 | 无 | 颈部卷边环 `Squid_Collar` |
| 喙 | 无 | 上下颚小喙 `Squid_Beak_Upper/Lower` |
| 吸盘布局 | 8 条全是「2 排 → 1 排」，共 227 杯 | 8 腕「2 排 → 1 排」187 杯；2 触腕仅 club 4 排 204 杯；共 391 杯 |
| 色素细胞 | 无 | 黏土材质琥珀橙斑点 |
| 文件 / 命名 | `Octopus.blend`、`Octopus_*`、`char_octopus` | `Squid.blend`、`Squid_*`、`char_squid` |
