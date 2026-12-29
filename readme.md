# 视频总项目

## 新片制作顺序

以后每部新片默认按这个顺序做，不用每次重新交代。

1. **建项目**：在本目录下新建 `<片名>/`，结构参照 `和懂AI女生恋爱/`：`audio/`（原音频）、`transcripts/`（稿子与时间）、`分镜/`（设计稿）、`scripts/`（脚本）、`视频/输出/`、`.claude/skills/`（从最新的 skill 复制）。
2. **拿到逐字时间**：
   - 旁白是用 `narration-tts` skill 自己配的音：TTS 合成时已经返回逐字时间，不用再对齐。把 `tools/tts/out/<稿名>/timeline.json` 复制到项目的 `transcripts/`，用 `别盯着空白干瞪眼/scripts/make_transcripts.py` 生成逐字、逐句、逐块时间。
   - 有稿子：直接用 Qwen3-ForcedAligner（`Qwen3-ForcedAligner-0.6B/`，环境 `.venvs/qwen3-aligner/`）把稿子对齐到音频，得到每个字的起止时间。
   - 没有稿子：先用本地 faster-whisper-small 识别出待确认稿，由用户确认正文后，再用 Qwen3-ForcedAligner 对齐。识别稿不能直接当正文用。
   - 脚本示例：`和懂AI女生恋爱/scripts/asr_draft.py`（识别）、`和懂AI女生恋爱/scripts/align_script.py`（对齐）。
3. **设计**　拿到确认正文、对应配音和逐字时间后，按下表依次使用三个 Skill。每个只写一份设计文档。单独修改某一份时，沿用其他文档里的编号和全片时间。
4. **实现**　Coding Agent 按三份设计逐帧渲染再合成视频。人物统一调用 [ip_render](素材库/Character/ip_render/README.md)（Python），写法参照《和懂AI女生恋爱》`scripts/render/`。

## 分镜设计 V1

| 顺序 | Skill | 写入片内 `分镜/` | 负责什么 |
|---|---|---|---|
| 01 | [pixel-video-scene](.claude/skills/pixel-video-scene/SKILL.md) | `01_视觉叙事与场景设计.md` | 片意、场景、人物、道具、空间关系和镜头事件 |
| 02 | [pixel-video-motion](.claude/skills/pixel-video-motion/SKILL.md) | `02_动画动作与运镜设计.md` | 表演、道具运动、视线交接、运镜、逐字关键帧 |
| 03 | [pixel-video-sound](.claude/skills/pixel-video-sound/SKILL.md) | `03_音效与卡点设计.md` | 选声、起音、轻重和留白 |

同一个事件在三份文档里沿用同一编号，例如 `S01.E03`。01 说明发生什么，02 给出动作和镜头的关键帧，03 只列需要声音的事件。调整时间时按同一编号同步下游。

新片从根目录 `.claude/skills/` 复制上表三个目录和 [narration-tts](.claude/skills/narration-tts/SKILL.md)。[旧版 pixel-video-storyboard](.claude/archive/pixel-video-storyboard/SKILL.md) 已冻结，仅供回溯。

## 素材

- **画人物一律调用 [ip_render](素材库/Character/ip_render/README.md)**：kun、girlfriend、kid 的标准绘制代码，取自《和懂AI女生恋爱》。README 里的索引直接指向每个人物、表情、姿态的源代码。不在片子项目里另写人物。
- 在本目录及各视频子项目里制作新镜头时，IP 人物的正式素材从 [像素 IP 素材库](素材库/Character/README.md) 取用。以 [已确认的总览](素材库/Character/preview.html) 为准。
- 基础视角和动作放在 `素材库/Character/通用动作/`。单个角色的专用素材和分镜复用说明放在 `素材库/Character/<角色名>/分镜专用/`。
- 动效复用例子见 [动效库](素材库/其他素材/动效库/README.md)。
- `历史归档/`、旧样片内嵌姿势和历史验收截图用于回溯。新制作检索 IP 素材时限定在正式素材库。

## 人物动作规范（kun 手臂）

- kun 的手臂只能用已经定好的短手姿势（如搭键盘、收拳），长度不能超出这些原始姿势的跨度；不为了做"甩手指屏幕"之类的抽象动作，另外编一个把手臂拉长、伸出去的新姿势。
- 情绪强度交给手腕角度、手指朝向、身体前倾、青筋这些已有手段去表现，不靠拉伸手臂本身。
