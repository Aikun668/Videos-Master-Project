"""python -B scripts/shot4/render_4d_v04.py 出背影慢拉远版和原速接头。"""

import render_4d_v02 as renderer
import scene_4d_v04 as shot


SEGMENT = renderer.v01.SEGMENT
OUTPUT = SEGMENT / "视频预览" / "v04" / "分镜4D_接回来_v04.mp4"
SEAM = SEGMENT / "动作核对" / "v04" / "4C尾接4D_背影慢拉远露夕阳.mp4"


if __name__ == "__main__":
    for filename in renderer.build(shot, output=OUTPUT, seam_output=SEAM):
        print(filename)
