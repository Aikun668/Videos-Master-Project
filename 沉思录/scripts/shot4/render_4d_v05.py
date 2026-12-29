"""python -B scripts/shot4/render_4d_v05.py 出低机位升拍版和原速接头。"""

import render_4d_v02 as renderer
import scene_4d_v05 as shot


SEGMENT = renderer.v01.SEGMENT
OUTPUT = SEGMENT / "视频预览" / "v05" / "分镜4D_接回来_v05.mp4"
SEAM = SEGMENT / "动作核对" / "v05" / "4C尾接4D_低机位抬升露夕阳.mp4"


if __name__ == "__main__":
    for filename in renderer.build(shot, output=OUTPUT, seam_output=SEAM):
        print(filename)
