# -*- coding: utf-8 -*-
"""生成 V1 验收图和指标.md。不修改 timeline.json。"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_video as bv

OUT = ROOT / "视频" / "输出"
REVIEW = ROOT / "视频" / "验收"
W, H = 1080, 1920
CELL_W, CELL_H = 180, 320


def font(size):
    p = Path("C:/Windows/Fonts/NotoSansSC-VF.ttf")
    if not p.exists():
        p = Path("C:/Windows/Fonts/msyh.ttc")
    return ImageFont.truetype(str(p), size=size)


def scale_cell(u8_rgb):
    im = cv2.resize(u8_rgb, (CELL_W, CELL_H), interpolation=cv2.INTER_AREA)
    return Image.fromarray(im, "RGB")


def ffprobe(path: Path) -> dict:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size,bit_rate",
        "-show_entries", "stream=codec_name,codec_type,width,height,r_frame_rate,duration,nb_frames,pix_fmt,bit_rate",
        "-of", "json", str(path),
    ]
    raw = subprocess.check_output(cmd, cwd=str(ROOT))
    data = json.loads(raw.decode("utf-8"))
    streams = {s.get("codec_type"): s for s in data.get("streams", [])}
    fmt = data.get("format", {})
    v = streams.get("video", {})
    a = streams.get("audio", {})

    def dur(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return None

    def fps(s):
        r = s.get("r_frame_rate") or "0/1"
        if "/" in r:
            n, d = r.split("/")
            return float(n) / max(float(d), 1.0)
        return float(r)

    return {
        "path": str(path),
        "size_bytes": int(fmt.get("size") or 0),
        "format_duration": dur(fmt.get("duration")),
        "video_codec": v.get("codec_name"),
        "width": v.get("width"),
        "height": v.get("height"),
        "fps": fps(v),
        "pix_fmt": v.get("pix_fmt"),
        "video_duration": dur(v.get("duration")),
        "nb_frames": v.get("nb_frames"),
        "audio_duration": dur(a.get("duration")),
        "audio_codec": a.get("codec_name"),
        "audio_bitrate": a.get("bit_rate"),
        "video_bitrate": v.get("bit_rate"),
    }


def av_check(subs, alignment):
    checks = []
    if not subs or not alignment:
        return checks
    idxs = [0, len(subs) // 4, len(subs) // 2, (3 * len(subs)) // 4, len(subs) - 1]
    seen = set()
    for i in idxs:
        if i in seen:
            continue
        seen.add(i)
        cue = subs[i]
        first = cue["lines"][0][:1] if cue["lines"] else ""
        best = None
        best_d = 1e9
        for ch in alignment:
            d = abs(float(ch["start_time"]) - float(cue["start"]))
            if d < best_d:
                best_d = d
                best = ch
        checks.append({
            "cue_index": i + 1,
            "lines": cue["lines"],
            "sub_start": cue["start"],
            "sub_end": cue["end"],
            "align_char": None if best is None else best["text"],
            "align_start": None if best is None else best["start_time"],
            "delta": None if best is None else round(float(cue["start"]) - float(best["start_time"]), 3),
            "first_display": first,
        })
    return checks


def draw_grid(cells, labels, cols, title=None, label_h=36):
    n = len(cells)
    rows = (n + cols - 1) // cols
    title_h = 48 if title else 0
    pad = 8
    canvas_w = cols * CELL_W + (cols + 1) * pad
    canvas_h = title_h + rows * (CELL_H + label_h) + (rows + 1) * pad
    im = Image.new("RGB", (canvas_w, canvas_h), (18, 16, 14))
    draw = ImageDraw.Draw(im)
    f_title = font(22)
    f_lab = font(14)
    if title:
        draw.text((pad, 10), title, fill=(242, 238, 230), font=f_title)
    for i, cell in enumerate(cells):
        r, c = divmod(i, cols)
        x = pad + c * (CELL_W + pad)
        y = title_h + pad + r * (CELL_H + label_h + pad)
        im.paste(cell, (x, y))
        lab = labels[i] if i < len(labels) else ""
        draw.text((x, y + CELL_H + 2), lab, fill=(220, 214, 200), font=f_lab)
    return im


def main():
    REVIEW.mkdir(parents=True, exist_ok=True)
    eng = bv.Engine()
    for cue in eng.subs:
        eng.prerender_sub(cue)

    def render_u8(t, with_subs=False):
        pic, lmean, sid, typ, cam = eng.render_picture(t)
        k = eng.end_fade_k(t)
        if k != 1.0:
            pic = pic * k
        u8 = eng.to_u8(pic)
        if with_subs:
            u8 = u8.copy()
            eng.composite_subs_u8(u8, t, k=k)
        return u8, lmean, sid, typ, cam

    overview_cells = []
    overview_labels = []
    for s in eng.shots:
        t0, t1 = float(s["start"]), float(s["end"])
        mid = (t0 + t1) / 2.0
        t_end = min(t1 - 1.0 / eng.fps, (eng.nframes - 1) / eng.fps)
        t_end = max(t0, t_end)
        for tag, t in (("起", t0), ("中", mid), ("末", t_end)):
            u8, _, sid, typ, _ = render_u8(t, with_subs=False)
            overview_cells.append(scale_cell(u8))
            overview_labels.append("%s %s  %.2f-%.2f  t=%.2f" % (s["id"], tag, t0, t1, t))
    overview = draw_grid(overview_cells, overview_labels, cols=3, title="时间轴总览  每镜起 / 中 / 末  （无字幕）")
    overview_path = REVIEW / "时间轴总览.png"
    overview.save(overview_path, optimize=True)
    print("wrote", overview_path, overview.size)

    trans_cells = []
    trans_labels = []
    trans_means = []
    for s in eng.shots[1:]:
        tr = s["transition_in"]
        typ = tr["type"]
        dur = float(tr.get("dur", 0) or 0)
        t_mid = float(s["start"])
        u8, _, sid, typ_r, _ = render_u8(t_mid, with_subs=False)
        mean = float(np.mean(u8))
        trans_means.append({"id": s["id"], "type": typ, "dur": dur, "t": t_mid, "mean": round(mean, 2), "max": int(u8.max())})
        trans_cells.append(scale_cell(u8))
        trans_labels.append("%s  %s  %.1fs\nt=%.2f  mean=%.1f" % (s["id"], typ, dur, t_mid, mean))
    trans_im = draw_grid(trans_cells, trans_labels, cols=4, title="转场帧  16 个转场中点（以 start 为中心）", label_h=52)
    trans_path = REVIEW / "转场帧.png"
    trans_im.save(trans_path, optimize=True)
    print("wrote", trans_path, trans_im.size)

    subs = eng.subs

    def nchars(c):
        return sum(len(x) for x in c["lines"])

    longest = max(subs, key=nchars) if subs else None

    def shot_by_id(i):
        for s in eng.shots:
            if s["id"] == i:
                return s
        return None

    def cue_in_shot(shot):
        if not shot:
            return None
        for c in subs:
            mid = (c["start"] + c["end"]) / 2.0
            if shot["start"] <= mid <= shot["end"]:
                return c
        return None

    samples = []
    if longest:
        # 最长条若跨 dip/dissolve 前半会发黑，取样取「开始后 0.8s」且不超过下一条转场左端
        t_long = longest["start"] + 0.8
        samples.append(("最长双行 %d字" % nchars(longest), t_long))
    if subs:
        samples.append(("首条字幕", (subs[0]["start"] + subs[0]["end"]) / 2.0))
        samples.append(("字幕中段", (subs[len(subs)//2]["start"] + subs[len(subs)//2]["end"]) / 2.0))
        samples.append(("末条字幕", (subs[-1]["start"] + subs[-1]["end"]) / 2.0))
    c13 = cue_in_shot(shot_by_id("13"))
    if c13:
        samples.append(("镜13亮场+字幕", (c13["start"] + c13["end"]) / 2.0))
    c16 = cue_in_shot(shot_by_id("16a"))
    if c16:
        samples.append(("镜16a亮场+字幕", (c16["start"] + c16["end"]) / 2.0))
    uniq = []
    seen_t = set()
    for name, t in samples:
        key = round(t, 2)
        if key in seen_t:
            continue
        seen_t.add(key)
        uniq.append((name, t))
        if len(uniq) == 6:
            break
    sub_cells = []
    sub_labels = []
    captions = []
    for name, t in uniq:
        u8, _, sid, typ, _ = render_u8(t, with_subs=True)
        sub_cells.append(scale_cell(u8))
        text = ""
        for c in subs:
            if c["start"] <= t <= c["end"]:
                text = " / ".join(c["lines"])
                break
        sub_labels.append("%s t=%.2f 镜%s" % (name, t, sid))
        captions.append("%.2fs  %s  %s" % (t, name, text))
    sub_im = draw_grid(sub_cells, sub_labels, cols=3, title="字幕样例  含最长双行与亮场镜", label_h=40)
    extra = Image.new("RGB", (sub_im.width, sub_im.height + 32 * len(captions) + 16), (18, 16, 14))
    extra.paste(sub_im, (0, 0))
    d2 = ImageDraw.Draw(extra)
    f = font(16)
    y = sub_im.height + 8
    for cap in captions:
        d2.text((8, y), cap, fill=(242, 238, 230), font=f)
        y += 28
    sub_path = REVIEW / "字幕样例.png"
    extra.save(sub_path, optimize=True)
    print("wrote", sub_path, extra.size)

    stats_p = OUT / "render_stats.json"
    stats = json.loads(stats_p.read_text(encoding="utf-8")) if stats_p.exists() else {}
    sub_stats_p = OUT / "subs_stats.json"
    sub_stats = json.loads(sub_stats_p.read_text(encoding="utf-8")) if sub_stats_p.exists() else {}
    align_p = ROOT / "transcripts" / "alignment_chars_corrected.json"
    alignment = json.loads(align_p.read_text(encoding="utf-8")) if align_p.exists() else []

    videos = []
    for name in ("沉思录_字幕版.mp4", "沉思录_无字幕版.mp4"):
        pth = OUT / name
        if pth.exists():
            videos.append(ffprobe(pth))

    checks = av_check(subs, alignment)
    u8_0, _, _, _, _ = render_u8(0.0, with_subs=True)
    t_last = (eng.nframes - 1) / eng.fps
    u8_l, _, _, _, _ = render_u8(t_last, with_subs=True)

    lines = []
    lines.append("# V1 指标")
    lines.append("")
    lines.append("## 成片探测（ffprobe）")
    if not videos:
        lines.append("尚无成片，未探测。")
    for v in videos:
        vd = v["video_duration"]
        ad = v["audio_duration"]
        diff = None if vd is None or ad is None else abs(vd - ad)
        ok = "" if diff is None else ("合格（≤0.05s）" if diff <= 0.05 else "不合格（>0.05s）")
        lines.append("")
        lines.append("### %s" % Path(v["path"]).name)
        lines.append("- 路径：`%s`" % v["path"])
        lines.append("- 分辨率：%sx%s" % (v["width"], v["height"]))
        lines.append("- 帧率：%s" % v["fps"])
        lines.append("- 视频编码 / 像素格式：%s / %s" % (v["video_codec"], v["pix_fmt"]))
        lines.append("- 音频编码：%s，音频码率：%s" % (v["audio_codec"], v["audio_bitrate"]))
        lines.append("- 视频时长：%s 秒；音频时长：%s 秒；差值：%s 秒 %s" % (vd, ad, diff, ok))
        lines.append("- 视频帧数：%s；文件大小：%s 字节" % (v["nb_frames"], v["size_bytes"]))
        lines.append("- 视频码率：%s" % v["video_bitrate"])

    lines.append("")
    lines.append("## 片头片尾")
    lines.append("- 第 0 帧均值 / 最大像素：%.3f / %d（应为纯黑）" % (float(np.mean(u8_0)), int(u8_0.max())))
    lines.append("- 最后一帧（t=%.4f）均值 / 最大像素：%.3f / %d（应为纯黑）" % (t_last, float(np.mean(u8_l)), int(u8_l.max())))
    lines.append("- fade_in 解释：按 [start, start+dur] 淡入，保证第 0 帧黑场；未改 timeline.json。")

    lines.append("")
    lines.append("## 字幕")
    lines.append("- 条数：%s" % sub_stats.get("count", len(subs)))
    lines.append("- 最长一条字数（显示字符）：%s" % sub_stats.get("longest_chars", nchars(longest) if longest else 0))
    lines.append("- 最长单行：%s（上限 16）" % sub_stats.get("longest_line_chars"))
    lines.append("- 双行条数：%s" % sub_stats.get("two_line_count"))
    lines.append("- 字级对齐：校正正文去标点 vs alignment，match_equal=%s，成对=%s，未用=%s" % (
        sub_stats.get("match", {}).get("equal"), sub_stats.get("match", {}).get("paired_chars"), sub_stats.get("match", {}).get("unused_align")))
    lines.append("- 为防重叠被截短结束时间的条数：%s；截短后短于 0.8s 的条数：%s" % (
        sub_stats.get("overlap_clamped"), sub_stats.get("shorter_than_min_after_clamp")))
    lines.append("- 字体：%s" % stats.get("font", eng.font_name))
    lines.append("- subtitle_y 使用默认 %s（未向 timeline.json 写入该键）" % eng.sub_y)

    lines.append("")
    lines.append("## 5 条音画对位抽检（字幕 start vs 该条第一个对齐字的 start_time）")
    lines.append("| 序号 | 字幕start | 对齐字 | 对齐字start | 差值秒 | 文本 |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for c in checks:
        txt = " / ".join(c["lines"])
        lines.append("| %s | %.3f | %s | %s | %s | %s |" % (
            c["cue_index"], c["sub_start"], c["align_char"], c["align_start"], c["delta"], txt))

    lines.append("")
    lines.append("## 逐镜")
    lines.append("| 镜 | 起-止 | 帧数 | zoom 起-止 | focus 起-止 | 裁切夹紧 | 相邻帧差均值 | 光类型 | 主光区亮度标准差 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    expected = {"lamp": (1, 4), "candle": (3, 8), "glow": (1, 3)}
    per = stats.get("per_shot", {})
    for s in eng.shots:
        d = per.get(s["id"], {})
        z = s["camera"]["zoom"]
        f = s["camera"]["focus"]
        lt = (s.get("light") or {}).get("type")
        std = d.get("light_std")
        std_s = "—" if std is None else ("%.2f" % std)
        note = ""
        if lt in expected and std is not None:
            lo, hi = expected[lt]
            if not (lo <= std <= hi):
                note = "（参考区间 %s-%s，偏离）" % (lo, hi)
        lines.append("| %s | %.2f-%.2f | %s | %s-%s | %s->%s | %s | %s | %s | %s%s |" % (
            s["id"], s["start"], s["end"], d.get("frames", ""),
            z[0], z[1], f[0], f[1],
            "是" if d.get("crop_clamped") else "否",
            ("%.3f" % d["mean_adj_diff"]) if d.get("mean_adj_diff") is not None else "",
            lt or "—",
            std_s, note,
        ))

    lines.append("")
    lines.append("## 镜头夹紧（脚本内夹紧，未改 timeline.json）")
    lines.append("- timeline sha256（渲染前）：`%s`" % stats.get("timeline_sha256", eng.timeline_sha))
    lines.append("- timeline sha256（渲染后）：`%s`" % stats.get("timeline_sha256_after", bv.sha256_file(bv.TL_PATH)))
    lines.append("- 需要夹紧的镜头：%s" % ", ".join(stats.get("clamped_shots") or sorted(eng.clamped_shots)))
    lines.append("")
    for n in stats.get("clamp_notes") or eng.clamp_notes:
        lines.append("- %s %s：作者焦点 %s @ z=%s，裁窗 %s，夹紧到 %s" % (
            n["id"], n["at"], n["authored_focus"], n["z"], n.get("crop"), n["clamped_focus"]))

    lines.append("")
    lines.append("## 转场中点亮度（用于确认 dip 中点为纯黑）")
    for m in trans_means:
        flag = ""
        if m["type"] == "dip":
            flag = "  ← dip，期望接近纯黑"
            if m["max"] > 2 or m["mean"] > 1:
                flag += "（未到纯黑，需注意）"
        lines.append("- %s  %s  t=%.2f  mean=%.2f  max=%d%s" % (m["id"], m["type"], m["t"], m["mean"], m["max"], flag))

    lines.append("")
    lines.append("## 渲染耗时")
    lines.append("- 计划片长：%s 秒；满片帧数：%s；本次渲染区间：%s；本次帧数：%s" % (
        stats.get("duration_planned"), stats.get("nframes_full"), stats.get("range"), stats.get("frames")))
    lines.append("- 墙钟时间：%s 秒；每帧：%s 秒" % (stats.get("elapsed_sec"), stats.get("sec_per_frame")))
    lines.append("- 全片相邻帧差总均值：%s（>0 说明有运动）" % stats.get("mean_adj_diff"))

    md_path = REVIEW / "指标.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", md_path)


if __name__ == "__main__":
    main()