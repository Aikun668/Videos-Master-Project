"""豆包 Seed-TTS 3.0 单向流式 HTTP 调用（最小可用版）。

用法:
    python doubao_tts.py "要合成的文本" -o out/test.mp3 [--speed 0.9]

密钥与音色从同目录 .env 读取：
    VOLCENGINE_SPEECH_API_KEY=...
    DOUBAO_VOICE_ID=S_xxxx
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

import requests

HERE = Path(__file__).resolve().parent
ENDPOINT = "https://voice.cn-beijing.volces.com/api/v3/text-to-speech/{voice}/streaming"
MODEL_ID = "doubao-seed-tts-3.0"
DEFAULT_SPEED = 0.9
TIMEOUT_S = 120
CONNECT_TIMEOUT_S = 15
MAX_RETRIES = 3


class TTSError(RuntimeError):
    pass


@dataclass(frozen=True)
class TTSResult:
    audio: bytes
    words: list[dict] = field(default_factory=list)
    session_id: str | None = None


def load_env(path: Path = HERE / ".env") -> dict[str, str]:
    if not path.exists():
        return {}
    pairs = (
        line.split("=", 1)
        for line in path.read_text(encoding="utf-8").splitlines()
        if "=" in line and not line.lstrip().startswith("#")
    )
    return {k.strip(): v.strip() for k, v in pairs}


def get_config() -> tuple[str, str]:
    env = {**load_env(), **os.environ}
    key = env.get("VOLCENGINE_SPEECH_API_KEY")
    voice = env.get("DOUBAO_VOICE_ID")
    if not key or not voice:
        raise TTSError("缺少 VOLCENGINE_SPEECH_API_KEY 或 DOUBAO_VOICE_ID（检查 tools/tts/.env）")
    return key, voice


def build_body(
    text: str,
    speed: float,
    session_id: str | None,
    subtitle: bool,
    instructions: tuple[str, ...] = (),
    tone: tuple[str, ...] = (),
) -> dict:
    if not text.strip():
        raise TTSError("文本为空")
    if not 0.5 <= speed <= 2.0:
        raise TTSError(f"speed 超出 0.5–2.0: {speed}")
    body = {
        "text": text,
        "model_id": MODEL_ID,
        "language_code": "auto",
        "output_format": {"format": "mp3", "sample_rate": 24000},
        "voice_settings": {
            "speed": speed,
            "similarity_boost": True,
            "instructions": list(instructions),
        },
        "enable_subtitle": subtitle,
    }
    if session_id:
        body["session_id"] = session_id
    if tone:  # 发音词典，如 "个人网站/(ge4)(ren2)(wang3)(zhan4)"，也能纠正"做个｜人"这类错误分词
        body["pronunciation_dictionary"] = {"tone": list(tone)}
    return body


def _parse_events(lines) -> TTSResult:
    chunks: list[bytes] = []
    words: list[dict] = []
    session_id = None
    finished = False
    for raw in lines:
        if not raw:
            continue
        evt = json.loads(raw)
        kind = evt.get("event")
        if kind == "ready":
            session_id = evt.get("session_id")
        elif kind == "audio":
            chunks.append(base64.b64decode(evt["audio"]))
        elif kind == "alignment":
            words.extend(evt.get("words", []))
        elif kind == "error":
            raise TTSError(json.dumps(evt.get("error"), ensure_ascii=False))
        elif kind == "final":
            finished = True
            break
    if not finished:
        raise TTSError("流提前结束，未收到 final 事件")
    if not chunks:
        raise TTSError("未收到任何音频")
    return TTSResult(audio=b"".join(chunks), words=words, session_id=session_id)


def synthesize(
    text: str,
    speed: float = DEFAULT_SPEED,
    session_id: str | None = None,
    subtitle: bool = True,
    instructions: tuple[str, ...] = (),
    tone: tuple[str, ...] = (),
) -> TTSResult:
    key, voice = get_config()
    url = ENDPOINT.format(voice=quote(voice, safe=""))
    headers = {
        "X-Api-Key": key,
        "Content-Type": "application/json",
        "X-Request-Id": str(uuid.uuid4()),
    }
    body = build_body(text, speed, session_id, subtitle, instructions, tone)
    last_exc: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            with requests.post(
                url, headers=headers, json=body, stream=True, timeout=(CONNECT_TIMEOUT_S, TIMEOUT_S)
            ) as resp:
                if resp.status_code != 200:
                    raise TTSError(f"HTTP {resp.status_code}: {resp.text[:500]}")
                resp.encoding = "utf-8"
                return _parse_events(resp.iter_lines(decode_unicode=True))
        except requests.RequestException as exc:  # 网络抖动才重试，参数/鉴权错误直接抛
            last_exc = exc
            print(f"  [网络重试 {attempt}/{MAX_RETRIES}] {type(exc).__name__}", file=sys.stderr)
            time.sleep(2 * attempt)
    raise TTSError(f"网络请求连续失败 {MAX_RETRIES} 次: {last_exc}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="豆包 TTS 单次合成")
    ap.add_argument("text")
    ap.add_argument("-o", "--out", default=str(HERE / "out" / "test.mp3"))
    ap.add_argument("--speed", type=float, default=DEFAULT_SPEED)
    args = ap.parse_args(argv)
    try:
        result = synthesize(args.text, speed=args.speed)
    except (TTSError, requests.RequestException) as exc:
        print(f"[失败] {exc}", file=sys.stderr)
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(result.audio)
    out.with_suffix(".words.json").write_text(
        json.dumps(result.words, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(f"[完成] {out}  {len(result.audio)} 字节  字词时间戳 {len(result.words)} 条")
    return 0


if __name__ == "__main__":
    sys.exit(main())
