# ip_render：kun 一家的标准绘制代码

这份代码来自《和懂AI女生恋爱》（原名 AI调侃）。那部片里人物的造型和动作是标准，新片画 kun、girlfriend、kid 时直接调用这里的代码，不在各自项目里另写人物。

人物的像素帧仍然读 [通用动作/视角与动作.json](../通用动作/视角与动作.json)。坐姿读 [kun/分镜专用/沉思录/分镜01/ip_sprites.json](../kun/分镜专用/沉思录/分镜01/ip_sprites.json)。

## 调用

需要 Python 3.10+、numpy、opencv-python。

```python
import sys
sys.path.insert(0, r"D:\My_Grand_Projects2026\Videos-Master-Project\素材库\Character")
from ip_render import sprites as S, stage as ST, family as F
from ip_render.canvas import Background, View

h, s = S.hero(), S.she_poses()
v = View(bg, cx=80, cy=45, z=1.0)                              # bg 是项目自己的场景
ST.draw_char(v, h.front, S.HERO_PAL, foot_x=50)                # kun
ST.draw_char(v, s.front, S.SHE_PAL, foot_x=80)                 # girlfriend
ST.draw_char(v, F.kid_pose(h.front), F.KID_PAL, 110, scale=0.75)  # kid
frame = v.finish()                                             # 1920×1080 RGB
```

## 索引

### 人物

| 人物 | 取帧 | 调色板 |
| --- | --- | --- |
| kun（hero） | [`sprites.hero()`](sprites.py#L145)：`front` `right` `turn_r` `walk_r` `crouch_r` `offer_r` | [`sprites.HERO_PAL`](sprites.py#L28) |
| girlfriend（she） | [`sprites.she_poses()`](sprites.py#L150)：`front` `left` `turn_l` `walk_l` `offer_l`；任意 kun 帧换色用 [`sprites.she(pose, facing)`](sprites.py#L117) | [`sprites.SHE_PAL`](sprites.py#L35) |
| kid（你家娃） | 任意 kun 帧换色用 [`family.kid_pose(pose)`](family.py#L20) | [`family.KID_PAL`](family.py#L16) |

任意动作库条目：[`sprites.lib_still(id)`](sprites.py#L80)（单帧）、[`sprites.lib_frames(id, walk=False)`](sprites.py#L84)（多帧，`walk=True` 防滑步）。按时间循环取帧用 [`sprites.cycle(frames, t, period)`](sprites.py#L154)。朝向翻转用 [`sprites.mirror(pose)`](sprites.py#L70)。

### 表情

| 效果 | 函数 |
| --- | --- |
| 闭眼 | [`sprites.eyes_closed`](sprites.py#L167) |
| 生气眉 | [`sprites.angry_brows`](sprites.py#L183) |
| 斜眼 | [`sprites.look(pose, "left"/"right")`](sprites.py#L257) |
| 半眯眼 | [`sprites.half_lid`](sprites.py#L270) |
| 星星眼 | [`sprites.star_eyes`](sprites.py#L283) |
| 瞪眼 | [`family.shocked`](family.py#L51) |
| 侧面张嘴 | [`sprites.mouth_open_side`](sprites.py#L205) |
| 正面张嘴 | [`family.mouth_open_front`](family.py#L62) |
| 垂头丧气 | [`sprites.droop`](sprites.py#L310) |

### 姿态

| 效果 | 函数 |
| --- | --- |
| 抱臂（朝右） | [`family.crossed_arms`](family.py#L29) |
| 抱臂（朝左） | [`sprites.crossed_arms_left`](sprites.py#L327) |
| 单膝跪地（朝右） | [`family.kneel`](family.py#L41) |
| 躺下 | [`sprites.lie(pose, head)`](sprites.py#L226) |
| 去掉两只手臂 / 去掉右手臂 | [`sprites.armless_front`](sprites.py#L296) / [`sprites.right_arm_off`](sprites.py#L317) |

### 画进画面

| 用途 | 函数 |
| --- | --- |
| 画人物（脚底对齐地面、影子、缩放、透明度、头部平移） | [`stage.draw_char`](stage.py#L37) |
| 人物左上角坐标（摆道具用） | [`stage.char_origin`](stage.py#L32) |
| 头部整块上下移 | [`stage.shift_head`](stage.py#L49) |
| 灰色世界换色 / 夜景染色 | [`stage.gray_pal`](stage.py#L16) / [`sprites.tint_pal`](sprites.py#L216) |
| 画布、像素图块、缓动 | [`canvas.View`](canvas.py#L35)、[`canvas.tile`](canvas.py#L130)、[`canvas.blit_rows`](canvas.py#L142)、[`canvas.pop_scale`](canvas.py#L184) |

## 出处

| 本目录 | 《和懂AI女生恋爱》scripts/render/ | 改动 |
| --- | --- | --- |
| `canvas.py` | `canvas.py` | 无 |
| `sprites.py` | `sprites.py` | 只改了两行 import（改成包内相对导入） |
| `stage.py` | `world.py` 中的 `GROUND`、`gray_pal`、`draw_shadow`、`char_origin`、`draw_char`、`shift_head` | 无；那部片专用的场景背景没有搬 |
| `family.py` | `group4.py` 的 `KID_PAL`、`kid_pose`、`kneel`、`shocked`、`mouth_open_front`，`group2.py` 的 `crossed_arms` | 无 |

2026-12-24 核对过：100 个姿态和一帧三人同框画面，与原项目逐像素一致。原项目的代码没有改动。

这里缺的动作，先在这份代码里补，再让各片调用，不在片子项目里各写一份。
