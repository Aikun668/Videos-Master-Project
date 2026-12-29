"""镜头1-3 专用渲染驱动：组装 DATA + engine/actors/world/room/act1_v2 脚本成一个离线页面，
用本机 headless Chromium 画出 Canvas 后导出精确帧号的 PNG 序列。结构仿旧项目 scripts/render.py，
按本次任务简化（不含交互预览 UI，只保留 frameAt/pngFrame 导出能力）。"""
from pathlib import Path
import argparse, base64, json, time
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
ASSETS = ROOT.parent / '素材库'
CHAR = ASSETS / 'Character/通用动作'
KE = ASSETS / '其他素材/摆件道具/小克/素材信息.json'
BOARD = ROOT / '分镜/卡点_镜头1-3.json'
VIDEO = ROOT / '视频'
PAGE = VIDEO / '预览' / '镜头1-3_渲染页.html'
FILES = 'engine actors world room act1_v2'.split()


def read(p):
    return p.read_text(encoding='utf8')


def load(p):
    return json.loads(read(p))


def glyphs(chars):
    font = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 12)
    out = {}
    for ch in chars:
        w = round(font.getlength(ch))
        if w < 1:
            continue
        mask = Image.new('L', (w, 12))
        ImageDraw.Draw(mask).text((0, 0), ch, font=font, fill=255)
        out[ch] = [w, [sum(1 << x for x in range(w) if mask.getpixel((x, y)) > 105) for y in range(12)]]
    return out


def prepare():
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    scripts = '\n'.join(read(SRC / (x + '.js')) for x in FILES)
    board = load(BOARD)
    data = dict(
        kun=load(CHAR / '视角与动作.json'),
        ke=load(KE),
        board=board,
        font=glyphs(' ?!0123456789:'),  # 0-9 和冒号给墙上的数字小闹钟用，? 和 ! 给镜头2的愤怒气泡用
    )
    html = '<!doctype html><html><head><meta charset="utf-8"></head><body><script>\n'
    html += 'const DATA=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + ';\n'
    html += scripts
    html += '\n</script></body></html>'
    PAGE.write_text(html, encoding='utf8')
    return board


def browser_path():
    loc = Path.home() / 'AppData/Local/ms-playwright'
    opts = sorted(loc.glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'), reverse=True)
    opts.extend([Path('C:/Program Files/Google/Chrome/Application/chrome.exe'), Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')])
    return str(next(p for p in opts if p.exists()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['check', 'export', 'sample'], required=True)
    ap.add_argument('--out', default=str(VIDEO / '中间文件' / '镜头1-3_v01'))
    ap.add_argument('--frames', default='')
    ap.add_argument('--scale', type=int, default=4)
    ap.add_argument('--resume', action='store_true')
    args = ap.parse_args()
    board = prepare()
    total = board['frames']
    if args.frames:
        ids = []
        for r in args.frames.split(','):
            a, _, b = r.partition('-')
            ids += list(range(int(a), int(b or a) + 1))
    else:
        ids = list(range(total))
    out = Path(args.out)
    if args.mode != 'check':
        out.mkdir(parents=True, exist_ok=True)
    start = time.time()
    n = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=browser_path(), headless=True,
                                      args=['--disable-background-networking', '--disable-extensions', '--disable-gpu'])
        page = browser.new_page(viewport={'width': 1080, 'height': 680})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.route('http://**/*', lambda r: r.abort())
        page.route('https://**/*', lambda r: r.abort())
        page.goto(PAGE.resolve().as_uri())
        if errors:
            raise RuntimeError(errors)
        print('Renderer ready, roles=', page.evaluate('Object.keys(roles)'), 'frames to process=', len(ids), flush=True)
        for num in ids:
            try:
                if args.mode == 'check':
                    page.evaluate('n=>{frameAt(n,1);if(!Number.isFinite(cam.z+cam.x+cam.y+cam.dx+cam.dy))throw Error("Invalid camera "+n)}', num)
                else:
                    p = out / f'{num:05d}.png'
                    if args.resume and p.exists() and p.stat().st_size > 6500:
                        continue
                    raw = page.evaluate('([n,z])=>pngFrame(n,z)', [num, args.scale])
                    p.write_bytes(base64.b64decode(raw))
                n += 1
            except Exception as e:
                raise RuntimeError(f'Frame {num} failed: {e}') from e
            if n % 100 == 0:
                print(n, '/', len(ids), round(time.time() - start, 1), 's', flush=True)
        if errors:
            raise RuntimeError(errors)
        browser.close()
    print('DONE', args.mode, n, 'frames', round(time.time() - start, 1), 's ->', out, flush=True)


if __name__ == '__main__':
    main()
