"""分块合成旁白：每个单元块单独调 TTS，块间插入静音后拼接，制造顿挫感。

用法:
    python chunked_narration.py plans/A_逐句短停.json [-o out/xxx] [--reuse-from out/旧版本]

plan JSON 格式:
{
  "name": "A_逐句短停",
  "speed": 0.9,              # 默认语速，块内可覆盖
  "lead": 0.08,              # 每块保留的首字前余量（秒）
  "tail": 0.25,              # 每块保留的末字后余量（秒）
  "instructions": ["..."],   # 默认表达指令，块内可覆盖
  "tone": ["个人网站/(ge4)(ren2)(wang3)(zhan4)"],  # 发音词典，全稿生效，块内可追加
  "blocks": [{"text": "...", "pause": 0.5, "speed": 0.85, "instructions": ["..."]}, ...]
}

产出: chunks/NN.mp3、narration.wav、narration.mp3、timeline.json（块与字的全局时间）
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import uuid
import wave
from dataclasses import dataclass
from pathlib import Path

from doubao_tts import TTSError, TTSResult, synthesize

HERE = Path(__file__).resolve().parent
SR = 24000
BYTES_PER_SAMPLE = 2
PUNCT = set("，。！？；：、…,.!?;:—\"'“”‘’（）() ")


@dataclass(frozen=True)
class Block:
    text: str
    pause: float
    speed: float
    instructions: tuple[str, ...] = ()
    tone: tuple[str, ...] = ()


@dataclass(frozen=True)
class Plan:
    name: str
    lead: float
    tail: float
    blocks: tuple[Block, ...]


def load_plan(path: Path) -> Plan:
    raw = json.loads(path.read_text(encoding="utf-8"))
    default_speed = float(raw.get("speed", 0.9))
    base_instr = tuple(raw.get("instructions", []))
    plan_tone = tuple(raw.get("tone", []))
    blocks = tuple(
        Block(
            text=b["text"].strip(),
            pause=float(b.get("pause", 0.0)),
            speed=float(b.get("speed", default_speed)),
            instructions=tuple(b["instructions"]) if "instructions" in b else base_instr,
            tone=plan_tone + tuple(b.get("tone", [])),
        )
        for b in raw["blocks"]
    )
    if not blocks or any(not b.text for b in blocks):
        raise ValueError(f"{path}: blocks 为空或含空文本")
    return Plan(
        name=raw.get("name", path.stem),
        lead=float(raw.get("lead", 0.08)),
        tail=float(raw.get("tail", 0.25)),
        blocks=blocks,
    )


def decode_pcm(mp3: Path) -> bytes:
    cmd = ["ffmpeg", "-v", "error", "-i", str(mp3), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"]
    return subprocess.run(cmd, check=True, capture_output=True).stdout


def speech_span(words: list[dict]) -> tuple[float, float] | None:
    spoken = [w for w in words if w.get("word", "").strip() and w["word"] not in PUNCT]
    if not spoken:
        return None
    return float(spoken[0]["startTime"]), float(spoken[-1]["endTime"])


def trim(pcm: bytes, words: list[dict], lead: float, tail: float) -> tuple[bytes, float]:
    """按字词时间戳裁掉块首尾多余静音，返回 (pcm, 裁掉的开头秒数)。"""
    total = len(pcm) / (SR * BYTES_PER_SAMPLE)
    span = speech_span(words)
    if span is None:
        return pcm, 0.0
    start = max(0.0, span[0] - lead)
    end = min(total, span[1] + tail)
    a = int(start * SR) * BYTES_PER_SAMPLE
    b = int(end * SR) * BYTES_PER_SAMPLE
    return pcm[a:b], start


def silence(seconds: float) -> bytes:
    return b"\x00" * (int(seconds * SR) * BYTES_PER_SAMPLE)


def block_key(text: str, speed: float, instructions, tone=()) -> tuple:
    return (text, round(float(speed), 3), tuple(instructions), tuple(tone))


def load_reuse_index(reuse_dir: Path | None) -> dict[tuple, tuple[Path, Path]]:
    """读取旧输出目录的 timeline.json，按 (文本, 语速, 指令) 建立可复用块索引。"""
    if reuse_dir is None:
        return {}
    timeline = json.loads((reuse_dir / "timeline.json").read_text(encoding="utf-8"))
    index = {}
    for b in timeline["blocks"]:
        mp3 = reuse_dir / "chunks" / f"{b['idx']:02d}.mp3"
        words = mp3.with_suffix(".words.json")
        if mp3.exists() and words.exists():
            index[block_key(b["text"], b["speed"], b.get("instructions", []), b.get("tone", []))] = (mp3, words)
    return index


def synth_block(
    block: Block,
    session_id: str,
    idx: int,
    chunk_dir: Path,
    reuse: dict[tuple, tuple[Path, Path]],
) -> tuple[TTSResult, bool]:
    mp3 = chunk_dir / f"{idx:02d}.mp3"
    words_path = chunk_dir / f"{idx:02d}.words.json"
    hit = reuse.get(block_key(block.text, block.speed, block.instructions, block.tone))
    if hit:
        audio, words_raw = hit[0].read_bytes(), hit[1].read_text(encoding="utf-8")
        mp3.write_bytes(audio)
        words_path.write_text(words_raw, encoding="utf-8")
        return TTSResult(audio=audio, words=json.loads(words_raw)), True
    result = synthesize(
        block.text,
        speed=block.speed,
        session_id=session_id,
        subtitle=True,
        instructions=block.instructions,
        tone=block.tone,
    )
    mp3.write_bytes(result.audio)
    words_path.write_text(json.dumps(result.words, ensure_ascii=False, indent=1), encoding="utf-8")
    return result, False


def build(plan: Plan, out_dir: Path, reuse_dir: Path | None = None) -> Path:
    chunk_dir = out_dir / "chunks"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    session_id = str(uuid.uuid4())
    reuse = load_reuse_index(reuse_dir)
    pieces: list[bytes] = []
    timeline: list[dict] = []
    cursor = 0.0
    for idx, block in enumerate(plan.blocks, 1):
        result, reused = synth_block(block, session_id, idx, chunk_dir, reuse)
        pcm, cut = trim(decode_pcm(chunk_dir / f"{idx:02d}.mp3"), result.words, plan.lead, plan.tail)
        dur = len(pcm) / (SR * BYTES_PER_SAMPLE)
        timeline.append({
            "idx": idx,
            "text": block.text,
            "speed": block.speed,
            "instructions": list(block.instructions),
            **({"tone": list(block.tone)} if block.tone else {}),
            "start": round(cursor, 3),
            "end": round(cursor + dur, 3),
            "pause_after": block.pause,
            "words": [
                {
                    "word": w["word"],
                    "start": round(cursor + float(w["startTime"]) - cut, 3),
                    "end": round(cursor + float(w["endTime"]) - cut, 3),
                }
                for w in result.words
            ],
        })
        is_last = idx == len(plan.blocks)
        pause = 0.0 if is_last else block.pause
        pieces.extend([pcm, silence(pause)])
        cursor += dur + pause
        tag = "复用" if reused else "新合成"
        print(f"  [{idx:02d}] {tag} {dur:5.2f}s +停{pause:.2f}s  {block.text}")

    wav_path = out_dir / "narration.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(BYTES_PER_SAMPLE)
        wf.setframerate(SR)
        wf.writeframes(b"".join(pieces))
    mp3_path = out_dir / "narration.mp3"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(wav_path), "-b:a", "192k", str(mp3_path)],
        check=True,
    )
    (out_dir / "timeline.json").write_text(
        json.dumps({"name": plan.name, "duration": round(cursor, 3), "blocks": timeline},
                   ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    print(f"[完成] {plan.name}: {len(plan.blocks)} 块, 总长 {cursor:.2f}s -> {mp3_path}")
    return mp3_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="分块合成旁白并拼接")
    ap.add_argument("plan", type=Path)
    ap.add_argument("-o", "--out", type=Path, default=None)
    ap.add_argument("--reuse-from", type=Path, default=None, help="旧输出目录：文本/语速/指令相同的块直接复用")
    args = ap.parse_args(argv)
    try:
        plan = load_plan(args.plan)
        build(plan, args.out or HERE / "out" / plan.name, args.reuse_from)
    except (TTSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"[失败] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
