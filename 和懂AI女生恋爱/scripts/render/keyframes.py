# -*- coding: utf-8 -*-
"""输出关键帧拼图，用于对照分镜检查构图和卡点帧。

用法：python keyframes.py 0.5 1.52 2.48 ...   （不给时间就用第一组默认卡点）
"""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

import group1

OUT = Path(__file__).resolve().parents[2] / "视频" / "过程文件" / "第一组_关键帧.png"
DEFAULT = [0.10, 0.60, 1.52, 1.90, 2.48, 5.52, 6.96, 7.90, 9.28, 10.00, 11.50, 12.70, 14.48, 14.90]


def main(argv: list[str]) -> int:
    times = [float(a) for a in argv] or DEFAULT
    cells = []
    for t in times:
        f = cv2.resize(group1.render(t), (640, 360), interpolation=cv2.INTER_AREA)
        cv2.putText(f, f"{t:.2f}s", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 40, 40), 2)
        cells.append(f)
    while len(cells) % 4:
        cells.append(np.zeros_like(cells[0]))
    rows = [np.concatenate(cells[i:i + 4], axis=1) for i in range(0, len(cells), 4)]
    sheet = np.concatenate(rows, axis=0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(OUT), cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR))
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
