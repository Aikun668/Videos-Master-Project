# -*- coding: utf-8 -*-
"""从校正正文和逐字对齐生成字幕。输出 视频/输出/字幕.srt 和 视频/subs.json。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_PATH = ROOT / "transcripts" / "沉思录1.0_校正正文.txt"
ALIGN_PATH = ROOT / "transcripts" / "alignment_chars_corrected.json"
SRT_PATH = ROOT / "视频" / "输出" / "字幕.srt"
JSON_PATH = ROOT / "视频" / "subs.json"

PUNCT_STRIP = set("，。？！、：；,.!?:;“”\"'《》「」『』（）()[]【】—…-· ")
BREAK_AFTER = set("，。？！、：；")
HIDE_TRAIL = set("，。；：、")
MIN_DUR = 0.8
TAIL = 0.15
MAX_LINE = 16
MAX_LINES = 2


def display_line(s: str) -> str:
    while s and s[-1] in HIDE_TRAIL:
        s = s[:-1]
    return s


def vis_len(s: str) -> int:
    return len(display_line(s))


def srt_time(t: float) -> str:
    if t < 0:
        t = 0.0
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def load_pairs():
    raw = "".join(TEXT_PATH.read_text(encoding="utf-8").split())
    align = json.loads(ALIGN_PATH.read_text(encoding="utf-8"))
    plain = "".join(c for c in raw if c not in PUNCT_STRIP)
    ac = "".join(a["text"] for a in align)
    match = {
        "plain_len": len(plain),
        "align_len": len(align),
        "equal": plain == ac,
    }
    items = []
    ai = 0
    for ch in raw:
        if ch in PUNCT_STRIP:
            items.append({"ch": ch, "punct": True, "start": None, "end": None})
        else:
            if ai >= len(align):
                break
            a = align[ai]
            items.append({
                "ch": ch,
                "punct": False,
                "start": float(a["start_time"]),
                "end": float(a["end_time"]),
            })
            ai += 1
    match["paired_chars"] = ai
    match["unused_align"] = len(align) - ai
    return items, match


def split_clauses(items):
    clauses = []
    cur = []
    for it in items:
        cur.append(it)
        if it["punct"] and it["ch"] in BREAK_AFTER:
            clauses.append(cur)
            cur = []
    if cur:
        clauses.append(cur)
    return clauses


def text_of(items):
    return "".join(it["ch"] for it in items)


def times_of(items):
    starts = [it["start"] for it in items if not it["punct"]]
    ends = [it["end"] for it in items if not it["punct"]]
    if not starts:
        return None, None
    return starts[0], ends[-1]


def displayed_count(items):
    return vis_len(text_of(items))


def break_long_clause(items):
    """按显示字数切开，每行不超过 16 字（行尾隐藏的逗号句号不计入）。"""
    if displayed_count(items) <= MAX_LINE:
        return [items]
    parts = []
    buf = []
    for it in items:
        trial = buf + [it]
        # 如果只是追加一个将被隐藏的行尾标点，允许超过
        if displayed_count(trial) > MAX_LINE and buf and not (
            it["punct"] and it["ch"] in HIDE_TRAIL and displayed_count(buf) <= MAX_LINE
        ):
            parts.append(buf)
            buf = [it]
        else:
            buf = trial
    if buf:
        parts.append(buf)
    return parts


def pack_cues(clauses):
    lines_src = []
    for cl in clauses:
        lines_src.extend(break_long_clause(cl))
    cues = []
    i = 0
    while i < len(lines_src):
        line1 = lines_src[i]
        if i + 1 < len(lines_src):
            cues.append([line1, lines_src[i + 1]])
            i += 2
        else:
            cues.append([line1])
            i += 1
    return cues


def build():
    items, match = load_pairs()
    packed = pack_cues(split_clauses(items))
    cues = []
    for group in packed:
        flat = [it for line in group for it in line]
        st, en = times_of(flat)
        if st is None:
            continue
        lines = [display_line(text_of(line)) for line in group]
        lines = [ln for ln in lines if ln]
        if not lines:
            continue
        cues.append({
            "start": st,
            "end": en + TAIL,
            "lines": lines,
            "chars": sum(len(ln) for ln in lines),
        })

    overlap = 0
    short = 0
    for i, c in enumerate(cues):
        nxt = cues[i + 1]["start"] if i + 1 < len(cues) else None
        end = c["end"]
        if end - c["start"] < MIN_DUR:
            end = c["start"] + MIN_DUR
        if nxt is not None and end > nxt:
            end = nxt
            overlap += 1
        if end - c["start"] < MIN_DUR - 1e-6:
            short += 1
        c["end"] = round(end, 4)
        c["start"] = round(c["start"], 4)

    SRT_PATH.parent.mkdir(parents=True, exist_ok=True)
    JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    blocks = []
    for i, c in enumerate(cues, 1):
        body = "\n".join(c["lines"])
        blocks.append(f"{i}\n{srt_time(c['start'])} --> {srt_time(c['end'])}\n{body}")
    SRT_PATH.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    out = [{"start": c["start"], "end": c["end"], "lines": c["lines"]} for c in cues]
    JSON_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    longest = max(cues, key=lambda c: c["chars"]) if cues else None
    longest_line = max((len(ln), ln) for c in cues for ln in c["lines"]) if cues else (0, "")
    two_line = [c for c in cues if len(c["lines"]) >= 2]
    two_line_long = max(two_line, key=lambda c: c["chars"]) if two_line else None
    stats = {
        "match": match,
        "count": len(cues),
        "longest_chars": longest["chars"] if longest else 0,
        "longest_lines": longest["lines"] if longest else [],
        "longest_line_chars": longest_line[0],
        "longest_line_text": longest_line[1],
        "two_line_count": len(two_line),
        "longest_two_line": two_line_long["lines"] if two_line_long else [],
        "overlap_clamped": overlap,
        "shorter_than_min_after_clamp": short,
        "max_line_ok": all(len(ln) <= MAX_LINE for c in cues for ln in c["lines"]),
        "max_lines_ok": all(len(c["lines"]) <= MAX_LINES for c in cues),
        "sample": [{"i": i, "start": c["start"], "end": c["end"], "lines": c["lines"]} for i, c in enumerate(cues[:8], 1)],
    }
    (ROOT / "视频" / "输出" / "subs_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print("wrote", SRT_PATH)
    print("wrote", JSON_PATH)
    return stats


if __name__ == "__main__":
    build()
