# -*- coding: utf-8 -*-
"""由 TTS 合成时返回的字词时间戳，生成本片的正文和各粒度时间表。

输入 : transcripts/TTS原始时间线.json（tools/tts/chunked_narration.py 的产物，时间已经是整条音频的全局时间）
输出 : transcripts/确认正文.txt
       transcripts/逐字时间.json / 逐字时间.txt     每个字（英文词算一个单元，不含标点）
       transcripts/逐句时间.json / 逐句时间.md      按 。？！；…… 断句
       transcripts/逐块时间.md                     配音时的情绪节拍块，以及块后停顿

时间直接来自合成，不需要再跑 Qwen3-ForcedAligner 强制对齐。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TR = ROOT / "transcripts"
SRC = TR / "TTS原始时间线.json"
PUNCT = set("，。：；、！？…?,.!\"'“”‘’（）() \n")
SENT_END = re.compile(r"(?<=[。？！；])|(?<=……)")
# 原稿的段落划分：每段第一块的序号（从 1 开始），用来恢复正文分段
PARA_STARTS = (1, 2, 4, 9, 12, 16, 20, 22, 23, 24, 27, 30, 31, 32)


def ts(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    m, rem = divmod(ms, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{m:02d}:{s:02d}.{ms:03d}"


def load_blocks() -> list[dict]:
    return json.loads(SRC.read_text(encoding="utf-8"))["blocks"]


def spoken_units(blocks: list[dict]) -> list[dict]:
    return [
        {"text": w["word"], "start": round(w["start"], 3), "end": round(w["end"], 3)}
        for b in blocks
        for w in b["words"]
        if w["word"].strip() and w["word"] not in PUNCT
    ]


def paragraphs(blocks: list[dict]) -> list[str]:
    bounds = list(PARA_STARTS) + [len(blocks) + 1]
    return ["".join(b["text"] for b in blocks[a - 1:z - 1]) for a, z in zip(bounds, bounds[1:])]


def sentences(paras: list[str], units: list[dict]) -> list[dict]:
    """先按段落、再在段内按句末标点断句，然后按字数顺序把逐字时间分配给每一句。"""
    parts = [s.strip() for p in paras for s in SENT_END.split(p) if s.strip()]
    out, cursor = [], 0
    for i, sent in enumerate(parts, 1):
        need = len("".join(c for c in sent if c not in PUNCT))
        taken, got = [], 0
        while got < need and cursor < len(units):
            taken.append(units[cursor])
            got += len(units[cursor]["text"])
            cursor += 1
        if got != need:
            raise ValueError(f"第 {i} 句字数对不上：{sent}")
        out.append({"id": i, "text": sent, "start": taken[0]["start"], "end": taken[-1]["end"]})
    if cursor != len(units):
        raise ValueError(f"还有 {len(units) - cursor} 个字没有分配到句子")
    return out


def block_table(blocks: list[dict]) -> str:
    rows = ["| 块 | 开始 | 结束 | 块后停顿 | 正文 |", "| ---: | ---: | ---: | ---: | --- |"]
    for b in blocks:
        rows.append(f"| {b['idx']} | {b['start']:.2f} | {b['end']:.2f} | {b['pause_after']:.2f} | {b['text']} |")
    return "\n".join(rows)


def main() -> int:
    blocks = load_blocks()
    units = spoken_units(blocks)
    paras = paragraphs(blocks)
    sents = sentences(paras, units)

    (TR / "确认正文.txt").write_text("\n".join(paras) + "\n", encoding="utf-8")
    (TR / "逐字时间.json").write_text(json.dumps(units, ensure_ascii=False, indent=2), encoding="utf-8")
    (TR / "逐字时间.txt").write_text(
        "\n".join(f"[{ts(u['start'])} --> {ts(u['end'])}] {u['text']}" for u in units) + "\n", encoding="utf-8"
    )
    (TR / "逐句时间.json").write_text(json.dumps(sents, ensure_ascii=False, indent=2), encoding="utf-8")
    sent_rows = "\n".join(f"| {s['id']} | {s['start']:.2f} | {s['end']:.2f} | {s['text']} |" for s in sents)
    (TR / "逐句时间.md").write_text(
        "# 别盯着空白干瞪眼 逐句时间\n\n由配音合成时返回的逐字时间汇总（不是事后强制对齐）。\n\n"
        "| 序号 | 开始 | 结束 | 正文 |\n| --- | ---: | ---: | --- |\n" + sent_rows + "\n",
        encoding="utf-8",
    )
    (TR / "逐块时间.md").write_text(
        "# 别盯着空白干瞪眼 逐块时间（配音节拍）\n\n"
        "配音时每块单独合成，块与块之间插入了停顿。块边界就是语气的节拍点，做卡点时可以参考。\n\n"
        + block_table(blocks) + "\n",
        encoding="utf-8",
    )
    print(f"字 {len(units)} 个，句 {len(sents)} 句，块 {len(blocks)} 块，段 {len(paras)} 段")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
