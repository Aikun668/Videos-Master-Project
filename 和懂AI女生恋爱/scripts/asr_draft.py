# -*- coding: utf-8 -*-
"""Step 1: local faster-whisper-small transcription -> draft script for user review.
Forced alignment (Qwen3-ForcedAligner) runs only after the user confirms the script."""
import json
import os
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "audio" / "ai调侃.mp3"
OUT = ROOT / "transcripts"
WHISPER_DIR = ROOT.parent / "faster-whisper-small"


def main() -> int:
    from faster_whisper import WhisperModel
    OUT.mkdir(parents=True, exist_ok=True)
    model = WhisperModel(str(WHISPER_DIR), device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        str(AUDIO), language="zh", beam_size=5, vad_filter=True,
        initial_prompt="以下是普通话的句子，使用简体中文和标点。",
    )
    segs = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segments]
    (OUT / "asr_识别原始.json").write_text(json.dumps(segs, ensure_ascii=False, indent=2), encoding="utf-8")
    for s in segs:
        print(f"[{s['start']:6.2f}-{s['end']:6.2f}] {s['text']}")
    print("duration", info.duration)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
