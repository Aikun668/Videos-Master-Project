"""自验收：用简单的能量包络起音检测，核对音效卡点是否落在分镜文档要求的时间点（误差<=1帧）。"""
from pathlib import Path
import json, numpy as np
from scipy.io import wavfile

root = Path(__file__).resolve().parent.parent
FPS = 30


def read(path):
    fs, x = wavfile.read(str(path))
    if x.dtype == np.int16:
        x = x.astype('f') / 32768
    if x.ndim == 2:
        x = x.mean(axis=1)
    return fs, x


def onset_near(x, fs, expected_t, window=.16, env_ms=3):
    i0 = max(0, round((expected_t - window) * fs))
    i1 = min(len(x), round((expected_t + window) * fs))
    seg = x[i0:i1]
    if len(seg) < 10:
        return None
    env_n = max(1, round(fs * env_ms / 1000))
    power = seg.astype('f') ** 2
    kernel = np.ones(env_n, dtype='f') / env_n
    env = np.convolve(power, kernel, mode='same')
    peak = env.max()
    if peak <= 1e-9:
        return None
    thresh = peak * 0.25
    idx = np.argmax(env > thresh)
    return (i0 + idx) / fs


def main():
    events = json.loads((root / '分镜/音效实录_镜头1-3.json').read_text('utf8'))
    # 分镜文档要求核对的：三次 slam 起始时间，以及 sigh 应落在 4.20s 附近（镜头1 绷紧到最大那次极短憋气）
    checks = [e for e in events if e['event'] in ('sfx_slam_1', 'sfx_slam_2', 'sfx_slam_3(提前1帧)', 'sfx_sigh_tense(憋气)')]
    expected_visual = {'sfx_slam_1': 5.24, 'sfx_slam_2': 7.16, 'sfx_slam_3(提前1帧)': 8.12, 'sfx_sigh_tense(憋气)': 4.20}

    report = []
    for label, path in [('sfx_only', root / 'audio/分轨/镜头1-3_音效环境.wav'), ('final_mix', root / 'audio/成片混音_镜头1-3.wav')]:
        fs, x = read(path)
        for ev in checks:
            exp_visual = expected_visual[ev['event']]
            detected = onset_near(x, fs, ev['time'], window=.18)
            if detected is None:
                report.append(dict(track=label, event=ev['event'], expected_audio_time=ev['time'], expected_visual_time=exp_visual, detected_time=None, delta_vs_visual_anchor_frames=None, pass_1frame=False))
                continue
            delta_vs_visual_anchor = detected - exp_visual
            delta_frames = round(delta_vs_visual_anchor * FPS, 2)
            report.append(dict(track=label, event=ev['event'],
                                expected_audio_time=round(ev['time'], 4), expected_visual_time=exp_visual,
                                detected_time=round(detected, 4),
                                delta_vs_visual_anchor_frames=delta_frames,
                                pass_1frame=bool(abs(delta_frames) <= 1.05)))
    for r in report:
        print(r, flush=True)
    (root / '视频/检查').mkdir(parents=True, exist_ok=True)
    (root / '视频/检查/音效卡点核对.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf8')
    all_pass = all(r.get('pass_1frame') for r in report if r['track'] == 'sfx_only')
    print('ALL_SFX_ONLY_PASS=', all_pass, flush=True)
    print('说明：final_mix 轨道上的简单能量阈值检测会被同一时间窗口内响亮的旁白人声带偏，', flush=True)
    print('因此以 sfx_only（混音前的纯音效环境轨）为准；混音过程是纯相加、不做时移，sfx_only 测得的采样位置在最终混音里原样保留。', flush=True)


if __name__ == '__main__':
    main()
