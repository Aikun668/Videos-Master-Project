# -*- coding: utf-8 -*-
"""Transcribe with local faster-whisper-small, then forced-align with local Qwen3-ForcedAligner-0.6B."""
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
OUT = ROOT / "transcripts"
ALIGNER_DIR = ROOT.parent / "Qwen3-ForcedAligner-0.6B"
WHISPER_DIR = ROOT.parent / "faster-whisper-small"


def srt_ts(sec: float) -> str:
    sec = max(0.0, float(sec))
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def md_ts(sec: float) -> str:
    sec = max(0.0, float(sec))
    ms = int(round(sec * 1000))
    m, rem = divmod(ms, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{m:02d}:{s:02d}.{ms:03d}"


def is_kept_char(ch: str) -> bool:
    if ch == "'":
        return True
    cat = unicodedata.category(ch)
    return cat.startswith("L") or cat.startswith("N")


def clean_token(token: str) -> str:
    return "".join(ch for ch in token if is_kept_char(ch))


def transcribe():
    from faster_whisper import WhisperModel

    print("Loading faster-whisper-small (CPU, local only)...", flush=True)
    model = WhisperModel(str(WHISPER_DIR), device="cpu", compute_type="int8")
    kwargs = dict(language="zh", beam_size=5)
    try:
        segments, info = model.transcribe(str(AUDIO), vad_filter=True, **kwargs)
        segs = []
        for seg in segments:
            segs.append({
                "start": round(float(seg.start), 3),
                "end": round(float(seg.end), 3),
                "text": (seg.text or "").strip(),
            })
    except Exception as exc:
        print("vad_filter failed (%s: %s); retrying without VAD" % (type(exc).__name__, exc), flush=True)
        segments, info = model.transcribe(str(AUDIO), vad_filter=False, **kwargs)
        segs = []
        for seg in segments:
            segs.append({
                "start": round(float(seg.start), 3),
                "end": round(float(seg.end), 3),
                "text": (seg.text or "").strip(),
            })

    text = "".join(item["text"] for item in segs)
    print(
        "ASR language=%s duration=%s segments=%s chars=%s"
        % (getattr(info, "language", "?"), getattr(info, "duration", "?"), len(segs), len(text)),
        flush=True,
    )
    for item in segs:
        print("  [%.2f-%.2f] %s" % (item["start"], item["end"], item["text"]), flush=True)
    return text, segs, info


def group_cues_from_segments(items, segs, max_chars=22, max_dur=4.5):
    """Prefer whisper pause boundaries; fall back to length/duration splits."""
    cues = []
    idx = 0
    n = len(items)

    def flush(buf):
        if not buf:
            return
        cues.append({
            "start": buf[0]["start_time"],
            "end": buf[-1]["end_time"],
            "text": "".join(x["text"] for x in buf),
        })

    for seg in segs:
        cleaned = clean_token(seg["text"])
        take = len(cleaned)
        if take <= 0:
            continue
        buf = items[idx:idx + take]
        if len(buf) != take:
            buf = items[idx:]
            flush(buf)
            idx = n
            break
        idx += take
        start = 0
        while start < len(buf):
            end = start
            while end < len(buf):
                dur = buf[end]["end_time"] - buf[start]["start_time"]
                chars = end - start + 1
                if chars >= max_chars or dur >= max_dur:
                    break
                end += 1
            else:
                flush(buf[start:])
                break
            if end == start:
                end = start + 1
            else:
                end = end + 1
            flush(buf[start:end])
            start = end

    if idx < n:
        flush(items[idx:])
    return cues


def group_cues_plain(items, max_chars=22, max_dur=4.5):
    cues = []
    buf = []

    def flush():
        nonlocal buf
        if not buf:
            return
        cues.append({
            "start": buf[0]["start_time"],
            "end": buf[-1]["end_time"],
            "text": "".join(x["text"] for x in buf),
        })
        buf = []

    for it in items:
        buf.append(it)
        dur = buf[-1]["end_time"] - buf[0]["start_time"]
        chars = len(buf)
        if chars >= max_chars or dur >= max_dur:
            flush()
    flush()
    return cues


def write_srt(path: Path, cues):
    chunks = []
    for i, c in enumerate(cues, 1):
        chunks.append("%d\n%s --> %s\n%s\n" % (i, srt_ts(c["start"]), srt_ts(c["end"]), c["text"]))
    path.write_text("\n".join(chunks) + "\n", encoding="utf-8")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for label, path in (("audio", AUDIO), ("aligner", ALIGNER_DIR), ("whisper", WHISPER_DIR)):
        ok = path.exists()
        if not ok:
            print("MISSING %s: %s" % (label, path), file=sys.stderr)
            return 1

    text, segs, info = transcribe()
    (OUT / "asr_whisper_small.txt").write_text(text + "\n", encoding="utf-8")
    (OUT / "asr_whisper_small_segments.json").write_text(
        json.dumps(segs, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("Loading Qwen3-ForcedAligner-0.6B (CPU, local only)...", flush=True)
    import torch
    from qwen_asr import Qwen3ForcedAligner

    model = Qwen3ForcedAligner.from_pretrained(
        str(ALIGNER_DIR),
        dtype=torch.float32,
        device_map="cpu",
        local_files_only=True,
    )
    print("Running forced alignment...", flush=True)
    results = model.align(audio=str(AUDIO), text=text, language="Chinese")
    result = results[0]
    items = [
        {
            "text": it.text,
            "start_time": float(it.start_time),
            "end_time": float(it.end_time),
        }
        for it in result
    ]
    print("Aligned units: %d" % len(items), flush=True)

    (OUT / "alignment_chars.json").write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT / "alignment_chars.txt").write_text(
        "\n".join(
            "[%s --> %s] %s" % (md_ts(it["start_time"]), md_ts(it["end_time"]), it["text"])
            for it in items
        )
        + "\n",
        encoding="utf-8",
    )

    cues = group_cues_from_segments(items, segs)
    if not cues:
        cues = group_cues_plain(items)

    write_srt(OUT / "沉思录1.0.srt", cues)

    duration = float(getattr(info, "duration", items[-1]["end_time"] if items else 0))
    md_lines = [
        "# 沉思录 1.0 带时间戳稿",
        "",
        "- 音频时长：%.2f 秒" % duration,
        "- 转写字符数：%d" % len(text),
        "- 对齐单元数：%d" % len(items),
        "- 字幕条数：%d" % len(cues),
        "",
        "## 字幕稿",
        "",
    ]
    for c in cues:
        md_lines.append("[%s – %s] %s" % (md_ts(c["start"]), md_ts(c["end"]), c["text"]))
    md_lines.extend(["", "## 全文", "", text, ""])
    (OUT / "沉思录1.0_timestamps.md").write_text("\n".join(md_lines), encoding="utf-8")

    print("Wrote:", flush=True)
    for f in sorted(OUT.iterdir()):
        print("  %s  %d bytes" % (f.name, f.stat().st_size), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
