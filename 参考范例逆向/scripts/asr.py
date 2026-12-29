# -*- coding: utf-8 -*-
"""faster-whisper-small transcription with word timestamps for the reference videos."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
ROOT = Path(__file__).resolve().parents[1]
WHISPER_DIR = ROOT.parent / "faster-whisper-small"


def main() -> int:
    from faster_whisper import WhisperModel
    model = WhisperModel(str(WHISPER_DIR), device="cpu", compute_type="int8")
    for name in sys.argv[1:]:
        src = ROOT / "source" / f"{name}.mp4"
        segments, info = model.transcribe(
            str(src), language="zh", beam_size=5, vad_filter=True, word_timestamps=True,
            initial_prompt="以下是普通话的句子，使用简体中文和标点。",
        )
        segs = []
        for s in segments:
            words = [{"s": round(w.start, 2), "e": round(w.end, 2), "w": w.word} for w in (s.words or [])]
            segs.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(), "words": words})
        out = ROOT / "work" / f"{name}_asr.json"
        out.write_text(json.dumps(segs, ensure_ascii=False, indent=1), encoding="utf-8")
        with open(ROOT / "work" / f"{name}_asr.txt", "w", encoding="utf-8") as f:
            for s in segs:
                f.write(f"[{s['start']:7.2f}-{s['end']:7.2f}] {s['text']}\n")
        print(name, "done", info.duration, len(segs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
