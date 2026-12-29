"""2A v02。书的坐标从读者一侧定义。执笔时上臂靠住身体，四行字由笔尖实走轨迹生成。"""
from __future__ import annotations

from dataclasses import dataclass
import math

from PIL import ImageDraw

import preview_2a as art
import timeline_2a as timing

Point = tuple[float, float]


def px(point):
    return tuple(round(v) for v in point)


def radial(origin, length, degrees):
    a = math.radians(degrees)
    return origin[0]+length*math.cos(a), origin[1]+length*math.sin(a)


def page_point(across, forward, above=0):
    """across 向读者右手侧，forward 从胸前沿书脊走向桌内，above 是纸面抬高量。"""
    return 156 + 1.03*forward - .46*across, 101 - .10*forward + .54*across - above


def page_polygon(points):
    return [px(page_point(*p)) for p in points]


def draw_book(draw):
    left, right, back = -12.5, 15.5, 21.5
    outline = [(left-1,-.8), (right+.7,-.8), (right+1,back+.6), (left-.6,back+.7)]
    draw.polygon(page_polygon([(u,v,-1.5) for u,v in outline]), fill=art.EDGE)
    draw.polygon(page_polygon(outline), fill="#92654e")
    draw.polygon(page_polygon([(left,0),(0,-.6),(right,0),(right,back),(0,back-.6),(left,back)]),
                 fill="#c09570")
    draw.polygon(page_polygon([(left,.4,.8),(left+.8,back,1.3),(-3,back,1.4),
                               (0,back-.2,.3),(0,.1,.1),(-3,.2,1.0)]), fill="#e1bf90")
    draw.polygon(page_polygon([(0,.1,.1),(0,back-.2,.3),(3,back,1.0),
                               (right-.4,back,1.2),(right,.6,1.1),(4,0,.6)]), fill="#f2d49a")
    draw.line(page_polygon([(0,.2),(0,back-.4)]), fill="#9f795c")
    draw.line(page_polygon([(1.3,.7,.2),(1.3,back-.8,.2)]), fill="#e5bd89")
    draw.line(page_polygon([(right-.1,1),(right-.1,back-1)]), fill="#f7e1b5")
    for v in (4,8,12,16):
        draw.line(page_polygon([(-10.4,v,.8),(-7.2,v,.8)]), fill="#ae8c70")
        draw.line(page_polygon([(-5.6,v,.8),(-3.2,v,.8)]), fill="#ae8c70")


def corner(height):
    """读者左手侧的近角向上卷起；拇指压住的点也由同一个折面给出。"""
    def folded(u, v):
        lift = max(0.0, 1-(u+12)/8-v/8) * height
        return page_point(u+1.2*lift, v+1.4*lift, .8+4.3*lift)
    return folded


def draw_corner(draw, height):
    if height <= .03:
        return
    fold = corner(height)
    edge = [px(fold(*p)) for p in ((-12,0),(-12,6),(-9,4.2),(-5.2,.5))]
    draw.polygon(edge, fill="#eecfa0")
    draw.line(edge[:2], fill="#aa886a")
    draw.line(edge[2:], fill="#f6ddb3")


# 四行由腕部转动写出。肘不离开支点，换行只收一点前臂。
ELBOW = (160.3,104.5)
FOREARM = 7.3
NIB_LENGTH = 8.2
WRITING_ORIGIN = (113.0,55.0)
ROW_ANGLES = ((-72,25,66),(-87,22,69),(-103,27,64),(-119,31,58))


def row_geometry(row, p):
    arm_angle, start, end = ROW_ANGLES[row]
    grip = radial(ELBOW, FOREARM, arm_angle)
    nib_angle = start+(end-start)*p
    return grip, nib_angle, radial(grip,NIB_LENGTH,nib_angle)


def on_paper(row, p):
    # 一段长、一段短。笔经过词间空隙时抬起少许。
    width = timing.INK_ROWS[row][2]
    return not 2.55 < p*width < 3.55


def ink(draw, frame):
    for row, (first,last) in enumerate(timing.STROKES):
        if frame < first:
            break
        progress = min(1., (frame-first)/(last-first))
        prev = None
        for step in range(math.ceil(progress*32)+1):
            p = min(progress,step/32)
            tip = px(row_geometry(row,p)[2])
            if on_paper(row,p):
                if prev is None:
                    draw.point(tip, fill="#5b4137")
                else:
                    draw.line((prev,tip), fill="#5b4137")
                prev = tip
            else:
                prev = None


def writing_hand(frame):
    for row, (first,last) in enumerate(timing.STROKES):
        if frame <= last:
            p = timing.progress(frame,first,last)
            grip, angle, _ = row_geometry(row,p)
            lift = 0. if on_paper(row,p) else .55
            return grip, angle, lift
        if row+1<len(ROW_ANGLES) and frame<timing.STROKES[row+1][0]:
            p = timing.progress(frame,last,timing.STROKES[row+1][0])
            ease = p*p*(3-2*p)
            current, following = ROW_ANGLES[row:row+2]
            grip = radial(ELBOW, FOREARM, current[0]+(following[0]-current[0])*ease)
            return grip, current[2]+(following[1]-current[2])*ease, 1.6*math.sin(math.pi*p)
    grip, angle, _ = row_geometry(3,1.)
    return grip,angle,0.


@dataclass
class Pose:
    origin: Point
    view: int
    head_shift: Point
    head_angle: float
    blink: int
    shoulder: Point
    elbow: Point
    grip: Point
    tip: Point
    plume: Point
    anchor: Point
    far_elbow: Point
    thumb: Point
    curl: float


def pose(frame):
    # 脚和凳面保持原位，身体只随视线微微俯下。写字期间躯干和肘部固定。
    origin = timing.path(frame, ((0,(111.,54.)),(70,(111.,54.)),(102,(112.,54.5)),
                                 (127,(112.,54.5)),(147,WRITING_ORIGIN)))
    ox, oy = origin
    shoulder = ox+38.0,oy+40.5
    elbow = timing.path(frame, ((0,(152.5,101.)),(38,(154.0,100.0)),(68,(154.,100.)),
                                (99,(154.,102.)),(124,(154.,102.)),(146,ELBOW)))
    if frame < timing.STROKES[0][0]:
        first_grip, first_angle, _ = row_geometry(0,0)
        # 思考时握笔靠近喙下，压页时笔留在书边，随后直接把笔放到行首。
        grip = timing.path(frame, ((0,(156.,99.6)),(38,(162.2,95.2)),(65,(162.2,95.2)),
                                   (92,(158.,100.)),(110,(157.0,101.0)),(124,(157.,101.)),
                                   (143,(first_grip[0]-.7,first_grip[1]-.6)),(151,first_grip)))
        angle, = timing.path(frame, ((0,(108,)),(38,(134,)),(65,(134,)),(98,(73,)),
                                     (119,(73,)),(141,(40,)),(151,(first_angle,))))
        lift = (1.5*(1-timing.eased(frame,74,94))
                + 1.5*timing.eased(frame,125,143)*(1-timing.eased(frame,143,151)))
    else:
        grip, angle, lift = writing_hand(frame)
    tip = radial(grip,NIB_LENGTH,angle)
    tip = tip[0],tip[1]-lift
    plume = radial(grip,12.8,angle+174)
    plume = plume[0],plume[1]+lift*.6
    curl = timing.eased(frame,78,101)*(1-timing.eased(frame,111,timing.PAPER_FLAT))
    contact = corner(curl)(-10.5,1.0)
    if timing.PAPER_TOUCH <= frame <= timing.PAPER_FLAT:
        thumb = contact
    else:
        thumb = timing.path(frame, ((0,(153.,99.)),(72,(153.,99.)),(90,(156.,97.)),
                                    (108,corner(1)(-10.5,1)),(128,corner(0)(-10.5,1)),
                                    (143,page_point(-8,1.2,.7))))
    anchor = ox+44.,oy+39.5
    far_elbow = (anchor[0]+1.7,anchor[1]+4.2)
    hx,hy,tilt = timing.path(frame, ((0,(0,-1,-2)),(34,(0,-2,0)),(68,(0,-2,0)),
                                     (91,(.6,0,-2)),(118,(.6,0,-2)),(149,(1.1,.8,-8))))
    blink = next(((1,2,2,2,1)[frame-start] for start in (73,215) if 0<=frame-start<5),0)
    return Pose(origin,1 if frame<76 else 2,(hx,hy),tilt,blink,shoulder,elbow,grip,
                tip,plume,anchor,far_elbow,thumb,curl)


def short_sleeve(draw, shoulder, elbow, hand, near):
    # 短而连成一体的深色袖形与分镜 1 同色系；最外侧只露小手和一格袖口。
    points = [px(v) for v in (shoulder,elbow,hand)]
    draw.line(points,fill=art.EDGE,width=6,joint="curve")
    draw.line(points,fill="#50434f" if near else "#473d48",width=4,joint="curve")
    cuff = timing.mix(elbow,hand,.70)
    draw.line((px(cuff),px(hand)),fill="#796176" if near else "#635263",width=3)


def v02_hands(picture, _frame, p):
    draw = ImageDraw.Draw(picture)
    short_sleeve(draw,p.anchor,p.far_elbow,p.thumb,False)
    art.palm(draw,px(p.thumb),False)
    short_sleeve(draw,p.shoulder,p.elbow,p.grip,True)
    art.quill(draw,px(p.tip),px(p.grip),px(p.plume))
    art.palm(draw,px(p.grip))


def draw_actor_and_book(picture, frame, hand_layer=v02_hands, *, face_in_front=False):
    p = pose(frame)
    art.actor_body(picture,px(p.origin),p.view,px(p.head_shift),round(p.head_angle),p.blink,
                   rest_hand=False)
    draw = ImageDraw.Draw(picture)
    draw_book(draw)
    if p.curl > .03:
        draw_corner(draw,p.curl)
    ink(draw,frame)
    if face_in_front:
        art.place_head(picture,px(p.origin),p.view,px(p.head_shift),round(p.head_angle),p.blink)
    hand_layer(picture,frame,p)


def camera(frame):
    # 同一座书房。最后沿演员和书微调取景，近景仍同时包括脸、手和整本笔记。
    medium = (39.,28.,279.,163.)
    close = (83.,42.,251.,136.5)
    if frame <= timing.PAPER_TOUCH:
        return timing.mix(timing.FULL, medium, timing.eased(frame,65,105))
    return timing.mix(medium,close,timing.eased(frame,123,172))
