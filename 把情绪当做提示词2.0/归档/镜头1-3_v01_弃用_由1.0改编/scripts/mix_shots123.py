"""镜头1-3 混音：截取旁白 0.00-16.30s，与音效/环境床合成最终 wav。48kHz 立体声，人声+音效两层。
按说明，镜头1-3暂无配乐（bgm_main）素材，不编造旧项目专属配乐，只做人声+音效+环境底噪三层。"""
from score import *


def read_wav(path):
    fs, x = wavfile.read(str(path))
    assert x.dtype == np.int16
    return fs, x.astype('f') / 32768


def measure(path):
    # 复用旧项目 mix.py 的 ffmpeg loudnorm 量测手法
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-vn', '-af',
                         'loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'],
                        capture_output=True, check=True)
    log = p.stderr.decode('utf8', 'replace')
    return {k: float(v) for k, v in json.JSONDecoder().raw_decode(log[log.rfind('{'):])[0].items() if k.startswith('input_')}


def main():
    fs, voice_raw = read_wav(root / 'audio/别把情绪当成提示词.wav')
    assert fs == 24000 and voice_raw.ndim == 1, f'unexpected narration format fs={fs} ndim={voice_raw.ndim}'
    need_samples_24k = round(length * fs)  # length=16.3s (来自 score.py, 按本次 info['frames']=489 算)
    clip = voice_raw[:need_samples_24k]
    clip = np.pad(clip, (0, max(0, need_samples_24k - len(clip))))
    voice48 = signal.resample_poly(clip, 2, 1, window=('kaiser', 9.0)).astype('f')
    assert abs(len(voice48) - n) <= 2, (len(voice48), n)
    voice48 = np.pad(voice48, (0, max(0, n - len(voice48))))[:n]
    voice48 = filt(voice48, 49, order=2)
    voice_db = -4.0
    voice = voice48 * db(voice_db)

    fsfx, fx = read_wav(root / 'audio/分轨/镜头1-3_音效环境.wav')
    assert fsfx == sr and fx.shape[0] == n, (fsfx, fx.shape)

    bus = voice[:, None] + fx
    peak = float(np.max(np.abs(bus)))
    if peak > 0.98:
        bus *= 0.98 / peak

    save('../成片混音_镜头1-3', bus)

    lu = measure(root / 'audio/成片混音_镜头1-3.wav')
    print('loudness', lu, flush=True)
    import json
    report = dict(sample_rate=sr, samples=n, seconds=n / sr, loudness=lu, voice_gain_db=voice_db, narration_source_rate=fs)
    (root / '视频/检查').mkdir(parents=True, exist_ok=True)
    (root / '视频/检查/混音_镜头1-3.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf8')


if __name__ == '__main__':
    main()
