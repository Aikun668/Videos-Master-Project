# -*- coding: utf-8 -*-
"""从 kun 的通用动作库（../通用动作/视角与动作.json）换色生成 girlfriend 动作库。
换色规则与《和懂AI女生恋爱》sprites.py 的 she 一致：棕发、粉衣、白条、深色鞋、红色发夹。
只处理单人条目；含 extra（第二个人）的组合条目跳过。重新运行即可随通用动作库更新。
用法：python -I build_girlfriend.py
"""
import json
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "通用动作" / "视角与动作.json"
W, H, GROUND_ROW = 36, 32, 27
SHE_OVERRIDE = {"h": "#7a4e36", "s": "#5a3826", "a": "#7a4e36", "b": "#ff8fb1", "k": "#39393f",
                "c": "#ffffff", "p": "#f04438", "q": "#ffd1e0"}
CLIP = {"left": 0.72, "right": 0.28, "front": 0.75}


def norm(rows):
    rows = list(rows) + [""] * (H - len(rows))
    return [r.ljust(W, ".")[:W] for r in rows[:H]]


def she_rows(rows, facing):
    rows = norm(rows)
    body_top = next((i for i, r in enumerate(rows) if "b" in r), H)
    out = []
    for i, r in enumerate(rows):
        if i >= GROUND_ROW - 2:
            r = r.replace("b", "k")
        elif i >= body_top:
            r = r.replace("h", "c")
        out.append(r)
    hair = [i for i, r in enumerate(out) if "h" in r]
    if hair:
        top = hair[0] + 1
        cols = [i for i, c in enumerate(out[top]) if c == "h"]
        if cols:
            c0 = cols[0] + round((cols[-1] - cols[0] - 2) * CLIP[facing])
            for dy, patch in ((0, "pq"), (1, "pp")):
                row = list(out[top + dy]); row[c0:c0 + 2] = patch; out[top + dy] = "".join(row)
    return out


def facing_of(item_id):
    if "left" in item_id or item_id.startswith("offer"): return "left"
    if "right" in item_id or item_id.startswith("sit"): return "right"
    return "front"


def main():
    D = json.loads(SRC.read_text(encoding="utf-8-sig"))
    pal = {**D["palette"], **SHE_OVERRIDE}
    items, skipped = [], []
    for it in D["items"]:
        fr = it.get("frames")
        if fr and any("extra" in f for f in fr): skipped.append(it["id"]); continue
        if not fr and "rows" not in it: skipped.append(it["id"]); continue
        face = facing_of(it["id"]); new = json.loads(json.dumps(it, ensure_ascii=False))
        new["facing_guess"] = face
        if fr:
            for f in new["frames"]: f["rows"] = she_rows(f["rows"], face)
        else: new["rows"] = she_rows(new["rows"], face)
        items.append(new)
    out = {"character": "girlfriend", "source": "../通用动作/视角与动作.json（换色）", "palette": pal, "items": items}
    (HERE / "girlfriend动作.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # 总览图：每个条目取首帧，8 列，3 倍放大
    cell, cols = 3, 8
    n = len(items); rowsn = (n + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * W * cell, rowsn * H * cell), (251, 250, 247, 255)); px = sheet.load()
    for k, it in enumerate(items):
        rows = it["frames"][0]["rows"] if it.get("frames") else it["rows"]
        ox, oy = (k % cols) * W * cell, (k // cols) * H * cell
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                if c != ".":
                    h = pal[c].lstrip("#"); col = (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)
                    for dy in range(cell):
                        for dx in range(cell): px[ox + x * cell + dx, oy + y * cell + dy] = col
    sheet.convert("RGB").save(HERE / "总览_各条目首帧.png")
    print("生成", n, "个条目；跳过", skipped)
    print([it["id"] + ":" + it["facing_guess"] for it in items])


main()
