"""把 frame.html 的每个镜头截成 1920x1080 PNG，并按分镜拼一张总览图。

用法: python render.py [镜头ID前缀...]   例如 python render.py 2A 4D
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
OUT = HERE / "png"
FONT = "C:/Windows/Fonts/msyh.ttc"


def render(prefixes):
    OUT.mkdir(exist_ok=True)
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto((HERE / "frame.html").as_uri())
        ids = page.evaluate("window.SHOT_IDS")
        for sid in ids:
            if prefixes and not sid.startswith(tuple(prefixes)):
                continue
            page.goto((HERE / "frame.html").as_uri() + f"?id={sid}")
            if page.evaluate("window.RENDERED") != sid:
                raise RuntimeError(f"{sid} 渲染失败: {errors}")
            page.locator("#scene").screenshot(path=str(OUT / f"{sid}.png"))
            print("rendered", sid)
        browser.close()
    if errors:
        raise RuntimeError("页面报错: " + "; ".join(errors))
    return ids


def contact_sheets(ids):
    font = ImageFont.truetype(FONT, 28)
    for board in sorted({sid[0] for sid in ids}):
        shots = [sid for sid in ids if sid.startswith(board)]
        cols, tw, th, pad, cap = 3, 640, 360, 16, 44
        rows = -(-len(shots) // cols)
        sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + cap + pad) + pad), "#211c24")
        draw = ImageDraw.Draw(sheet)
        for i, sid in enumerate(shots):
            x = pad + (i % cols) * (tw + pad)
            y = pad + (i // cols) * (th + cap + pad)
            draw.text((x, y + 4), f"镜头 {sid}", fill="#f0e6d2", font=font)
            sheet.paste(Image.open(OUT / f"{sid}.png").resize((tw, th), Image.NEAREST), (x, y + cap))
        path = OUT / f"总览_分镜{board}.png"
        sheet.save(path)
        print("sheet", path.name)


if __name__ == "__main__":
    all_ids = render(sys.argv[1:])
    contact_sheets(all_ids)
