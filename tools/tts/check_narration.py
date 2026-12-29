"""旁白切块方案的自查工具（规则 v1.1）。

用法:
    python check_narration.py lint plans/xxx.json    # 合成前：检查切块方案是否违反规则
    python check_narration.py check out/xxx          # 合成后：检查漏字、语速异常

退出码: 0 = 无 ERROR（可能有 WARN），1 = 有 ERROR
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

PUNCT = set("，。：；、！？…?,.!\"'“”‘’（）() \n")
MIN_SPEED = 0.9
APPROVED_LEGACY = {"看个一百套，"}  # 定稿 v2 里已验收的旧块，豁免语速和指令检查（不要往里加新块）
MAX_PAUSE = 0.7
SPEED_WORDS = ("放慢", "一字一顿", "慢慢", "拖长", "慢一点")
# 结论或顺口带出的词：上一块以逗号结尾、下一块以这些词开头时，说明逗号处被切开了
CARRY_ON_STARTS = ("你才", "才", "就", "所以", "叫", "是我", "是你", "可怕的是", "它学出来")
# 分词风险：(正则, 说明)。遇到新的坑，往这里追加
SEGMENT_RISKS = (
    (re.compile(r"[做建当找是有个]个人"), "“X个人”可能被念成“X个｜人”，用 tone 修正，如 个人网站/(ge4)(ren2)(wang3)(zhan4)"),
)
OUTLIER_RATIO = 0.25


@dataclass(frozen=True)
class Issue:
    level: str  # ERROR / WARN
    idx: int
    msg: str

    def __str__(self) -> str:
        return f"[{self.level}] 块{self.idx:02d}: {self.msg}"


def strip_punct(text: str) -> str:
    return "".join(c for c in text if c not in PUNCT)


def lint_block(i: int, b: dict, nxt: dict | None, default_speed: float) -> list[Issue]:
    text = b["text"].strip()
    speed = float(b.get("speed", default_speed))
    instr = " ".join(b.get("instructions", []))
    issues: list[Issue] = []
    if not instr:
        issues.append(Issue("ERROR", i, "没有情感指令（不写指令就完全没有情绪）"))
    structural = lint_structure(i, text, b, nxt)
    if text in APPROVED_LEGACY:
        return issues + structural
    if any(w in instr for w in SPEED_WORDS):
        issues.append(Issue("WARN", i, f"指令里有控制速度的词：{instr}"))
    if speed < MIN_SPEED:
        issues.append(Issue("WARN", i, f"语速 {speed} 低于 {MIN_SPEED}（慢下来没有重量，只会显得拖）"))
    if float(b.get("pause", 0)) > MAX_PAUSE:
        issues.append(Issue("WARN", i, f"停顿 {b['pause']}s 超过 {MAX_PAUSE}s"))
    if "......" in text or "..." in text:
        issues.append(Issue("WARN", i, "英文省略号，统一改成“……”"))
    if text[-1] not in "，。：；！？…":
        issues.append(Issue("WARN", i, "结尾没有标点，模型的收尾语气不可控"))
    return issues + structural


def lint_structure(i: int, text: str, b: dict, nxt: dict | None) -> list[Issue]:
    issues: list[Issue] = []
    for pat, why in SEGMENT_RISKS:
        if pat.search(text) and not b.get("tone"):
            issues.append(Issue("WARN", i, why))
    if nxt and text.endswith("，"):
        nt = nxt["text"].strip()
        if nt[:2] == text[:2]:
            issues.append(Issue("ERROR", i, "疑似排比被切开（和下一块开头相同），合成一块"))
        elif text.startswith("不是") or nt.startswith(CARRY_ON_STARTS):
            issues.append(Issue("ERROR", i, f"逗号处切开了对仗、结论或顺口带出的结构（下一块：{nt[:10]}…），合成一块"))
    return issues


def lint(plan_path: Path) -> list[Issue]:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    blocks = plan["blocks"]
    default_speed = float(plan.get("speed", 0.9))
    issues: list[Issue] = []
    for i, b in enumerate(blocks, 1):
        nxt = blocks[i] if i < len(blocks) else None
        issues.extend(lint_block(i, b, nxt, default_speed))
    if float(blocks[-1].get("pause", 0)) != 0:
        issues.append(Issue("WARN", len(blocks), "最后一块的停顿应为 0"))
    return issues


def check(out_dir: Path) -> list[Issue]:
    timeline = json.loads((out_dir / "timeline.json").read_text(encoding="utf-8"))
    issues: list[Issue] = []
    rates: list[tuple[int, float, str]] = []
    for b in timeline["blocks"]:
        spoken = [w for w in b["words"] if w["word"].strip() and w["word"] not in PUNCT]
        said, want = "".join(w["word"] for w in spoken), strip_punct(b["text"])
        if said != want:
            issues.append(Issue("ERROR", b["idx"], f"读出的文本与原文不一致：{said}"))
        if spoken:
            dur = spoken[-1]["end"] - spoken[0]["start"]
            rates.append((b["idx"], len(spoken) / dur if dur > 0 else 0.0, b["text"]))
    if rates:
        med = statistics.median(r for _, r, _ in rates)
        for idx, r, text in rates:
            if abs(r - med) / med > OUTLIER_RATIO:
                issues.append(Issue("WARN", idx, f"语速 {r:.1f}字/秒，偏离中位数 {med:.1f}，请重点听：{text[:16]}"))
        print(f"共 {len(rates)} 块，总长 {timeline['duration']:.1f}s，语速中位数 {med:.1f}字/秒")
    return issues


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in ("lint", "check"):
        print(__doc__)
        return 2
    target = Path(argv[1])
    issues = lint(target) if argv[0] == "lint" else check(target)
    for it in issues:
        print(it)
    errors = sum(it.level == "ERROR" for it in issues)
    print(f"结果：{errors} 个 ERROR，{len(issues) - errors} 个 WARN")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
