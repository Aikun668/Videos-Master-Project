# s20_22 简报（镜头 20–22，70.52–85.92）

本文件由主会话从分镜、风格定稿、逐字时间和共用模块里摘出，**写代码只看这一份**。
需要细节时再按需打开 s17_19.py / s23_25.py 的对应函数，不要通读。

## 1. 风格定稿（用户已确认）
# 别盯着空白干瞪眼 · 风格定稿

2026-12-14 用户确认。下一步用 `pixel-video-storyboard` skill 出完整动态分镜时，以本文件为全片风格输入。

预览：`视频/输出/风格预览/`（A 空白、B 看个一百套、C 天花板与标杆三张单帧，加 42–57 秒动态样片）。
预览脚本：`scripts/preview/`（`style_frames.py` 单帧，`clip_look.py` 样片，`sprites.py` 读取 IP 素材）。

## 一句话

**画面本身就是"空白"，人物看得越多，这个世界就越满。**

## 不要什么

- 不做《为什么而燃烧2.0》那种一个人在深夜里、靠动效来回演的样子。那样太单调。
- 不做《沉思录》那样从头静到尾。这篇偏思考，但情绪是一路往上走的。
- 人物不站着不动。每一句都要有符合稿意的动作。

## 全片主线：空白房间 → 画廊

| 段 | 时间 | 世界的状态 | 色调 |
|---|---|---|---|
| ① 卡住 | 0–35s | 想法、文件夹、个人网站，越做越空 | 深夜冷色，屏幕和白纸的光刺眼 |
| ② 想明白 | 35–47s | 冷灰的房间里一块巨大的空白画布，只有一个光标在闪 | 冷灰、低饱和、大面积留白 |
| ③ 论证"看" | 47–90s | 画布化成整面墙。墙上的画框越来越多：房子、示范、情侣 | 爆开后转暖，色彩丰富 |
| ④ 看最好的 | 90–117s | 天花板被顶上去，高处挂着最好的作品；自己的作品挂进同学的那一排，一下子显得普通 | 暖、开阔 |
| ⑤ 小行动 | 117–133s | 回到空白画布前，旁边钉着三张参考，落下第一笔 | 暖 |

三个例子都放进同一个画廊世界，不各开一个场景。墙上画框可以是房子、示范、情侣，或者同学的作品。

## "看"字卡点：全片统一的签名动效

用户确认：**"看"是全片最重要的字，动作和镜头必须卡在这个字的起点上。** 稿子里一共出现 13 次（包括"见"）：

| 时刻 | 上下文 | 力度建议 |
|---|---|---|
| 52.29 | 就先去**看** | 中：取景框砸下，镜头推近 |
| **53.21** | **看**个一百套 | **全片最强**：镜头猛拉开，一百套从中心炸开，0.3 秒铺满墙，震屏，白闪一帧 |
| 55.00 | **看**够了 | 中：取景框定格，金色闪一下 |
| 63.82 | 示范给模型**看** | 中 |
| 66.40 | 给它**看**的是什么 | 弱 |
| 72.68 | **看**得够多 | 中 |
| 80.92 | 多**看**个几对情侣 | 中 |
| 88.72 | 只能**看**出来 | 中 |
| 90.76 | 而且要**看**最好的 | 强（开启第④段） |
| 92.54 | 你**见**过的天花板 | 中（镜头往上摇） |
| 108.40 | **看**完同学们 | 中 |
| 110.84 | 再**看**自己的 | 中（反向：取景框落到自己作品上，颜色变灰） |
| 125.16 | 每个**看**十分钟 | 中 |

统一的语法：
- **红色取景框**（四个角）从 1.9 倍大小砸到目标上，0.16 秒回弹到位。
- **镜头**与取景框同时提前 0.16–0.24 秒起步，在字起点到位，缓出（53.21 例外：字前 1 帧起步，expo 缓出）。
- **人物视线**跟着取景框走，头转向取景框那一侧。
- **音效**：快门咔哒，比字早 1 帧。53.21 那一下再叠低频下沉和吸气式的起势。

## 人物

- IP 正式素材库原样使用。大小不限，以能看清动作为准（样片里用了 2 倍）。
- 动作跟着稿意走，样片里已经验证过的对应关系：
  - 没有任何参照：左看、右看
  - 没有依据：思考，头顶冒问号
  - 哪一步都不敢迈：往前迈一步，又缩回来，摇头
  - 访谈：转身面向画布
  - 看个一百套：被吓得一跳，头跟着取景框左右扫
  - 自然就懂了：转回正面，头顶亮灯泡，点头

## 镜头与节奏

- 跟着"看"推近拉开，其余时间缓推，不空着不动。
- 每段一个强卡点，其余用弱音效。强卡点：没有然后了、空白、**看个一百套**、天花板、抬高了。
- 轻笑点只留两三处，比如文件夹积灰、"自我感动"冒出小光环。

## 美术

- 逻辑画布 480×270，整数 4 倍最近邻放大到 1920×1080，30fps。
- 调色板：沿用 IP 素材库的 10 色，加上暖墙 `#f8efdb`、木地板 `#d9c49a`，以及房子的彩色系（红 `#f04438`、蓝 `#3b6fd8`、绿 `#39b36b`、粉 `#ff8fb1`、青 `#2bb3a3`、紫 `#8c6bd9`）。
- 访谈嘉宾按用户提供的截图做像素 Q 版半身像，放在"视频通话"分屏卡片里（`scripts/preview/guests.py`，预览 `访谈嘉宾_像素肖像.png`）：
  - 左 **邵**：厚刘海斜盖额头、表情平静、白色 polo、白色有线耳机、面前黑色播客话筒、深色录音间。
  - 右 **孙**：短发圆脸、咧嘴大笑、黑 T（不画品牌字样，换成抽象白纹）、白色耳机、黑色电竞椅、白墙；说话时绿框。
  - 节奏：「孙」47.68 弹出孙，「邵」48.44 弹出邵；「访谈」孙开口、绿框亮；「聊」49.64 孙头顶气泡里冒出一栋小房子；「如」50.61 卡片下沉收起，房子从气泡飞到画布上，「买」51.17 落定，成为后面一百套里的第一套。
  - 镜头：访谈期间推进通话卡片，人物出画；房子飞出时拉回全景，人物入画。


## 2. 分镜：全片通用规则
### "看"字签名动效（全片统一语法）

稿子里一共出现 13 次（包括"见"）。每次都用同一套语法，力度分强、中、弱三档：

| 组件 | 规则 |
|---|---|
| 红色取景框 `viewfinder` | 四个 L 形角，2 像素粗，红 `#f04438`。从目标外接框的 1.9 倍大小砸到 1.0 倍，0.16 秒，ease-out。**落到 1.0 倍的那一帧就是字的起点**。弱档只缩到 1.4 倍。 |
| 镜头 | 与取景框同时起步，提前 0.16–0.24 秒（按 skill 倒推），**在字起点到位**（ease-out）。唯一例外是 53.21：从字前 1 帧起步，expo 缓出 0.20 秒，前 2 帧就走完八成。 |
| 人物视线 | 头转向取景框所在的一侧。取景框在人物右边就用 `view-rear-quarter`，在左边用它的镜像，正前上方用 `view-back`。 |
| 音效 | `sfx_shutter` 比字早 1 帧。强档叠 `sfx_riser` 和 `sfx_boom`（只用于 53.21），或者叠 `sfx_whoosh_up`。 |

| 时刻 | 字 | 镜头 | 力度 |
|---|---|---|---|
| 52.29 | 就先去**看** | 15 | 中 |
| **53.21** | **看**个一百套 | 16 | **最强** |
| 55.00 | **看**够了 | 16 | 中 |
| 63.82 | 示范给模型**看** | 18 | 中 |
| 66.40 | 给它**看**的是什么 | 19 | 弱 |
| 72.68 | **看**得够多 | 21 | 中 |
| 80.92 | 多**看**个几对情侣 | 22 | 中 |
| 88.72 | 只能**看**出来 | 23 | 中 |
| 90.76 | 而且要**看**最好的 | 24 | 强 |
| 92.54 | 你**见**过的天花板 | 25 | 中 |
| 108.40 | **看**完同学们 | 28 | 中 |
| 110.84 | 再**看**自己的 | 28 | 中（反向：落到自己的作品上） |
| 125.16 | 每个**看**十分钟 | 31 | 中 |

### 调色板

各场景只取自己用到的那几种颜色，每个场景不超过 16 色。

| 组 | 用途 | 色值 |
|---|---|---|
| IP 素材库原色（不改） | 描边、头发、阴影、肤色、白、红、橙、深橙、衣服、浅蓝 | `#18181b` `#dedde1` `#a6a5ae` `#ffe078` `#ffffff` `#f04438` `#f4a33e` `#de813b` `#39393f` `#9cd4f5` |
| 夜（①） | 夜深蓝、夜蓝、月光、屏幕冷白 | `#1b2240` `#2b3a66` `#cfe3ff` `#eef6ff` |
| 冷灰房间（②） | 墙、地、线、画布投影 | `#e9e7e1` `#dcd9d1` `#c9c5bb` `#d3d0c7` |
| 暖画廊（③–⑤） | 暖墙、木地板、地板线、画框底 | `#f8efdb` `#d9c49a` `#b89f70` `#fff8ea` |
| 彩色系（画框、房子、作品） | 红、蓝、绿、粉、青、紫、金 | `#f04438` `#3b6fd8` `#39b36b` `#ff8fb1` `#2bb3a3` `#8c6bd9` `#ffe078` |
| 褪色、灰世界 | 失色的作品、过去的自己 | `#6b6b73` `#c4c4ca` |
| 访谈卡片 | 见 `scripts/preview/guests.py` 的 `PAL` | — |

### 统一构图

- **人物 `hero`** 默认 2 倍像素，水平居中（x≈50%）。房间场景的脚底在逻辑 y=228，地面线在 y=214。
- **空白画布 `canvas_blank`**：外框约占画面宽 68%、高 69%（逻辑 78,14 – 402,200），下面有两根画架腿。
- **画廊墙 `gallery_wall`**：10 列 × 10 行画框网格，每格 39×20 逻辑像素，左上角在 (46, 8)。镜头 16 的一百套房子就是这张网格。
- **天花板房间**（镜头 25）：左墙内侧是身高尺，新天花板梁在 y≈22，旧天花板在 y≈150。
- 双人对比镜头（19、26）用居中竖线分屏，左右各一个世界，人物缩到 1.5 倍。

### 图层顺序（后 → 前）

`bg`（墙、天空、夜色）→ 房间结构（窗、天花板、身高尺）→ `canvas_blank` / `gallery_wall` 和画框 → 大道具（床、桌、显示器、服务器、画架）→ 人物接地影 → 人物、`bot`、访谈卡片 → 手持道具（卡片、画笔、便签本）→ 叠加符号（`viewfinder`、气泡、红叉、灯泡、光环、`lens_gold`）→ 粒子（灰尘、闪光、纸屑）→ 屏幕空间 UI（计数器）→ 白闪 → 字幕


## 3. 分镜：镜头 20–22（设计依据）
### 镜头 20 · 70.52–72.44　人其实也是一样

- **作用**：把机器人的道理转到人身上。
- **景别 / 构图**：分屏收回，回到单个场景。镜头平移，`bot` 和 `hero` 一左一右并排。
- **素材清单**：`bot` `hero`（`view-left` `view-right` `base-nod`）
- **动作时间轴**（局部 = 全局 − 70.52）：

  | 元素 | 开始 | 结束 | 动作 | 缓动 |
  |---|---|---|---|---|
  | 分屏 | 0.08 | 0.28 | 「人」：分屏线收回，左半屏滑出 | ease-in-out |
  | `bot`、`hero` | 0.36 | 0.80 | 「其实也是」：两者互相转向对方 | 硬切 |
  | `bot`、`hero` | 0.88 | 1.00 | 「一样」：同时点头，「样」1.00 点到最低点 | — |

- **运动约束**：两者点头的幅度和时刻完全一致。
- **音效与卡点**：

  | 时刻 | 锚定的旁白字 | 动作关键帧 | 音效 ID | 层级 | 说明 |
  |---|---|---|---|---|---|
  | 71.49 | 样 71.52 | 同步点头 | `sfx_pop`（两声叠一下） | 弱 | — |

- **与上一镜头的衔接**：右半屏的机器人直接保留下来。


### 镜头 21 · 72.44–80.08　看得够多，你才开始分清

- **作用**：看多了，才分得清真好、凑合，和你真正要的。
- **景别 / 构图**：甩回房子墙，再沿长墙快速平移（墙上混挂着房子、示范卡和各种作品），最后停在一段混合的墙前。人物在墙下。
- **素材清单**：`gallery_wall` `viewfinder` `sticker_star` `stamp_meh` `pin_red` `hero`（`walk-right` `view-back` `view-rear-quarter`）
- **动作时间轴**（局部 = 全局 − 72.44）：

  | 元素 | 开始 | 结束 | 动作 | 缓动 |
  |---|---|---|---|---|
  | 镜头 | 0.00 | 0.24 | 「看」0.24：从机器人那边甩回房子墙并落定 | ease-out |
  | `viewfinder` | 0.08 | 0.24 | 砸在墙上一格 | ease-out |
  | 镜头 | 0.48 | 0.96 | 「得够多」：沿长墙快速平移约 400 逻辑像素（几十个画框掠过） | ease-in-out |
  | `hero` | 0.48 | 1.16 | 跟着往右走，停下 | 线性 |
  | `sticker_star` `stamp_meh` `pin_red` | 1.72 / 1.88 / 2.04 | — | 「分清」：三个标记图标依次弹到人物头顶 | ease-out |
  | `sticker_star` | 3.44 | 3.56 | 「真」：飞出贴到一幅很好的作品上 | ease-out |
  | `stamp_meh` | 4.48 | 4.60 | 「凑」：盖到一幅平平的作品上 | ease-out |
  | `pin_red` | 5.96 | 6.28 | 「真正」：飞向一幅特别的作品，「要」6.28 按下，那幅画暖光亮起 | ease-out |
  | `hero` | 6.28 | 6.56 | 小跳一下（上抬 3 像素） | 正弦 |

- **运动约束**：
  - 三个标记全片固定含义：金星 = 真好，灰"~" = 凑合，红图钉 = 你真正要的。
  - 贴纸从人物头顶飞向画框，不凭空出现在画框上。
- **音效与卡点**：

  | 时刻 | 锚定的旁白字 | 动作关键帧 | 音效 ID | 层级 | 说明 |
  |---|---|---|---|---|---|
  | 72.65 | 看 72.68 | 甩镜头落定 | `sfx_shutter` | 中 | — |
  | 72.92–73.40 | 得够多 | 快速平移 | `sfx_whoosh_in` | 弱 | — |
  | 74.13 / 74.29 / 74.45 | 分 清 | 图标弹出 | `sfx_pop` | 弱 | −20 dB |
  | 75.85 | 真 75.88 | 金星贴上 | `sfx_sparkle` | 弱 | — |
  | 76.89 | 凑 76.92 | 灰章 | `sfx_stamp`（闷） | 弱 | — |
  | 78.69 | 要 78.72 | 图钉按下 | `sfx_pin` | 中 | 本镜头重拍 |

- **与上一镜头的衔接**：72.44 在停顿里起甩，甩镜头本身就是转场，不做硬切。


### 镜头 22 · 80.08–85.92　多看几对情侣

- **作用**：恋爱也一样，看得多才知道自己想要什么关系。
- **景别 / 构图**：画廊墙上的一段情侣画（3 列 × 2 行，6 幅）。人物先正面对着镜头说话，然后回身看墙。
- **素材清单**：`couple_frames` ×6 `viewfinder` `pin_red` `hero`（`base-gesture` `view-back` `base-think` `walk-right`）
- **动作时间轴**（局部 = 全局 − 80.08）：

  | 元素 | 开始 | 结束 | 动作 | 缓动 |
  |---|---|---|---|---|
  | `hero` | 0.08 | 0.60 | 「你想」：正面，`base-gesture` | — |
  | 镜头 | 0.60 | 0.84 | 「看」0.84：推近到情侣画墙 1.5 倍 | ease-out |
  | `viewfinder` | 0.68 | 0.84 | 落到第 1 幅（吵架） | ease-out |
  | `viewfinder` | 1.20 / 1.36 / 1.56 | — | 「几」「对」「情」：依次扫到第 2、3、4 幅 | ease-out |
  | `couple_frames` | — | — | 每幅只在被框住时开始播自己的循环，框走后停在当前帧 | — |
  | 镜头 | 2.60 | 2.90 | 拉回 1.0，人物入画 | ease-in-out |
  | `hero` | 2.68 | 3.44 | 「你是不是才知道」：`base-think` | — |
  | `hero` | 3.72 | 4.60 | 「什么关系」：走到合撑一把伞的那幅画下 | 线性 |
  | `pin_red` | 4.60 | 4.72 | 「要」4.72：钉在合伞那幅画上，画暖光亮起 | ease-out |

- **运动约束**：
  - 情侣画里的小人不能用 IP 形象，只用通用小人。
  - 红图钉和镜头 21 用同一个素材、同一个含义。
- **音效与卡点**：

  | 时刻 | 锚定的旁白字 | 动作关键帧 | 音效 ID | 层级 | 说明 |
  |---|---|---|---|---|---|
  | 80.89 | 看 80.92 | 取景框落定 | `sfx_shutter` | 中 | 本镜头重拍 |
  | 81.25 / 81.41 / 81.61 | 几 对 情 | 扫视 | `sfx_blip` | 弱 | −20 dB |
  | 84.77 | 要 84.80 | 图钉 | `sfx_pin` | 弱 | −16 dB |

- **与上一镜头的衔接**：同一面墙平移过来。


## 4. 素材总表里本段用到的行
### 全片素材总表

**人物**（正式素材库 `素材库/IP人物/`，原样使用）

| `hero` | IP 人物，扮演旁白里的"你" | `view-front` `view-left` `view-right` `view-back` `view-left-quarter` `view-right-quarter` `view-rear-quarter` · `base-idle` `base-talk` `base-blink` `base-nod` `base-shake` `base-gesture` `base-point` `base-walk` `base-think` `base-surprise` · `walk-left` `walk-right` `walk-back` `turn-left` `turn-right` `turn-back` `sit` | 1 |
| `viewfinder` | 红色取景框，见签名语法 | 砸下、扫视、金色闪 | 15 |
| `bot` | 方块小机器人：浅灰身体、蓝色屏幕脸、天线顶端红灯、胸口有旋钮、底部两只轮子，约为 `hero` 身高的 0.8 倍，同一套描边 | 滚动、看、画、点头、旋钮转一格 | 17 |
| `sticker_star` `stamp_meh` `pin_red` | 金星贴纸（真好）、灰色"~"章（凑合）、红图钉（你真正要的） | 全片固定含义 | 21 |
| `couple_frames` | 6 幅情侣小画（通用小人，不用 IP）：吵架闪电、背对背、一起笑、合撑一把伞、一起做饭、跳舞，每幅 2–4 帧循环 | 被取景框框住时才动 | 22 |

## 5. 全片音效总表（CUES 只能用 audio.SFX 里有的 ID）
### 全片音效总表

只写声音描述和用途，不指定文件。同一种动作全片用同一种音色。

| 音效 ID | 声音描述 | 绑定的动作 / 用途 | 层级 |
|---|---|---|---|
| `amb_night` | 夜间房间底噪，夹极轻的电流嗡声 | 镜头 1、9、10 | 环境 |
| `amb_day` | 白天室内底噪，带远处很轻的鸟和车声 | 镜头 2–8 | 环境 |
| `amb_room_cold` | 冷灰空房间的空气声，略空旷 | 镜头 11–15，以及 32 左半屏 | 环境 |
| `amb_gallery` | 暖色画廊的空间感，带轻混响 | 镜头 16 起 | 环境 |
| `sfx_shutter` | 两段式相机快门"咔-哒"，短、干 | "看"的签名 | 强 / 中 / 弱，三档音量 |
| `sfx_riser` | 0.25 秒吸气式噪声上扬 | 只用于 53.21 前的起势 | 弱 |
| `sfx_boom` | 低频下沉"咚——"，0.7 秒，带短混响 | 只用于 53.21 | 强 |
| `sfx_whoosh_in` | 聚拢的短气声，0.24 秒 | 快速推近 | 弱 |
| `sfx_whoosh_out` | 偏低的拉远风声，0.24 秒 | 快速拉远 | 弱，40.18 用中 |
| `sfx_whoosh_up` | 向上甩的风声，音高上行 | 90.76 甩镜头上摇 | 强 |
| `sfx_blip` | 8-bit 方波短音，音高可变 | 扫视、计数、小图标弹出 | 弱 |
| `sfx_pop` | 圆润的气泡"啵" | 想法气泡、问号、文件夹、贴纸、"1"徽章 | 弱 |
| `sfx_ding` | 清亮的两音铃 | "懂了"或判断力形成（56.20、89.04） | 中 |
| `sfx_halo` | 滑稽的天使光环"叮~"（音高上滑） | 98–99 秒的自我感动 | 弱偏中 |
| `sfx_sparkle` | 细碎的闪光铃 | 金框、好作品、轮廓完成 | 弱 |
| `sfx_click` | 鼠标单击 | 新建文件夹、打开浏览器 | 弱 |
| `sfx_type` | 单个键盘敲击（逐字一下） | 打"造神计划"四个字 | 弱 |
| `sfx_land` | 人物落座或落地的闷响 | 跳上椅子、跳起后落回 | 弱 |
| `sfx_clock_fast` | 快速走动的时钟滴答 | 9.88 起的延时摄影 | 弱 |
| `sfx_dust` | 灰尘"噗"加蜘蛛网落下的轻响 | 10.64 没有然后了 | 强（偏轻的强） |
| `sfx_window` | 窗口弹开的短风声 | 13.12 浏览器 | 弱 |
| `sfx_tumble` | 积木倒塌、方块滑落 | 18.12 布局散架 | 中 |
| `sfx_thud_soft` | 软的落地"咚" | 服务器落地、垂头丧气 | 弱 |
| `sfx_spark` | 电火花"滋滋"，短 | 插头没处插 | 弱 |
| `sfx_flip` | 小牌翻转"嗒" | ✓/✗ 翻牌、对比卡翻面 | 弱 |
| `sfx_tangle` | 橡皮筋拉紧"嘣——" | 24.87 线团收紧 | 中 |
| `sfx_stamp` | 盖章"啪" | 红叉 | 弱 |
| `sfx_crt_off` | 显像管关机"啵——嘶" | 34.26、132.36 回呼 | 中 |
| `sfx_expand` | 白点展开的柔和上扬 | 35.52 画布长出来 | 弱 |
| `sfx_call_join` | 通话上线提示音，两音上行 | 孙、邵弹出 | 弱 |
| `sfx_robot_roll` | 小轮子滚动，带轻微电机声 | `bot` 移动 | 弱 |
| `sfx_knob` | 旋钮"咔"一格 | 60.24 微调 | 弱偏中 |
| `sfx_pen` | 笔划沙沙（过程） | `bot` 画画、写便签 | 弱 |
| `sfx_card_shuffle` | 一叠卡片飞散 | 61.78 大量示范 | 弱 |
| `sfx_boing` | 弹开"啵嘤" | 87.76 塞不进去 | 中 |
| `sfx_ceiling_hit` | 天花板撞到顶"咚"，加碎屑落地 | 93.94 | 强 |
| `sfx_bar_rise` | 上升"嗖——"，音高随高度上行 | 标杆上升 | 弱（过程）+ 落位 |
| `sfx_measure` | 卷尺拉出的短"滋—" | 101.94 差在哪 | 中 |
| `sfx_cloth` | 布帘滑落 | 揭开作品 | 弱 |
| `sfx_deflate` | 泄气"噗——"，音高下行 | 112.12 只觉得普通 | 中 |
| `sfx_strain` | 低沉的颤动嗡声 | 120.00 硬憋 | 弱 |
| `sfx_puff` | 呼气小风声 | 120.56 别憋了 | 弱 |
| `sfx_pin` | 图钉按下"嗒" | 钉参考、红图钉 | 弱 |
| `sfx_brush` | 粗毛刷一笔"唰——" | 132 秒第一笔 | 强 |


## 6. 逐字时间 70.0–86.5（字起点，秒）
```
70.60 人
70.88 其
71.04 实
71.20 也
71.32 是
71.40 一
71.52 样
72.68 看
72.92 得
73.12 够
73.28 多
73.60 你
73.76 才
73.96 开
74.08 始
74.16 分
74.48 清
75.40 什
75.60 么
75.68 是
75.88 真
76.08 好
76.48 什
76.60 么
76.68 是
76.92 凑
77.24 合
77.68 什
77.80 么
77.92 才
78.12 是
78.24 你
78.40 真
78.56 正
78.72 要
78.92 的
80.16 你
80.40 想
80.68 多
80.92 看
81.12 个
81.28 几
81.44 对
81.64 情
81.84 侣
82.04 谈
82.24 恋
82.40 爱
82.76 你
82.92 是
83.00 不
83.16 是
83.20 才
83.40 知
83.52 道
83.80 什
83.96 么
84.08 关
84.20 系
84.36 是
84.52 你
84.68 想
84.80 要
84.92 的
86.00 这
86.16 种
86.32 判
```

## 7. 入口：s17_19 顶部 docstring（70.52 分屏的全部坐标）
```
镜头 17–19（57.24–70.52）：AI 后训练 → 拿大量高质量示范给模型看 → 看什么水平学出来就什么水平。

入口状态（57.24，接样片 clip_look.py 结尾）：
- 世界图 960×270，暖色画廊；房子墙 gallery.draw_house_wall(img, 0, 0) 在世界 x 0–480。
- 镜头 Key(57.24, 240, 150, 1.28)；hero 世界 x=240、脚底 228、2 倍，nod 收尾（sp.action('nod', t-56.30)）。
- 头顶灯泡沿用样片画法，57.30–57.44 往上收起消失。

镜头 17–18 的世界布局（世界坐标，地面线 214、脚底 228）：
- 示范卡墙在房子墙右边：3 张大金框卡 40×30，左上角 (490,22) 星、(560,22) 圆、(630,22) 房子。
- 「大量」飞上墙的 8 张小卡 20×16，左上角 (484+27i, 58)，i=0..7。
- hero 57.32–58.64 从 240 走到 364（屏幕 30%）；62.36–62.86 举着卡走到 436。
- bot 从 760 滚到 518（屏幕 62%），「步」58.88 停；62.40–62.80 再滚到 500 接卡。
- bot 的小画板 board (522,180)–(555,205)，「让」64.14 从地上弹起。

出口状态（70.52，交给 s20_22；全部是屏幕逻辑坐标 480×270，镜头 1.0，无缩放）：
- 竖线分屏：x=239–240 两列 INK，满高。左右两半都是暖墙 #f8efdb + 木地板 #d9c49a，地面线 y=214。
- 右半屏（镜头 18 的那个 bot）：中心 x=360、脚底 228、2 倍，
  BotPose(look=1, bright=True, knob=1, antenna_on=False, nod=0, roll=0)。
  · 输入卡 demo_card_gold：(280,54)–(323,87)（44×34，金框，里面一颗橙色五角星）。
  · 画板 board：(384,178)–(417,203)，腿到 y=228；板上画好的星星中心 (400,190) 半径 9，DARK_ORANGE。
  · bot 的笔：手臂从 bot 右肩 (372,214) 伸到笔头，笔尖停在星星最后一笔的终点。
  · 输入水位表：外框 x 248–256、内胆 y 30–150，填到 90%（水面 y=42）。
  · 输出水位表：外框 x 462–470，同样填到 90%（水面 y=42）。
  · level_link：从 x 257 到 x 461、y=42 的水平虚线（INK，3 实 2 空）。
- 左半屏（对照 bot）：中心 x=120、脚底 228、2 倍，BotPose(look=1, bright=False, knob=1)。
  · 输入卡 demo_card_scribble：(40,54)–(83,87)，灰框，里面一颗歪扭的灰色星星。
  · 画板 board：(144,178)–(177,203)；板上歪扭的灰星星中心约 (160,190)。
  · 输入/输出水位表外框 x 8–16 / 222–230，都填到 30%（水面 y=114）；虚线 y=114，从 x 17 到 x 221。
- 取景框在 67.03 已经收起，出口画面里没有取景框。
```

## 8. 出口：s23_25 顶部 docstring（85.92 入口状态）
```
镜头 23–25（85.92–96.70）：判断力塞不给你 → 而且要看最好的 → 天花板有多高，标杆就在哪。

世界 A（镜头 23–24，同一面墙一镜到底）：480×472 的高墙。OY=194 以下是标准房间
（地面 y=OY+214=408，人物脚底 y=OY+228=422），往上延伸的墙最高处挂 best_work。
世界 B（镜头 25，房间剖面，构图照风格预览 C）：房间坐标 480×270，四周各补 M=8 像素边，
用来让震屏不被取景边界吃掉。下文"房间坐标"= 世界 B 坐标 − M。

所有关键时刻都取最近帧（snap），保证"字起点那一帧"就是落定帧。

入口状态（85.92，接 s20_22 镜头 22）：
- 镜头 A：中心 (240, 329)，zoom 1.0 → 屏幕显示世界 y 194–464，即标准房间。
- 人物：屏幕 x=240、脚底 228、2 倍、正面（base-talk）。头顶上方是合伞情侣画
  （屏幕 (222,118) 36×28，带红图钉和暖光金边）。墙上是一排排混合小画框。

出口状态（96.70，交给镜头 26）：
- 镜头 B：中心为房间坐标 (240, 135)，zoom 1.0，整间房全景，静止。
- 人物：房间坐标 x=250、脚底 228、2 倍、背面仰头（hero_look_up 近似：view-back 头部上移 1 像素）。
- 新天花板梁：墨线 y=22（梁体 y 14–21），x 40–440；旧天花板碎板悬在 y≈154–187（人物两侧）。
- 标杆 bar：上沿 y=76（红白段 76–79，深红下沿 80），x 58–437。
- 旧标杆虚线 old_line：y=146，x 58–440，每 8 像素一段。
- best_work：外框 (193,25)–(287,75)，内画 89×45；四颗闪光十字轮流亮。
- own_work：(302,188)–(330,213)，靠在人物右边的墙脚。
```

## 9. 共用模块接口（只读不改）
### core.py
> 全片共用的渲染基础：画布常量、缓动、镜头、"看"字取景框、人物绘制。
```python
ROOT = Path(__file__).resolve().parents[2]
FPS = 30
W, H = 480, 270
SCALE = 4
OUT_W, OUT_H = W * SCALE, H * SCALE
SUB_SAFE_Y = 236
FLOOR_Y = 214
FEET_Y = 228
HERO_S = 2
INK = "#18181b"
WHITE = "#ffffff"
RED = "#f04438"
GOLD = "#ffe078"
ORANGE = "#f4a33e"
DARK_ORANGE = "#de813b"
GREY_LIGHT = "#dedde1"
GREY_MID = "#a6a5ae"
CLOTH = "#39393f"
SKY = "#9cd4f5"
WARM_WALL = "#f8efdb"
WOOD = "#d9c49a"
WOOD_LINE = "#b89f70"
FRAME_BG = "#fff8ea"
BLUE = "#3b6fd8"
GREEN = "#39b36b"
PINK = "#ff8fb1"
TEAL = "#2bb3a3"
PURPLE = "#8c6bd9"
FADED = "#6b6b73"
FADED_LIGHT = "#c4c4ca"
COLD_WALL = "#e9e7e1"
COLD_FLOOR = "#dcd9d1"
COLD_LINE = "#c9c5bb"
def clamp01(x: float) -> float:
def ease_out(x: float) -> float:
def ease_in(x: float) -> float:
def ease_in_out(x: float) -> float:
def ease_out_expo(x: float) -> float:
def linear(x: float) -> float:
EASES: dict[str, Callable[[float], float]] = {
    "inout": ease_in_out, "out": ease_out, "in": ease_in, "expo": ease_out_expo, "linear": linear,
}
def lerp(a: float, b: float, k: float) -> float:
def progress(t: float, t0: float, t1: float, ease: str = "linear") -> float:  # t 在 [t0, t1] 里的进度，套缓动。
def frame_index(t: float, t0: float) -> int:  # 从 t0 起的第几帧（30fps）。
class Key:

    t: float
    cx: float
    cy: float
    zoom: float
    ease: str = "inout"
class Camera:
    keys: tuple[Key, ...]
    shake: tuple[tuple[float, tuple[tuple[int, int], ...]], ...] = ()  # (起始时刻, 每帧偏移)

        ks = self.keys
        if t <= ks[0].t:
            cx, cy, z = ks[0].cx, ks[0].cy, ks[0].zoom
        elif t >= ks[-1].t:
            cx, cy, z = ks[-1].cx, ks[-1].cy, ks[-1].zoom
        else:
            for a, b in zip(ks, ks[1:]):
                if a.t <= t <= b.t:
                    k = progress(t, a.t, b.t, b.ease)
                    cx, cy, z = lerp(a.cx, b.cx, k), lerp(a.cy, b.cy, k), lerp(a.zoom, b.zoom, k)
def camera(*keys: Key, shake: Sequence[tuple[float, Sequence[tuple[int, int]]]] = ()) -> Camera:
SHAKE_HIT = ((3, -2), (-3, 2), (2, -1), (-1, 1))
def shoot(world: Image.Image, cam: Camera, t: float) -> Image.Image:  # 在世界图上按镜头取景，最近邻放大到 1920×1080。取景框不会越出世界图。
def world_to_screen(cam: Camera, t: float, x: float, y: float, world_size: tuple[int, int]) -> tuple[float, float]:  # 世界坐标 → 逻辑屏幕坐标（0–480, 0–270），用于检查字幕区避让或画屏幕空间 UI。
def white_flash(frame: Image.Image, amount: float = 0.6) -> Image.Image:
SLAM = 0.16
EPS = 1e-6
Box = tuple[float, float, float, float]
class VFStop:

    lead：从上一个落点移过来、同时砸下的时长，默认 SLAM。扫视时可以用 3/FPS。
    weak：弱档，只从 1.4 倍砸下。

    t_land: float
    box: Box
    lead: float = SLAM
    weak: bool = False
def viewfinder_state(t: float, stops: Sequence[VFStop], t_end: float | None = None) -> tuple[Box, float] | None:  # 返回 (当前框, 放大倍数)；倍数 >1 表示还在砸下。第一个落点之前、t_end 之后不显示。
def draw_viewfinder(img: Image.Image, box: Box, scale: float = 1.0, color: str = RED, pad: int = 3, arm: int = 6) -> None:  # 四个 L 形角，2 像素粗。box 外扩 pad 像素后按 scale 放大。
def draw_viewfinder_track(img: Image.Image, t: float, stops: Sequence[VFStop], t_end: float | None = None,
                          gold_at: float | None = None) -> Box | None:  # 一步画出取景框轨迹；gold_at 起闪金色 0.4 秒（"看够了"那种定格）。返回当前框，方便人物视线跟随。
def gaze_sprite(hero_x: float, target_x: float, dead_zone: float = 12) -> sp.Sprite:  # 人物背对镜头时的视线：取景框在右用 view-rear-quarter，在左用镜像，正前方用 view-back。
def draw_hero(img: Image.Image, spr: sp.Sprite, x: float, feet_y: float = FEET_Y, scale: int = HERO_S,
              lift: float = 0, shadow: str | None = WOOD_LINE) -> None:  # 画人物和接地影。lift > 0 表示离地（跳起），影子留在地上。
def hero_top(feet_y: float = FEET_Y, scale: int = HERO_S) -> float:  # 人物头顶的大致 y（素材高约 27 像素）。
def walk_cycle(t: float, t0: float) -> sp.Sprite:  # 正面走路循环（base-walk）。侧向走路用 sp.play_sequence('walk-right', ...) 或 sp.sequence。
DIGITS = {
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111",
    "4": "101101111001001", "5": "111100111001111", "6": "111100111101111", "7": "1110010 ...
def draw_digits(img: Image.Image, text: str, x: int, y: int, color: str, px: int = 1) -> None:  # 3×5 像素数字，每字宽 4 格。
def paste(img: Image.Image, part: Image.Image, x: float, y: float) -> None:  # 按整数像素贴 RGBA 图（带透明）。
def scaled(part: Image.Image, s: int) -> Image.Image:
```

### gallery.py
> 画廊共用素材：一百套房子墙（与样片 clip_look.py 同一套生成规则和随机种子）和暖色房间。
```python
COLS, ROWS, GX, GY, CW, CH = 10, 10, 46, 8, 39, 20
HOUSE_W, HOUSE_H = 30, 16
HOME_CELL = (5, 4)
HOUSE_BODY = ("#f04438", "#f4a33e", "#9cd4f5", "#3b6fd8", "#39b36b", "#ffe078", "#ff8fb1", "#2bb3a3", "#ffffff", "#8c6bd9")
HOUSE_ROOF = ("#18181b", "#39393f", "#de813b", "#b8322a", "#2a4fa8")
GRASS = "#7fbf5a"
def make_house(rng: random.Random) -> Image.Image:  # 一套 30×16 的房子画框。随机调用次序和样片完全一致，不要改。
HOUSES = _build_houses()
def cell_xy(c: int, r: int, ox: float = 0, oy: float = 0) -> tuple[int, int]:  # 第 c 列第 r 行画框的左上角（世界坐标）。ox/oy 是这面墙在世界图里的偏移。
def house_box(c: int, r: int, ox: float = 0, oy: float = 0) -> Box:  # 给 core.VFStop 用的外接框，和样片取景框的大小一致。
def house_center(c: int, r: int, ox: float = 0, oy: float = 0) -> tuple[int, int]:
def draw_warm_room(img: Image.Image, x0: int = 0, x1: int | None = None) -> None:  # 暖色画廊：暖墙、木地板、地板线（镜头 16 炸开之后的颜色）。
def draw_house_wall(img: Image.Image, ox: float = 0, oy: float = 0) -> None:  # 一百套房子全部挂好的样子（镜头 16 结束时的状态）。
```

### props.py
> 多个镜头共用的道具。
```python
BOT_W, BOT_H = 18, 22
BOT_S = 2
DARK_SCREEN = "#2a4fa8"
LAMP_OFF = "#b8322a"
Rect = Callable[[int, int, int, int, str], None]
class BotPose:
    look: int = 0  # 眼睛朝向：-1 左，0 正，1 右（屏幕上眼睛平移 1 格）
    bright: bool = False  # 屏幕变亮（看到好示范时）
    knob: int = 0  # 胸口旋钮档位，每加 1 转一格（4 档循环）
    antenna_on: bool = False  # 天线红灯亮
    nod: int = 0  # 点头：头往下压的格数，0–2
    roll: float = 0.0
class BotAnchors:

    face: tuple[float, float]  # 屏幕脸中心
    shoulder_l: tuple[float, float]  # 左右手臂根部
    shoulder_r: tuple[float, float]
    top: float  # 天线顶
    box: tuple[float, float, float, float]
def draw_bot(img: Image.Image, x: float, feet_y: float, pose: BotPose = BotPose(), scale: int = BOT_S) -> BotAnchors:  # 方块小机器人。x 是水平中心，feet_y 是轮子底边所在的地面 y。
```

### sprites.py
> IP 人物精灵：统一读取素材库的静态视角、序列帧和正面动作帧。
```python
ROOT = Path(__file__).resolve().parents[2]
ASSET_JSON = ROOT.parent / "素材库" / "IP人物" / "通用" / "视角与动作.json"
ACTION_JSON = ROOT / "scripts" / "preview" / "cache" / "front_actions.json"
_DATA = json.loads(ASSET_JSON.read_text(encoding="utf-8"))
PALETTE: dict[str, str] = _DATA["palette"]
ITEMS = {it["id"]: it for it in _DATA["items"]}
class Sprite:
    cells: tuple[tuple[int, int, str], ...]
    ground: float
    anchor: float

        flipped = tuple((round(2 * self.anchor - x - 1), y, c) for x, y, c in self.cells)
def view(view_id: str) -> Sprite:  # 静态视角，如 view-front / view-back / view-rear-quarter。
def sequence(item_id: str) -> tuple[tuple[Sprite, float], ...]:  # 序列帧（turn-back、walk-left 等），返回 (精灵, 时长秒)。
def action(name: str, local_t: float, loop: bool = True) -> Sprite:  # 正面动作（idle/think/shake/nod/surprise/walk…）按 30fps 取帧。
def play_sequence(item_id: str, local_t: float) -> Sprite:  # 按每帧时长播放一次序列，播完停在最后一帧。
def draw(img: Image.Image, spr: Sprite, cx: float, feet_y: float, scale: int = 1) -> None:
```

### guests.py
> 访谈两位嘉宾的像素肖像（半身 Q 版，与 IP 同一套描边与比例感）。
```python
INK = "#18181b"
PAL = {
    "#": INK,
    "K": "#26232b",  # 黑发
    "k": "#4d4856",  # 发丝高光
    "S": "#f2cfae",  # 肤色
    "s": "#dcae8b",  # 肤色阴影
    "R": "#f2a08c",  # 腮红
    "W": "#ffffff",  # 耳机 / 牙
    "P": "#f4f ...
SHAO = [
    "........##########",
    "......##KKKKKKKKKK##",
    ".....#KKKKKKKKKKKKKK#",
    "....#KKKKKKKKKkKKKKKK#",
    "...#KKKKKKKKKkkKKKKKKK#",
    "...#KKKKKKKKKKKKKKKKKK#",
    "..#KKKKKKKK ...
SUN = [
    "........##.#####.##.......",
    ".......#KK#KKkKK#KK#......",
    "......#KKKKkKKKkKKKK#.....",
    ".....#KKKKKKKKKKKKKKK#....",
    "....#KKKKKKKKKKKKKKKKK#...",
    "...#KKKKKKKKKKKKK ...
SUN_TALK_CLOSED = ["..#SSSSSSSS#####SSSSSSS#..", "...#SSSSSSS#mm#SSSSSSS#..."]
def portrait(rows: list[str]) -> Image.Image:
def sun(talk_phase: int = 0) -> Image.Image:
def shao() -> Image.Image:
PANEL_W, PANEL_H = 60, 40
def panel_shao() -> Image.Image:  # 左面板：深色录音间、窗帘、暖色光斑，邵 + 面前黑色播客话筒。
def panel_sun(talk_phase: int = 0) -> Image.Image:  # 右面板：白墙、黑色电竞椅，孙。
def call_card(t_sun: float | None, t_shao: float | None, speaking: bool, talk_phase: int) -> Image.Image:  # 整张视频通话卡片；t_* 为该面板已出现的秒数（None 表示还没出现）。
```

### audio.py
> 音效：示意合成音色 + 混音。
```python
NARRATION = ROOT / "audio" / "别盯着空白干瞪眼.wav"
SR = 48000
ONE_FRAME = 1 / FPS
class Cue:
    at: float  # 起音时刻（全局秒）
    sfx: str  # 音色 ID，见 SFX
    gain_db: float = -16  # 相对旁白；强 −6~−10，弱 −14~−20
    dur: float | None = None  # 过程类音效（滚动、写字、上升）的时长
    pitch: float = 1.0
def shutter(rng, dur, pitch):  # 两段式快门"咔-哒"
    n = int(0.12 * SR)
    s = _noise(rng, n) * _env(n, 0.001, 0.008)
    m = int(0.055 * SR)
    s[m:] += _noise(rng, n - m) * _env(n - m, 0.001, 0.01)
    return s * 0.6:
def riser(rng, dur, pitch):
def boom(rng, dur, pitch):
def whoosh_in(rng, dur, pitch):
def whoosh_out(rng, dur, pitch):
def whoosh_up(rng, dur, pitch):
def blip(rng, dur, pitch):  # pitch = 频率倍数，基准 880 Hz
    d = dur or 0.06
    n = int(d * SR)
    return _square(880 * pitch, d) * _env(n, 0.002, d / 3) * 0.3:
def pop(rng, dur, pitch):
def ding(rng, dur, pitch):
def halo(rng, dur, pitch):
def sparkle(rng, dur, pitch):
def click(rng, dur, pitch):
def type_(rng, dur, pitch):
def land(rng, dur, pitch):
def thud_soft(rng, dur, pitch):
def clock_fast(rng, dur, pitch):
def dust(rng, dur, pitch):
def window(rng, dur, pitch):
def tumble(rng, dur, pitch):
def spark(rng, dur, pitch):
def flip(rng, dur, pitch):
def tangle(rng, dur, pitch):
def stamp(rng, dur, pitch):
def crt_off(rng, dur, pitch):
def expand(rng, dur, pitch):
def call_join(rng, dur, pitch):
def robot_roll(rng, dur, pitch):
def knob(rng, dur, pitch):
def pen(rng, dur, pitch):
def card_shuffle(rng, dur, pitch):
def boing(rng, dur, pitch):
def ceiling_hit(rng, dur, pitch):
def bar_rise(rng, dur, pitch):
def measure(rng, dur, pitch):
def cloth(rng, dur, pitch):
def deflate(rng, dur, pitch):
def strain(rng, dur, pitch):
def puff(rng, dur, pitch):
def pin(rng, dur, pitch):
def brush(rng, dur, pitch):
SFX: dict[str, Callable] = {
    "sfx_shutter": shutter, "sfx_riser": riser, "sfx_boom": boom,
    "sfx_whoosh_in": whoosh_in, "sfx_whoosh_out": whoosh_out, "sfx_whoosh_up": whoosh_up,
    "sfx_blip": ...
AMBIENCE = [(35.44, 53.21, "cold"), (53.21, 117.32, "gallery"), (117.32, 132.94, "gallery")]
def read_narration(t0: float, t1: float) -> np.ndarray:
def mix(t0: float, t1: float, cues: list[Cue], path: Path) -> None:  # 旁白 + 环境声 + 音效，写成单声道 wav。未知音色 ID 直接报错，免得静默丢声。
```
