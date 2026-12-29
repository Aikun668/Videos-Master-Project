# -*- coding: utf-8 -*-
"""Step 2: forced-align the user-confirmed script with local Qwen3-ForcedAligner-0.6B.

Input : transcripts/ai调侃_确认正文.txt (plain text, confirmed by the user)
Output: transcripts/逐字时间.json, transcripts/逐字时间.txt
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "audio" / "ai调侃.mp3"
SCRIPT = ROOT / "transcripts" / "ai调侃_确认正文.txt"
OUT = ROOT / "transcripts"
ALIGNER_DIR = ROOT.parent / "Qwen3-ForcedAligner-0.6B"


def ts(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    m, rem = divmod(ms, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{m:02d}:{s:02d}.{ms:03d}"


def main() -> int:
    for label, path in (("audio", AUDIO), ("script", SCRIPT), ("aligner", ALIGNER_DIR)):
        if not path.exists():
            print(f"MISSING {label}: {path}", file=sys.stderr)
            return 1

    import torch
    from qwen_asr import Qwen3ForcedAligner

    text = SCRIPT.read_text(encoding="utf-8").strip()
    model = Qwen3ForcedAligner.from_pretrained(
        str(ALIGNER_DIR), dtype=torch.float32, device_map="cpu", local_files_only=True
    )
    result = model.align(audio=str(AUDIO), text=text, language="Chinese")[0]
    items = [
        {"text": it.text, "start": round(float(it.start_time), 3), "end": round(float(it.end_time), 3)}
        for it in result
    ]
    (OUT / "逐字时间.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "逐字时间.txt").write_text(
        "\n".join(f"[{ts(i['start'])} --> {ts(i['end'])}] {i['text']}" for i in items) + "\n",
        encoding="utf-8",
    )
    print(f"aligned units: {len(items)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
