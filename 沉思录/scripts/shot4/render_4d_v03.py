"""python -B scripts/shot4/render_4d_v03.py 出 4D v03 及原速接头。"""

import render_4d_v02 as renderer
import scene_4d_v03 as shot


SEGMENT = renderer.v01.SEGMENT
OUTPUT = SEGMENT / "视频预览" / "v03" / "分镜4D_接回来_v03.mp4"
SEAM = SEGMENT / "动作核对" / "v03" / "4C尾接4D_顺词接手与夕阳.mp4"


if __name__ == "__main__":
    for filename in renderer.build(shot, output=OUTPUT, seam_output=SEAM):
        print(filename)
