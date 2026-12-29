"""把 分镜/代码渲染/*.html 截图成 1080x1920 PNG。

用法: python scripts/render_frames.py [文件名前缀...]
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent / "分镜" / "代码渲染"
OUT = ROOT / "png"


def main(prefixes):
    OUT.mkdir(exist_ok=True)
    pages = sorted(p for p in ROOT.glob("*.html") if not prefixes or p.stem.startswith(tuple(prefixes)))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        for html in pages:
            page.goto(html.as_uri())
            page.wait_for_timeout(400)
            out = OUT / f"{html.stem}.png"
            page.screenshot(path=str(out))
            print("rendered", out.name)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1:])
