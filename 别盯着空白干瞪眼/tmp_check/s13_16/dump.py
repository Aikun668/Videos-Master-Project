"""把样片或新模块的每一帧（去字幕区，4 倍抽样）存成 npy，用来逐帧比对。"""
import sys, numpy as np
which, out = sys.argv[1], sys.argv[2]
root = r"D:/My_Grand_Projects2026/Videos-Master-Project/别盯着空白干瞪眼/scripts"
if which == "sample":
    sys.path.insert(0, root + "/preview"); import clip_look as m; f = m.render
else:
    sys.path.insert(0, root + "/render"); from shots import s13_16 as m; f = m.frame
N = round((57.24 - 42.00) * 30)
arr = np.zeros((N, 235, 480, 3), np.uint8)
for i in range(N):
    t = (1260 + i) / 30
    arr[i] = np.asarray(f(t))[: 940 : 4, ::4]
np.save(out, arr)
print(which, N)
