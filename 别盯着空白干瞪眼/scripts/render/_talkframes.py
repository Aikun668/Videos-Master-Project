import json
from pathlib import Path

p = Path('scripts/preview/cache/front_actions.json')
# 相对路径可能不对，直接用绝对
p = Path(__file__).resolve().parents[1] / "preview" / "cache" / "front_actions.json"
data = json.loads(p.read_text(encoding='utf-8'))
talk = data['talk']
n = len(talk)
print('talk frames n =', n)

def describe(f, label):
    cells = f['cells']
    colors = {}
    for x, y, c in cells:
        colors.setdefault(c, []).append((x, y))
    print(f'--- frame {label}: ground={f["ground"]}, cell count={len(cells)} ---')
    for c, pts in colors.items():
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        print(f'  color {c}: n={len(pts)} x[{min(xs)},{max(xs)}] y[{min(ys)},{max(ys)}]')

describe(talk[0], 0)
describe(talk[n-1], n-1)
