# -*- coding: utf-8 -*-
"""按 视频/timeline.json 逐帧合成竖屏成片。不修改 timeline 的 start/end 和参数。"""
from __future__ import annotations

import argparse
import multiprocessing as mp
import os
import hashlib
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
TL_PATH = ROOT / "视频" / "timeline.json"
OUT_DIR = ROOT / "视频" / "输出"
SUBS_JSON = ROOT / "视频" / "subs.json"
W, H = 1080, 1920


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def smoothstep_s(p: float) -> float:
    p = 0.0 if p < 0.0 else 1.0 if p > 1.0 else p
    return p * p * (3.0 - 2.0 * p)


def hex_rgb(s: str) -> np.ndarray:
    s = s.lstrip("#")
    return np.array([int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)], dtype=np.float32) / 255.0


def load_font(size: int = 45):
    vf = Path("C:/Windows/Fonts/NotoSansSC-VF.ttf")
    medium_otf = Path("C:/Windows/Fonts/Noto Sans SC Medium (TrueType).otf")
    msyh = Path("C:/Windows/Fonts/msyh.ttc")
    if vf.exists():
        try:
            font = ImageFont.truetype(str(vf), size=size)
            if hasattr(font, "set_variation_by_name"):
                try:
                    font.set_variation_by_name("Medium")
                    return font, str(vf) + " (Medium)"
                except Exception:
                    pass
            if hasattr(font, "set_variation_by_axes"):
                try:
                    font.set_variation_by_axes([500])
                    return font, str(vf) + " (axis 500)"
                except Exception:
                    pass
            return font, str(vf)
        except Exception:
            pass
    if medium_otf.exists():
        return ImageFont.truetype(str(medium_otf), size=size), str(medium_otf)
    if msyh.exists():
        return ImageFont.truetype(str(msyh), size=size), str(msyh)
    for p in Path("C:/Windows/Fonts").glob("*"):
        if p.suffix.lower() in {".ttf", ".ttc", ".otf"} and "noto" in p.name.lower():
            try:
                return ImageFont.truetype(str(p), size=size), str(p)
            except Exception:
                continue
    return ImageFont.load_default(), "default"


def clamp_center(cx, cy, z):
    cw, ch = W / z, H / z
    cx_c = cw / 2.0 if cx < cw / 2.0 else (W - cw / 2.0 if cx > W - cw / 2.0 else float(cx))
    cy_c = ch / 2.0 if cy < ch / 2.0 else (H - ch / 2.0 if cy > H - ch / 2.0 else float(cy))
    return cx_c, cy_c, cw, ch


def crop_resize(img, cx, cy, z):
    cx, cy, cw, ch = clamp_center(cx, cy, z)
    M = np.array(
        [[cw / W, 0.0, cx - cw / 2.0], [0.0, ch / H, cy - ch / 2.0]],
        dtype=np.float32,
    )
    out = cv2.warpAffine(
        img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
    )
    return out, (cx, cy, cw, ch)


def camera_at(shot, t, meta, freeze=None):
    cam = shot["camera"]
    start, end = shot["start"], shot["end"]
    if freeze is None:
        u = 0.0 if end <= start else (t - start) / (end - start)
        u = 0.0 if u < 0.0 else 1.0 if u > 1.0 else u
        if cam.get("ease", "inout") == "inout":
            u = smoothstep_s(u)
    else:
        u = float(freeze)
    z0, z1 = cam["zoom"]
    f0, f1 = cam["focus"]
    z = z0 + (z1 - z0) * u
    fx = f0[0] + (f1[0] - f0[0]) * u
    fy = f0[1] + (f1[1] - f0[1]) * u
    sway = float(meta.get("sway_px", 0))
    fx += sway * np.sin(2 * np.pi * t / 9.3)
    fy += sway * np.sin(2 * np.pi * t / 11.1 + 1.2)
    return z, fx, fy


def light_drive(light, t, start, end):
    typ = light["type"]
    amp = float(light.get("amp", 0))
    extra = 0.0
    if typ == "lamp":
        n = 0.85 * np.sin(2 * np.pi * t / 7.4) + 0.15 * np.sin(2 * np.pi * t / 0.31)
        if light.get("glitch") and 0.15 <= (t % 8.0) < 0.25:
            n = -1.0
        n = float(n)
    elif typ == "candle":
        n = (
            0.40 * np.sin(2 * np.pi * t / 0.87)
            + 0.28 * np.sin(2 * np.pi * t / 0.41 + 0.6)
            + 0.20 * np.sin(2 * np.pi * t / 0.23 + 1.4)
            + 0.12 * np.sin(2 * np.pi * t / 0.11 + 2.1)
        )
        ph = t % 4.6
        if 0.0 <= ph < 0.22:
            n -= 0.7 * np.sin(np.pi * ph / 0.22)
        n = -1.0 if n < -1.0 else 1.0 if n > 1.0 else float(n)
    elif typ == "screen":
        k = int(t * 4.0)
        n = float(np.random.RandomState(10007 + k).uniform(-1.0, 1.0))
    elif typ == "glow":
        n = float(np.sin(2 * np.pi * t / float(light.get("period", 4.0))))
    elif typ == "window":
        n = float(0.5 * np.sin(2 * np.pi * t / 13.0))
        rise = float(light.get("rise", 0.0))
        u = 0.0 if end <= start else (t - start) / (end - start)
        u = 0.0 if u < 0.0 else 1.0 if u > 1.0 else u
        extra = rise * u
    else:
        n = 0.0
    return n, amp, extra


def src_to_out(x, y, cx, cy, z):
    return (x - cx) * z + W / 2.0, (y - cy) * z + H / 2.0


def build_dust(shot):
    dust = shot.get("dust")
    if not dust:
        return None
    rng = np.random.RandomState(int(dust.get("seed", 1)))
    n = int(dust["n"])
    light = shot.get("light")
    zones = dust.get("zones", "light")
    xs = np.empty(n, np.float32)
    ys = np.empty(n, np.float32)
    size = np.empty(n, np.float32)
    speed = np.empty(n, np.float32)
    alpha = np.empty(n, np.float32)
    phase = np.empty(n, np.float32)
    wphase = np.empty(n, np.float32)
    zone_i = np.empty(n, np.int32)
    for i in range(n):
        zi = 0
        if zones == "light" and light:
            ang = rng.uniform(0, 2 * np.pi)
            rad = float(light["r"]) * 0.9 * np.sqrt(rng.uniform(0, 1))
            xs[i] = float(light["x"]) + rad * np.cos(ang)
            ys[i] = float(light["y"]) + rad * np.sin(ang)
        elif isinstance(zones, list):
            zi = i % len(zones)
            x0, y0, x1, y1 = zones[zi]
            xs[i] = rng.uniform(x0, x1)
            ys[i] = rng.uniform(y0, y1)
        else:
            xs[i] = rng.uniform(0, W)
            ys[i] = rng.uniform(0, H)
        size[i] = rng.uniform(*dust["size"])
        speed[i] = rng.uniform(*dust["speed"])
        alpha[i] = rng.uniform(*dust["alpha"])
        phase[i] = rng.uniform(0, 2 * np.pi)
        wphase[i] = rng.uniform(0, 2 * np.pi)
        zone_i[i] = zi
    return {
        "x0": xs,
        "y0": ys,
        "size": size,
        "speed": speed,
        "alpha": alpha,
        "phase": phase,
        "wphase": wphase,
        "zone_i": zone_i,
        "color": hex_rgb(dust["color"]),
        "dir": dust.get("dir", [0, -1]),
        "wobble": float(dust.get("wobble", 0)),
        "zones": zones,
    }


class Engine:
    def __init__(self):
        self.tl = json.loads(TL_PATH.read_text(encoding="utf-8"))
        self.meta = self.tl["meta"]
        self.shots = self.tl["shots"]
        self.fps = int(self.meta["fps"])
        self.duration = float(self.shots[-1]["end"])
        self.nframes = int(round(self.duration * self.fps))
        self.timeline_sha = sha256_file(TL_PATH)
        self.images = {}
        for s in self.shots:
            p = ROOT / s["image"]
            bgr = cv2.imread(str(p), cv2.IMREAD_COLOR)
            if bgr is None:
                raise SystemExit("读不到图: " + str(p))
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
            self.images[s["id"]] = np.ascontiguousarray(rgb)
        self.dust = {s["id"]: build_dust(s) for s in self.shots}
        g = int(self.meta.get("grain_fps", 12))
        rng = np.random.RandomState(2026)
        self.grain_amp = float(self.meta.get("grain", 0.035))
        self.grain_fps = g
        self.grains = [rng.rand(H, W, 1).astype(np.float32) for _ in range(max(g, 1))]
        self.dither = (rng.rand(H, W, 3).astype(np.float32) - 0.5) * 0.35
        self.subs = []
        if SUBS_JSON.exists():
            self.subs = json.loads(SUBS_JSON.read_text(encoding="utf-8"))
        self.sub_y = float(self.meta.get("subtitle_y", 1740))
        self.font, self.font_name = load_font(45)
        self.sub_cache = {}
        # 预分配光罩网格
        self.ys = np.arange(H, dtype=np.float32)[:, None]
        self.xs = np.arange(W, dtype=np.float32)[None, :]
        self.mask_buf = np.empty((H, W), dtype=np.float32)
        self.luma_step = 4
        # 软尘埃精灵：半径 1..12
        self.sprites = {}
        for r in range(1, 13):
            s = r * 2 + 3
            yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
            cy = cx = (s - 1) / 2.0
            d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            spr = np.clip(1.0 - d / max(r, 0.5), 0.0, 1.0)
            spr = (spr * spr * (3.0 - 2.0 * spr)).astype(np.float32)
            self.sprites[r] = spr
        self.clamp_notes = []
        self.clamped_shots = set()
        for s in self.shots:
            for freeze, label in ((0, "start"), (1, "end")):
                cam = s["camera"]
                z0, z1 = cam["zoom"]
                f0, f1 = cam["focus"]
                z_ns = z0 if freeze == 0 else z1
                fx_ns, fy_ns = (f0 if freeze == 0 else f1)
                cx, cy, cw, ch = clamp_center(fx_ns, fy_ns, z_ns)
                if abs(cx - fx_ns) > 0.05 or abs(cy - fy_ns) > 0.05:
                    self.clamped_shots.add(s["id"])
                    self.clamp_notes.append(
                        {
                            "id": s["id"],
                            "at": label,
                            "z": z_ns,
                            "authored_focus": [fx_ns, fy_ns],
                            "clamped_focus": [round(cx, 2), round(cy, 2)],
                            "crop": [round(cw, 2), round(ch, 2)],
                        }
                    )

    def radial_mask(self, ox, oy, radius, out=None):
        r = max(float(radius), 1.0)
        # (xs-ox)^2 + (ys-oy)^2 写入 mask_buf
        buf = self.mask_buf if out is None else out
        np.sqrt((self.xs - ox) ** 2 + (self.ys - oy) ** 2, out=buf)
        buf /= r
        np.subtract(1.0, buf, out=buf)
        np.clip(buf, 0.0, 1.0, out=buf)
        # smoothstep in-place: u^2 * (3-2u)
        tmp = buf * buf
        buf *= -2.0
        buf += 3.0
        buf *= tmp
        return buf

    def prerender_sub(self, cue):
        key = tuple(cue["lines"])
        if key in self.sub_cache:
            return self.sub_cache[key]
        lines = cue["lines"]
        line_h = 62
        last_cy = self.sub_y
        first_cy = last_cy - line_h * (len(lines) - 1)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        fill = (242, 238, 230, 255)
        stroke = (12, 10, 8, 255)
        shadow = (0, 0, 0, 140)
        for i, line in enumerate(lines):
            cy = first_cy + i * line_h
            bbox = draw.textbbox((0, 0), line, font=self.font, stroke_width=2)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            x = (W - tw) / 2 - bbox[0]
            y = cy - th / 2 - bbox[1]
            draw.text((x + 2, y + 2), line, font=self.font, fill=shadow, stroke_width=2, stroke_fill=shadow)
            draw.text((x, y), line, font=self.font, fill=fill, stroke_width=2, stroke_fill=stroke)
        arr = np.array(img, dtype=np.uint8)
        # 只保留有像素的行带，减少合成成本
        alpha = arr[:, :, 3]
        rows = np.where(alpha.max(axis=1) > 0)[0]
        cols = np.where(alpha.max(axis=0) > 0)[0]
        if len(rows) == 0 or len(cols) == 0:
            rec = {"box": (0, 0, 0, 0), "rgba": arr[0:0, 0:0]}
        else:
            y0, y1 = int(rows[0]), int(rows[-1]) + 1
            x0, x1 = int(cols[0]), int(cols[-1]) + 1
            rec = {"box": (y0, y1, x0, x1), "rgba": arr[y0:y1, x0:x1]}
        self.sub_cache[key] = rec
        return rec

    def apply_light(self, img, shot, t, cx, cy, z):
        light = shot.get("light")
        if not light:
            return img, 0.0
        n, amp, extra = light_drive(light, t, shot["start"], shot["end"])
        ox, oy = src_to_out(float(light["x"]), float(light["y"]), cx, cy, z)
        rad = float(light["r"]) * z
        mask = self.radial_mask(ox, oy, rad)
        k = amp * n + extra
        # img * (1 + k * mask)
        out = img * (1.0 + k * mask[:, :, None])
        step = self.luma_step
        ms = mask[::step, ::step]
        wsum = float(ms.sum())
        if wsum > 1:
            sl = out[::step, ::step]
            luma = 0.2126 * sl[:, :, 0] + 0.7152 * sl[:, :, 1] + 0.0722 * sl[:, :, 2]
            mean = float((luma * ms).sum() / wsum) * 255.0
        else:
            mean = 0.0
        return out, mean

    def apply_dust_and_accent(self, img, shot, spec, t, cx, cy, z):
        out = img
        if spec is not None:
            color = spec["color"]
            light = shot.get("light")
            dx, dy = spec["dir"]
            wob = spec["wobble"]
            x = spec["x0"] + dx * spec["speed"] * t + wob * np.sin(t * 1.7 + spec["wphase"])
            y = spec["y0"] + dy * spec["speed"] * t
            zones = spec["zones"]
            # 折回光区
            if zones == "light" and light:
                lx, ly = float(light["x"]), float(light["y"])
                rmax = float(light["r"]) * 0.9
                vx = x - lx
                vy = y - ly
                d = np.sqrt(vx * vx + vy * vy)
                over = d > rmax
                if np.any(over):
                    inv = np.zeros_like(d)
                    np.divide(1.0, d, out=inv, where=d > 1e-6)
                    x = np.where(over, lx - vx * inv * (rmax * 0.85), x)
                    y = np.where(over, ly - vy * inv * (rmax * 0.85), y)
                d2 = np.sqrt((x - lx) ** 2 + (y - ly) ** 2)
                r = float(light["r"])
                u = np.clip(1.0 - d2 / max(r, 1.0), 0.0, 1.0)
                att = u * u * (3.0 - 2.0 * u)
            else:
                att = np.ones(x.shape, dtype=np.float32)
                if isinstance(zones, list) and zones:
                    for i in range(x.shape[0]):
                        x0, y0, x1, y1 = zones[int(spec["zone_i"][i]) % len(zones)]
                        ww = max(x1 - x0, 1.0)
                        hh = max(y1 - y0, 1.0)
                        x[i] = x0 + (x[i] - x0) % ww
                        y[i] = y0 + (y[i] - y0) % hh
            flick = 0.65 + 0.35 * np.sin(t * 5.0 + spec["phase"])
            a = spec["alpha"] * att * flick
            acc = np.zeros((H, W), dtype=np.float32)
            ox = (x - cx) * z + W / 2.0
            oy = (y - cy) * z + H / 2.0
            rads = np.maximum(spec["size"] * z, 1.0)
            for i in range(x.shape[0]):
                if a[i] <= 0.02:
                    continue
                if ox[i] < -5 or oy[i] < -5 or ox[i] > W + 5 or oy[i] > H + 5:
                    continue
                rad = int(round(rads[i]))
                if rad < 1:
                    rad = 1
                if rad > 12:
                    rad = 12
                spr = self.sprites[rad]
                ss = spr.shape[0]
                x_int = int(round(ox[i] - (ss - 1) / 2.0))
                y_int = int(round(oy[i] - (ss - 1) / 2.0))
                y0 = 0 if y_int < 0 else y_int
                x0 = 0 if x_int < 0 else x_int
                y1 = H if y_int + ss > H else y_int + ss
                x1 = W if x_int + ss > W else x_int + ss
                sy0 = y0 - y_int
                sx0 = x0 - x_int
                sy1 = sy0 + (y1 - y0)
                sx1 = sx0 + (x1 - x0)
                if y1 <= y0 or x1 <= x0:
                    continue
                acc[y0:y1, x0:x1] += spr[sy0:sy1, sx0:sx1] * float(a[i])
            out = out + acc[:, :, None] * color[None, None, :]
        accent = shot.get("accent")
        if accent:
            col = hex_rgb(accent["color"])
            av = float(accent["base"]) + float(accent["amp"]) * (
                0.5 + 0.5 * np.sin(2 * np.pi * t / float(accent["period"]))
            )
            ox, oy = src_to_out(float(accent["x"]), float(accent["y"]), cx, cy, z)
            rad = float(accent["r"]) * z
            mask = self.radial_mask(ox, oy, rad)
            out = out + (mask * av)[:, :, None] * col[None, None, :]
        return out

    def transition_weight(self, t, shot):
        tr = shot["transition_in"]
        typ = tr["type"]
        dur = float(tr.get("dur", 0) or 0)
        start = shot["start"]
        if typ == "cut" or dur <= 0:
            return typ, 1.0, 0.0
        if typ == "fade_in":
            u = 0.0 if dur <= 0 else (t - start) / dur
            u = 0.0 if u < 0.0 else 1.0 if u > 1.0 else u
            return typ, u, 0.0
        half = dur / 2.0
        a, b = start - half, start + half
        if t <= a:
            return typ, 0.0, 1.0
        if t >= b:
            return typ, 1.0, 0.0
        u = (t - a) / dur
        if typ == "dissolve":
            return typ, float(u), 0.0
        if typ == "dip":
            if u < 0.5:
                return typ, 0.0, float(1.0 - 2.0 * u)
            return typ, float(2.0 * u - 1.0), 0.0
        return typ, 1.0, 0.0

    def shot_index_at(self, t):
        # 以各镜 transition_in 窗口左端为起点；后一镜的转场前半段归后一镜。
        chosen = 0
        for i, s in enumerate(self.shots):
            typ = s["transition_in"]["type"]
            dur = float(s["transition_in"].get("dur", 0) or 0)
            if typ in ("fade_in", "cut") or dur <= 0:
                left = s["start"]
            else:
                left = s["start"] - dur / 2.0
            if t >= left:
                chosen = i
        return chosen

    def render_shot(self, shot, t, freeze):
        img = self.images[shot["id"]]
        z, fx, fy = camera_at(shot, t, self.meta, freeze=freeze)
        frame, (cx, cy, cw, ch) = crop_resize(img, fx, fy, z)
        frame, light_mean = self.apply_light(frame, shot, t, cx, cy, z)
        gi = int(t * self.grain_fps) % len(self.grains)
        frame = frame + self.grain_amp * (self.grains[gi] - 0.5)
        frame = self.apply_dust_and_accent(frame, shot, self.dust[shot["id"]], t, cx, cy, z)
        return frame, light_mean, (cx, cy, z, cw, ch)

    def render_picture(self, t):
        idx = self.shot_index_at(t)
        shot = self.shots[idx]
        typ, a_curr, a_prev = self.transition_weight(t, shot)
        dur = float(shot["transition_in"].get("dur", 0) or 0)

        if typ == "fade_in":
            freeze = 0 if t < shot["start"] + dur else None
            cur, lmean, cam = self.render_shot(shot, t, freeze=freeze)
            frame = cur * a_curr
            light_mean = lmean * a_curr
        elif typ == "dissolve" and idx > 0 and dur > 0:
            half = dur / 2.0
            if shot["start"] - half <= t <= shot["start"] + half:
                prev = self.shots[idx - 1]
                fr_prev, lm0, _ = self.render_shot(prev, t, freeze=1)
                fr_cur, lm1, cam = self.render_shot(shot, t, freeze=0)
                frame = fr_prev * (1.0 - a_curr) + fr_cur * a_curr
                light_mean = lm0 * (1.0 - a_curr) + lm1 * a_curr
            else:
                frame, light_mean, cam = self.render_shot(shot, t, freeze=None)
        elif typ == "dip" and idx > 0 and dur > 0:
            half = dur / 2.0
            a0, b0 = shot["start"] - half, shot["start"] + half
            if t < a0:
                frame, light_mean, cam = self.render_shot(self.shots[idx - 1], t, freeze=None)
            elif t > b0:
                frame, light_mean, cam = self.render_shot(shot, t, freeze=None)
            elif a_prev > 0:
                fr_prev, lm0, cam = self.render_shot(self.shots[idx - 1], t, freeze=1)
                frame = fr_prev * a_prev
                light_mean = lm0 * a_prev
            else:
                fr_cur, lm1, cam = self.render_shot(shot, t, freeze=0)
                frame = fr_cur * a_curr
                light_mean = lm1 * a_curr
        else:
            frame, light_mean, cam = self.render_shot(shot, t, freeze=None)

        return frame, light_mean, shot["id"], typ, cam

    def end_fade_k(self, t):
        fade = float(self.meta.get("end_fade", 0))
        t_last = (self.nframes - 1) / self.fps
        if fade <= 0:
            return 1.0
        fade_start = self.duration - fade
        if t < fade_start:
            return 1.0
        if t >= t_last - 1e-9:
            return 0.0
        return max(0.0, (t_last - t) / max(t_last - fade_start, 1e-6))

    def apply_end_fade(self, frame, light_mean, t):
        k = self.end_fade_k(t)
        if k == 1.0:
            return frame, light_mean
        return frame * k, light_mean * k

    def composite_subs_u8(self, u8, t, k=1.0):
        """在 uint8 画面的字幕行带上叠字，并让字幕随片尾 k 一起淡出。"""
        fade = 0.12
        for cue in self.subs:
            if t < cue["start"] or t > cue["end"]:
                continue
            rec = self.prerender_sub(cue)
            y0, y1, x0, x1 = rec["box"]
            if y1 <= y0:
                break
            a = 1.0
            if t < cue["start"] + fade:
                a = (t - cue["start"]) / fade
            elif t > cue["end"] - fade:
                a = (cue["end"] - t) / fade
            a = 0.0 if a < 0.0 else 1.0 if a > 1.0 else a
            a *= k
            patch = rec["rgba"]
            alpha = (patch[:, :, 3].astype(np.float32) * (a / 255.0))[:, :, None]
            roi = u8[y0:y1, x0:x1].astype(np.float32)
            rgb = patch[:, :, :3].astype(np.float32)
            blended = roi * (1.0 - alpha) + rgb * alpha
            u8[y0:y1, x0:x1] = np.clip(blended, 0, 255).astype(np.uint8)
            break
        return u8

    def render_frame(self, t, with_subs=False):
        frame, light_mean, sid, typ, cam = self.render_picture(t)
        k = self.end_fade_k(t)
        if k != 1.0:
            frame = frame * k
        u8 = self.to_u8(frame)
        if with_subs:
            u8 = self.composite_subs_u8(u8, t, k=1.0)  # 画面已乘 k，字幕再乘一次会过暗；上面 rgb 已在变暗画面上合成
            # 不对：字幕应随 end_fade 一起变暗。画面已 *k，再叠未乘 k 的字幕会显得字还亮。
            # 因此字幕 alpha 与 rgb 都应乘 k——这里画面已暗，改用乘 k 的字幕色。
        return u8, light_mean, sid, typ, cam

    def to_u8(self, frame):
        x = frame * 255.0 + self.dither
        np.clip(x, 0, 255, out=x)
        return x.astype(np.uint8)




_ENG = None
_NEED_SUBS = True


def _init_worker(need_subs):
    global _ENG, _NEED_SUBS
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    cv2.setNumThreads(1)
    _NEED_SUBS = bool(need_subs)
    _ENG = Engine()
    for cue in _ENG.subs:
        _ENG.prerender_sub(cue)


def _render_i(i):
    t = i / _ENG.fps
    pic, lmean, sid, typ, cam = _ENG.render_picture(t)
    k = _ENG.end_fade_k(t)
    faded = pic * k if k != 1.0 else pic
    u8 = _ENG.to_u8(faded)
    b0 = u8.tobytes()
    b1 = None
    if _NEED_SUBS:
        u8s = u8.copy()
        _ENG.composite_subs_u8(u8s, t, k=k)
        b1 = u8s.tobytes()
    return i, b0, b1, sid, float(lmean)


def clone_engine(eng):
    n = Engine.__new__(Engine)
    n.__dict__.update(eng.__dict__)
    n.mask_buf = np.empty((H, W), np.float32)
    return n


def iter_rendered_frames(f0, f1, need_subs, nworkers, base_eng):
    """线程池渲染（共享原图，不经进程管道传帧，避免 WinError 1450）。"""
    for cue in base_eng.subs:
        base_eng.prerender_sub(cue)
    tls = threading.local()

    def work(i):
        e = getattr(tls, "eng", None)
        if e is None:
            e = clone_engine(base_eng)
            tls.eng = e
        t = i / e.fps
        pic, lmean, sid, typ, cam = e.render_picture(t)
        k = e.end_fade_k(t)
        faded = pic * k if k != 1.0 else pic
        u8 = e.to_u8(faded)
        b0 = u8.tobytes()
        b1 = None
        if need_subs:
            u8s = u8.copy()
            e.composite_subs_u8(u8s, t, k=k)
            b1 = u8s.tobytes()
        return i, b0, b1, sid, float(lmean)

    if nworkers <= 1:
        for i in range(f0, f1):
            yield work(i)
        return
    from concurrent.futures import ThreadPoolExecutor
    batch = max(nworkers * 2, 8)
    with ThreadPoolExecutor(max_workers=nworkers) as ex:
        for start in range(f0, f1, batch):
            idxs = list(range(start, min(start + batch, f1)))
            for item in ex.map(work, idxs):
                yield item


def start_ffmpeg(path: Path, fps: int, audio: Path, t0: float, t1: float, log_path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    dur = t1 - t0
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
        "-ss",
        f"{t0:.4f}",
        "-t",
        f"{dur:.4f}",
        "-i",
        str(audio),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-preset",
        "medium",
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(fps),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-shortest",
        str(path),
    ]
    logf = open(log_path, "wb")
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=logf,
        cwd=str(ROOT),
        bufsize=8 * 1024 * 1024,
    )
    proc._logf = logf
    return proc


def run(args):
    t_wall0 = time.time()
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")
    cv2.setNumThreads(1)
    eng = Engine()
    audio = ROOT / eng.meta["audio"]
    if args.test is not None:
        start_s, end_s = 0.0, float(args.test)
        out_paths = [OUT_DIR / "test.mp4"]
        with_subs_flags = [True]
    elif args.range:
        start_s, end_s = float(args.range[0]), float(args.range[1])
        out_paths = [OUT_DIR / ("range_%.0f_%.0f.mp4" % (start_s, end_s))]
        with_subs_flags = [True]
    else:
        start_s, end_s = 0.0, eng.duration
        out_paths = [OUT_DIR / "沉思录_无字幕版.mp4", OUT_DIR / "沉思录_字幕版.mp4"]
        with_subs_flags = [False, True]

    f0 = int(round(start_s * eng.fps))
    f1 = min(int(round(end_s * eng.fps)), eng.nframes)
    n = f1 - f0
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    logs = [OUT_DIR / (p.stem + "_ffmpeg.log") for p in out_paths]
    procs = [start_ffmpeg(p, eng.fps, audio, start_s, end_s, lg) for p, lg in zip(out_paths, logs)]

    prev = None
    adj_acc = 0.0
    adj_n = 0
    fade = float(eng.meta.get("end_fade", 0))
    per_shot = {
        s["id"]: {"light": [], "adj": [], "frames": 0, "clamp": s["id"] in eng.clamped_shots}
        for s in eng.shots
    }

    nworkers = max(1, min(8, (os.cpu_count() or 4) - 2))
    need_subs = any(with_subs_flags)
    print("nworkers=%d frames=%d need_subs=%s" % (nworkers, n, need_subs), flush=True)
    done = 0
    for i, b0, b1, sid, lmean in iter_rendered_frames(f0, f1, need_subs, nworkers, eng):
        t = i / eng.fps
        u8 = np.frombuffer(b0, dtype=np.uint8).reshape(H, W, 3)
        in_end = fade > 0 and t >= eng.duration - fade
        if prev is not None:
            d = float(np.mean(np.abs(u8.astype(np.int16) - prev.astype(np.int16))))
            adj_acc += d
            adj_n += 1
            per_shot[sid]["adj"].append(d)
        prev = u8
        if not in_end:
            per_shot[sid]["light"].append(lmean)
        per_shot[sid]["frames"] += 1
        payloads = [b0]
        if need_subs:
            payloads.append(b1)
        threads = []
        for proc, flag in zip(procs, with_subs_flags):
            data = payloads[1] if flag and len(payloads) > 1 else payloads[0]
            th = threading.Thread(target=proc.stdin.write, args=(data,))
            th.start()
            threads.append(th)
        for th in threads:
            th.join()
        done += 1
        if (done - 1) % 60 == 0 or done == n:
            print("frame %d/%d t=%.2f shot=%s" % (done, n, t, sid), flush=True)

    codes = []
    for proc, path in zip(procs, out_paths):
        try:
            proc.stdin.close()
        except Exception:
            pass
        code = proc.wait()
        try:
            proc._logf.close()
        except Exception:
            pass
        codes.append((path, code))
        print("ffmpeg", path.name, "exit", code)

    elapsed = time.time() - t_wall0
    # 渲染后再读一次 hash，证明未改 timeline
    stats = {
        "timeline_sha256": eng.timeline_sha,
        "timeline_sha256_after": sha256_file(TL_PATH),
        "font": eng.font_name,
        "duration_planned": eng.duration,
        "fps": eng.fps,
        "nframes_full": eng.nframes,
        "rendered": [str(p) for p in out_paths],
        "range": [start_s, end_s],
        "frames": n,
        "elapsed_sec": round(elapsed, 3),
        "sec_per_frame": round(elapsed / max(n, 1), 4),
        "mean_adj_diff": (adj_acc / adj_n) if adj_n else 0,
        "clamped_shots": sorted(eng.clamped_shots),
        "clamp_notes": eng.clamp_notes,
        "fade_in_interpretation": "fade_in 视为 [start, start+dur]，保证第 0 帧黑场；未改 timeline.json",
        "per_shot": {},
    }
    for s in eng.shots:
        d = per_shot[s["id"]]
        lights = d["light"]
        adjs = d["adj"]
        stats["per_shot"][s["id"]] = {
            "start": s["start"],
            "end": s["end"],
            "frames": d["frames"],
            "zoom": s["camera"]["zoom"],
            "focus": s["camera"]["focus"],
            "crop_clamped": d["clamp"],
            "mean_adj_diff": float(np.mean(adjs)) if adjs else 0.0,
            "light_type": (s.get("light") or {}).get("type"),
            "light_std": float(np.std(lights)) if lights and s.get("light") else None,
        }
    (OUT_DIR / "render_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    failed = [x for x in codes if x[1] != 0]
    if failed:
        for path, code in failed:
            logp = OUT_DIR / (path.stem + "_ffmpeg.log")
            err = logp.read_text(encoding="utf-8", errors="replace") if logp.exists() else ""
            print("FAILED", path, code)
            print(err[-2000:])
        sys.exit(1)
    print(
        json.dumps(
            {
                k: stats[k]
                for k in (
                    "timeline_sha256",
                    "timeline_sha256_after",
                    "elapsed_sec",
                    "sec_per_frame",
                    "clamped_shots",
                    "frames",
                    "font",
                )
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", type=float, default=None, help="只渲染前 N 秒到 视频/输出/test.mp4")
    ap.add_argument("--range", nargs=2, type=float, default=None, help="渲染 [t0,t1] 秒")
    args = ap.parse_args()
    run(args)


if __name__ == "__main__":
    main()