"""IP 人物精灵：统一读取素材库的静态视角、序列帧和正面动作帧。

所有精灵都转成 Sprite(cells, ground, anchor)：
- cells: (x, y, color) 逻辑像素
- ground: 脚底边界行（画到 feet_y 时，该行对齐 feet_y）
- anchor: 水平锚点（画到 cx 时对齐 cx）
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
ASSET_JSON = ROOT.parent / "素材库" / "Character" / "通用动作" / "视角与动作.json"
ACTION_JSON = ROOT / "scripts" / "preview" / "cache" / "front_actions.json"

_DATA = json.loads(ASSET_JSON.read_text(encoding="utf-8"))
PALETTE: dict[str, str] = _DATA["palette"]
ITEMS = {it["id"]: it for it in _DATA["items"]}


@dataclass(frozen=True)
class Sprite:
    cells: tuple[tuple[int, int, str], ...]
    ground: float
    anchor: float

    def mirrored(self) -> "Sprite":
        flipped = tuple((round(2 * self.anchor - x - 1), y, c) for x, y, c in self.cells)
        return Sprite(flipped, self.ground, self.anchor)


def _from_rows(rows: list[str]) -> Sprite:
    cells = tuple(
        (x, y, PALETTE[ch]) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in PALETTE
    )
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    return Sprite(cells, max(ys) + 1, (min(xs) + max(xs) + 1) / 2)


@lru_cache(maxsize=None)
def view(view_id: str) -> Sprite:
    """静态视角，如 view-front / view-back / view-rear-quarter。"""
    return _from_rows(ITEMS[view_id]["rows"])


@lru_cache(maxsize=None)
def sequence(item_id: str) -> tuple[tuple[Sprite, float], ...]:
    """序列帧（turn-back、walk-left 等），返回 (精灵, 时长秒)。"""
    return tuple((_from_rows(f["rows"]), f.get("ms", 200) / 1000) for f in ITEMS[item_id]["frames"])


@lru_cache(maxsize=1)
def _actions() -> dict:
    return json.loads(ACTION_JSON.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _action_anchor() -> float:
    xs = [c[0] for c in _actions()["neutral"][0]["cells"]]
    return (min(xs) + max(xs) + 1) / 2


def action(name: str, local_t: float, loop: bool = True) -> Sprite:
    """正面动作（idle/think/shake/nod/surprise/walk…）按 30fps 取帧。"""
    frames = _actions()[name]
    i = int(local_t * 30)
    i = i % len(frames) if loop else min(i, len(frames) - 1)
    f = frames[i]
    cells = tuple((x, y, c) for x, y, c in f["cells"])
    return Sprite(cells, f["ground"], _action_anchor())


def play_sequence(item_id: str, local_t: float) -> Sprite:
    """按每帧时长播放一次序列，播完停在最后一帧。"""
    acc = 0.0
    frames = sequence(item_id)
    for spr, dur in frames:
        acc += dur
        if local_t < acc:
            return spr
    return frames[-1][0]


def draw(img: Image.Image, spr: Sprite, cx: float, feet_y: float, scale: int = 1) -> None:
    d = ImageDraw.Draw(img)
    for x, y, col in spr.cells:
        px = round(cx + (x - spr.anchor) * scale)
        py = round(feet_y - (spr.ground - y) * scale)
        d.rectangle([px, py, px + scale - 1, py + scale - 1], fill=col)
