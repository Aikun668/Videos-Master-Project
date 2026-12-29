# -*- coding: utf-8 -*-
"""Map aligned units back onto the confirmed script; write per-sentence times.

Output: transcripts/逐句时间.md, transcripts/逐句时间.json
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TR = ROOT / "transcripts"
SPLIT = re.compile(r"(?<=[。？！；])")


def norm(s: str) -> str:
    return "".join(c.lower() for c in s if unicodedata.category(c)[0] in "LN")


def main() -> int:
    units = json.loads((TR / "逐字时间.json").read_text(encoding="utf-8"))
    text = (TR / "ai调侃_确认正文.txt").read_text(encoding="utf-8").replace("\n", "")
    # flat char stream with times
    stream = []
    for u in units:
        for ch in norm(u["text"]):
            stream.append((ch, u["start"], u["end"]))
    sentences = [s.strip() for s in SPLIT.split(text) if s.strip()]
    # merge closing quote fragments into previous sentence
    merged: list[str] = []
    for s in sentences:
        while merged and s and s[0] in "”\"":
            merged[-1] += s[0]
            s = s[1:]
        if merged and not norm(s):
            merged[-1] += s
        else:
            merged.append(s)
    rows, pos = [], 0
    for i, s in enumerate(merged, 1):
        n = len(norm(s))
        seg = stream[pos:pos + n]
        if len(seg) != n:
            raise SystemExit(f"char mismatch at sentence {i}: {s}")
        if "".join(c for c, _, _ in seg) != norm(s):
            raise SystemExit(f"text mismatch at sentence {i}: {s}")
        rows.append({"id": i, "text": s, "start": seg[0][1], "end": seg[-1][2]})
        pos += n
    if pos != len(stream):
        raise SystemExit(f"unused aligned chars: {len(stream) - pos}")
    (TR / "逐句时间.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# ai调侃 逐句时间", "", "由 Qwen3-ForcedAligner 逐字时间汇总。", "",
             "| 序号 | 开始 | 结束 | 正文 |", "| --- | ---: | ---: | --- |"]
    lines += [f"| {r['id']} | {r['start']:.2f} | {r['end']:.2f} | {r['text']} |" for r in rows]
    (TR / "逐句时间.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
