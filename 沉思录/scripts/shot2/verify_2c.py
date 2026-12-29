"""检查短手、笔尖、抽屉、海绵、液面和落滴的实际逐帧几何关系。"""

from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageDraw
import scene_2c as c
from scene_2c import med


def check_motion():
    reach = 0.0
    paper = np.asarray(c.b.PAPER[0])
    support = Image.new("1", c.slip.SIZE)
    ImageDraw.Draw(support).polygon([med.xy(*p) for p in med.TRAY_TOP], fill=1)
    feet = (
        (med.MOUTH[0] - 2.7, med.MOUTH[1] + 4.6),
        (med.MOUTH[0] + 2.2, med.MOUTH[1] + 4.6),
        (med.DRY[0], med.DRY[1] + 2.0),
        (med.SHELL[0], med.SHELL[1] + 1.16),
    )
    if not all(support.getpixel(med.xy(*point)) for point in feet):
        raise ValueError("碗足、蛋壳或干海绵没有落在抽屉板内")
    if not np.array_equal(np.asarray(c.stage(0)), np.asarray(c.b.stage(c.LAST))):
        raise ValueError("C 的起始场景与批准的 B 末帧不一致")
    for f in range(c.FRAMES):
        p = c.person(f)
        for near, target in ((True, c.near_target(f)), (False, c.far_target(f))):
            _, origin, grip = c.hands.sleeve(p, target, near=near)
            if math.dist(grip, target) > math.sqrt(2) + 0.001:
                raise ValueError(f"手掌脱离动作目标 {f}, {near}")
            shoulder = 20 if near else 22
            palm = ((grip[0] - origin[0]) // 2 - 1, (grip[1] - origin[1]) // 2 - 1)
            length = c.hands.ip.arm_length(
                (c.hands.ip.W - 1 - shoulder, 20), (c.hands.ip.W - 2 - palm[0], palm[1])
            )
            reach = max(reach, length)
            if f >= med.OPEN and (not near or med.STOP < f < med.PICK):
                mx, my = med.attached(f, med.MOUTH)
                if ((grip[0] - mx) / 9.3) ** 2 + ((grip[1] - my) / 3.6) ** 2 <= 1:
                    raise ValueError(f"空手经过了碗口 {f}")
            if f >= med.PICK and near:
                mask = med.sponge_and_liquid(f).getchannel("A")
                x, y = grip
                if (
                    mask.crop(
                        ((x - 2) * c.slip.S, (y - 2) * c.slip.S, (x + 2) * c.slip.S, (y + 2) * c.slip.S)
                    ).getbbox()
                    is None
                ):
                    raise ValueError(f"手与海绵没有接触 {f}")
        grip, nib, plume = c.pen(f)
        if abs(math.dist(grip, nib) - c.book.NIB_LENGTH) > 1e-6:
            raise ValueError(f"羽毛笔变长 {f}")
        if c.WRITE <= f <= c.WRITTEN and c.writing_contact(c.line_progress(f)):
            if (
                math.dist(nib, c.line_point(c.line_progress(f))) > 1e-6
                or not paper[round(nib[1]), round(nib[0])]
            ):
                raise ValueError(f"新墨迹不在笔尖或书页上 {f}")
        if f >= c.PARK and (
            c.pen(f) != c.pen(c.PARK) or not all(paper[round(y), round(x)] for x, y in (grip, nib, plume))
        ):
            raise ValueError(f"搁下的笔移动或悬空 {f}")
        if med.OPEN <= f <= med.STOP and c.near_target(f) != med.handle(f):
            raise ValueError(f"抽屉脱离拉手 {f}")
        if f < med.PICK and med.sponge(f) != med.attached(f, med.DRY):
            raise ValueError(f"拿起前海绵离开托板 {f}")
        if (
            med.PICK <= f <= med.DIP
            and med.sponge(f)[0] < med.DRY[0] - 0.1
            and med.sponge(f)[1] + med.HALF_H >= med.MOUTH[1]
        ):
            raise ValueError(f"海绵横向穿过碗沿 {f}")
        if (f < med.TOUCH and med.wet(f)) or (f >= med.HOLD and not med.wet(f)):
            raise ValueError(f"海绵干湿状态错误 {f}")
        if med.TOUCH <= f < med.RELEASE and abs(med.sponge(f)[0] - med.MOUTH[0]) > 0.01:
            raise ValueError(f"蘸取位置偏离碗口 {f}")
        if med.RELEASE <= f <= med.IMPACT:
            x, y = med.drop(f)
            if abs(x - med.DROP_START[0]) > 0.001 or y > med.MOUTH[1] or not med.wet(f):
                raise ValueError(f"滴落位置或状态错误 {f}")
    if med.drop(med.IMPACT)[1] != med.MOUTH[1] or med.drop(med.IMPACT - 1)[1] >= med.MOUTH[1]:
        raise ValueError("液滴撞击液面的时刻错误")
    return {
        "动画帧": c.FRAMES,
        "短手活动上限": round(c.hands.HOLD_REACH, 3),
        "实际最大": round(reach, 3),
        "海绵首次触液帧": med.TOUCH,
        "液滴离开帧": med.RELEASE,
        "落入碗中帧": med.IMPACT,
    }


if __name__ == "__main__":
    print(check_motion())
