# Linux 迁移与继续制作

从本目录打开 [原制作流程](readme.md)。仓库包含视频工程、制作技能、素材库和本地语音模型。从 GitHub 克隆后，先安装 Git LFS，然后在项目根目录执行 `git lfs install` 和 `git lfs pull`，下载模型权重和大视频文件。Python 虚拟环境按下方步骤新建。

## 在 Ubuntu 或 Debian 设置环境

先安装 FFmpeg、中文字体和音频库。建议使用 Python 3.12，和原项目的 Python 小版本一致。以下命令从解压后的项目根目录执行。

    sudo apt-get update
    sudo apt-get install ffmpeg fonts-noto-cjk libsndfile1 sox python3-venv
    python3 -m venv .venvs/linux
    . .venvs/linux/bin/activate
    python -m pip install --upgrade pip
    python -m pip install torch==2.7.1 torchaudio==2.7.1 --index-url https://download.pytorch.org/whl/cpu
    python -m pip install -r requirements-linux.txt
    python -m pip check

下次进入项目后执行 . .venvs/linux/bin/activate，随后按原流程使用。Claude Code 从项目根目录打开，沿用 .claude/skills。

## 继续做片

- 旁白合成沿用 tools/tts 和原配音技能。将 tools/tts/.env.example 另存为 tools/tts/.env，在服务器填原来的配音 API Key 和音色 ID。已验收的切块方案、语音块和全稿输出也保留，旧项目可以继续复用。使用现有方案做本地校验的命令为 python tools/tts/check_narration.py lint tools/tts/plans/全稿_v2.json。
- 没稿时使用包内 faster-whisper-small 出草稿，确认后用包内 Qwen3-ForcedAligner-0.6B 对齐。参考和懂AI女生恋爱/scripts/asr_draft.py 与 align_script.py。模型路径相对项目根目录。
- Linux 字幕默认使用 Noto CJK。需要指定字体时可设置 VIDEO_FONT_SANS、VIDEO_FONT_SANS_BOLD、VIDEO_FONT_SERIF，值为字体文件绝对路径。微软字体会由 Linux 字体替代，需要旧效果时在新机配置获授权的字体后复核字幕。
- 素材库的 Character/ip_render 是统一人物绘制入口。需要直接导入时，从根目录设置 export PYTHONPATH="$PWD/素材库/Character"。
- 参考视频用到的 OCR 和人声分离可另装 rapidocr-onnxruntime==1.4.4 和 demucs==4.1.0。Demucs 第一次运行需要可用的 htdemucs 权重。沉思录里重新生成浏览器取景时可另装 playwright==1.59.0，再运行 python -m playwright install --with-deps chromium。

在云端开始正式新片前，先用一个已有样片检查旁白、对齐、字幕字体和 FFmpeg 输出。
