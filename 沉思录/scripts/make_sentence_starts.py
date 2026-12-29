# -*- coding: utf-8 -*-
"""Align corrected Simplified text and write sentence/segment-start timestamps."""
from __future__ import annotations

import json
import os
import sys
import unicodedata
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

ROOT = Path(__file__).resolve().parents[1]
AUDIO = ROOT / "audio" / "沉思录1.0.mp3"
OUT_DIR = ROOT / "transcripts"
SEG_JSON = OUT_DIR / "_corrected_segments.json"
ALIGNER_DIR = ROOT.parent / "Qwen3-ForcedAligner-0.6B"
MAIN_OUT = OUT_DIR / "沉思录1.0_句首时间.txt"
ALIGN_JSON = OUT_DIR / "alignment_chars_corrected.json"


def is_kept_char(ch: str) -> bool:
    if ch == "'":
        return True
    cat = unicodedata.category(ch)
    return cat.startswith("L") or cat.startswith("N")


def kept_only(text: str) -> str:
    return "".join(ch for ch in text if is_kept_char(ch))


def md_ts(sec: float) -> str:
    sec = max(0.0, float(sec))
    ms = int(round(sec * 1000))
    m, rem = divmod(ms, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{m:02d}:{s:02d}.{ms:03d}"


def main() -> int:
    data = json.loads(SEG_JSON.read_text(encoding="utf-8"))
    text = data["text"]
    segments = data["segments"]
    if "".join(segments) != text:
        print("segments do not concat to text", file=sys.stderr)
        return 1
    if not AUDIO.exists() or not ALIGNER_DIR.exists():
        print("missing audio or aligner", file=sys.stderr)
        return 1

    print("Loading Qwen3-ForcedAligner-0.6B (CPU, local only)...", flush=True)
    import torch
    from qwen_asr import Qwen3ForcedAligner

    model = Qwen3ForcedAligner.from_pretrained(
        str(ALIGNER_DIR),
        dtype=torch.float32,
        device_map="cpu",
        local_files_only=True,
    )
    print("Running forced alignment on corrected Simplified text...", flush=True)
    results = model.align(audio=str(AUDIO), text=text, language="Chinese")
    items = [
        {"text": it.text, "start_time": float(it.start_time), "end_time": float(it.end_time)}
        for it in results[0]
    ]
    print("Aligned units: %d" % len(items), flush=True)
    ALIGN_JSON.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    aligned_kept = "".join(it["text"] for it in items)
    text_kept = kept_only(text)
    if aligned_kept != text_kept:
        print("WARNING: aligned kept text != source kept text", flush=True)
        print(" aligned", len(aligned_kept), "source", len(text_kept), flush=True)
        for i, (a, b) in enumerate(zip(aligned_kept, text_kept)):
            if a != b:
                print(" first diff", i, repr(aligned_kept[max(0,i-8):i+8]), "vs", repr(text_kept[max(0,i-8):i+8]), flush=True)
                break
        if len(aligned_kept) != len(text_kept):
            print(" length mismatch", flush=True)

    # Map each segment's first kept character to an aligner unit index
    lines = []
    idx = 0
    n = len(items)
    for seg in segments:
        k = kept_only(seg)
        if not k:
            print("empty kept segment:", repr(seg), file=sys.stderr)
            return 1
        if idx >= n:
            print("ran out of aligner units at", repr(seg), file=sys.stderr)
            return 1
        # Verify upcoming units match this segment
        take = items[idx:idx + len(k)]
        got = "".join(it["text"] for it in take)
        if got != k:
            print("segment map mismatch at idx=%d seg=%r got=%r expected=%r" % (idx, seg, got, k), file=sys.stderr)
            # try to resync
            return 1
        start = take[0]["start_time"]
        end = take[-1]["end_time"]
        lines.append({"start": start, "end": end, "text": seg})
        idx += len(k)

    if idx != n:
        print("WARNING: unused aligner units:", n - idx, flush=True)

    body = "\n".join("[%s] %s" % (md_ts(x["start"]), x["text"]) for x in lines) + "\n"
    MAIN_OUT.write_text(body, encoding="utf-8")

    print("Wrote", MAIN_OUT, "segments", len(lines), flush=True)
    durs = [x["end"] - x["start"] for x in lines]
    gaps = [lines[i]["start"] - lines[i-1]["end"] for i in range(1, len(lines))]
    print("dur min/avg/max: %.2f / %.2f / %.2f" % (min(durs), sum(durs)/len(durs), max(durs)), flush=True)
    if durs:
        short = sum(1 for d in durs if d < 1.0)
        long = sum(1 for d in durs if d > 6.0)
        print("segments <1s:", short, ">6s:", long, flush=True)
    print("--- preview ---", flush=True)
    print(body, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
