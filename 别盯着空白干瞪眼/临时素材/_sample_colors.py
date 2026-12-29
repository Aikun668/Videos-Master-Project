from PIL import Image
from collections import Counter

files = [
    'S01a_01.20s_凌晨一点.png',
    'S01b_04.20s_星球浮现.png',
    'S02_08.30s_造神计划.png',
    'S03_10.70s_文件夹积灰.png',
    'S04_13.60s_个人网站.png',
]

regions = {
    'wall_top': (0.45, 0.02, 0.60, 0.08),
    'photo_frame': (0.06, 0.10, 0.20, 0.33),
    'photo_sunset_top': (0.09, 0.14, 0.17, 0.19),
    'photo_grass_bottom': (0.09, 0.27, 0.17, 0.31),
    'heart': (0.11, 0.10, 0.14, 0.13),
    'window_frame_outer': (0.24, 0.10, 0.42, 0.40),
    'window_pane_cloud': (0.27, 0.15, 0.34, 0.22),
    'window_pane_mountain': (0.27, 0.30, 0.34, 0.37),
    'window_sky_purple': (0.30, 0.12, 0.33, 0.14),
    'monitor_bezel': (0.43, 0.17, 0.46, 0.22),
    'browser_chrome': (0.48, 0.19, 0.60, 0.24),
    'folder_planet_icon': (0.455, 0.235, 0.48, 0.27),
    'page_white': (0.65, 0.40, 0.75, 0.50),
    'stool_cushion': (0.19, 0.78, 0.31, 0.83),
    'stool_frame': (0.20, 0.85, 0.30, 0.90),
    'desk_top': (0.55, 0.74, 0.70, 0.78),
    'plant_pot': (0.85, 0.83, 0.90, 0.87),
    'plant_leaf': (0.84, 0.76, 0.91, 0.82),
    'floor': (0.45, 0.93, 0.60, 0.98),
}

for fp in files:
    try:
        img = Image.open(fp).convert('RGB')
    except Exception as e:
        print(fp, 'ERROR', e)
        continue
    w, h = img.size
    print('====', fp, w, h)
    for name, (fx0, fy0, fx1, fy1) in regions.items():
        x0, y0, x1, y1 = int(fx0*w), int(fy0*h), int(fx1*w), int(fy1*h)
        if x1 <= x0 or y1 <= y0:
            continue
        crop = img.crop((x0, y0, x1, y1))
        pixels = list(crop.getdata())
        cnt = Counter(pixels)
        top = cnt.most_common(3)
        top_hex = [('#%02x%02x%02x' % c[0], c[1]) for c in top]
        print('  %-22s box=(%d,%d,%d,%d) top=%s' % (name, x0, y0, x1, y1, top_hex))
