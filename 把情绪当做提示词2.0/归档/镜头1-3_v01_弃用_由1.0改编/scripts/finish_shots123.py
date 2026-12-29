"""用 ffmpeg 把镜头1-3 的 PNG 序列帧 + 混音 wav 编码成最终 MP4。手法改编自旧项目 scripts/finish.py
（帧率30、yuv420p、bt709、AAC），本次只出一个预览文件，不做字幕/无字幕两份。"""
from pathlib import Path
import subprocess, json, wave, time, os

root = Path(__file__).resolve().parent.parent
board = json.loads((root / '分镜/卡点_镜头1-3.json').read_text('utf8'))
n = board['frames']
src = root / '视频/中间文件/镜头1-3_v01'
audio = root / 'audio/成片混音_镜头1-3.wav'
out_dir = root / '视频/输出'
out_dir.mkdir(parents=True, exist_ok=True)
target = out_dir / '别把情绪当成提示词2.0_镜头1-3预览.mp4'


def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-of', 'json', '-show_format', '-show_streams', str(path)], check=True, capture_output=True)
    return json.loads(r.stdout.decode('utf8'))


def main():
    pngs = sorted(p.name for p in src.glob('*.png'))
    assert pngs == [f'{i:05d}.png' for i in range(n)], '帧缺失或多余'
    with wave.open(str(audio), 'rb') as w:
        afmt = (w.getnframes(), w.getframerate(), w.getnchannels())
    print('audio format', afmt, flush=True)
    assert afmt[1] == 48000 and afmt[2] == 2

    tmp = target.with_name(target.stem + '.building.mp4')
    chain = 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setsar=1'
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'warning', '-nostdin', '-nostats', '-y',
           '-framerate', '30', '-start_number', '0', '-threads', '4',
           '-i', str(src / '%05d.png'), '-i', str(audio),
           '-map', '0:v:0', '-map', '1:a:0', '-vf', chain,
           '-c:v', 'libx264', '-preset', 'medium', '-tune', 'animation', '-crf', '14',
           '-threads', '10', '-g', '60', '-profile:v', 'high', '-level:v', '4.1',
           '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
           '-c:a', 'aac', '-ar', '48000', '-ac', '2', '-b:a', '256k',
           '-metadata:s:a:0', 'language=zho', '-metadata', 'title=别把情绪当成提示词2.0_镜头1-3预览',
           '-movflags', '+faststart', str(tmp)]
    print('Encoding', target, flush=True)
    t0 = time.time()
    subprocess.run(cmd, cwd=root, check=True)
    j = probe(tmp)
    v, a = j['streams']
    print('video stream', v['nb_frames'], v['avg_frame_rate'], v['width'], v['height'], flush=True)
    print('audio stream', a['sample_rate'], a['channels'], a['duration'], flush=True)
    assert v['nb_frames'] == str(n) and v['avg_frame_rate'] == '30/1' and (v['width'], v['height']) == (1920, 1080)
    assert abs(float(a['duration']) - n / 30) < .05 and a['sample_rate'] == '48000' and a['channels'] == 2
    os.replace(tmp, target)
    print(target.name, round(target.stat().st_size / 1e6, 2), 'MB', round(time.time() - t0, 1), 's', flush=True)


if __name__ == '__main__':
    main()
