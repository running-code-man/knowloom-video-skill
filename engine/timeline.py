"""Cut on a musical subdivision, preserving each complete voice line."""

import math
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np

RATE, FPS = 48000, 30
SAMPLES = RATE // FPS


@dataclass
class Cut:
    shot: dict
    start: int  # Frame, inclusive
    stop: int  # Frame, exclusive
    voice: np.ndarray
    accent: int  # Frame relative to start

    @property
    def length(self):
        return self.stop - self.start


def speech(path: Path):
    if not path.is_file():
        raise ValueError(f"找不到分句音频 {path}")
    return _normalize_voice(_decode_wav(path))


def speech_offline(path: Path):
    """Decode PCM WAV without invoking FFmpeg for the PPT-only pipeline."""
    if not path.is_file():
        raise ValueError(f"找不到分句音频 {path}")
    samples = _decode_pcm_wav(path)
    if samples is None:
        raise ValueError(
            "只生成 PPT 时不需要 FFmpeg，但分句音频必须是未压缩 PCM WAV："
            f"{path}"
        )
    return _normalize_voice(samples)


def _decode_wav(path: Path):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-i",
            str(path.resolve()),
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(RATE),
            "-f",
            "f32le",
            "-",
        ]
    )
    return np.frombuffer(raw, dtype="<f4")


def _decode_pcm_wav(path: Path):
    """Read a standard PCM WAV and resample to mono 48 kHz using numpy."""
    try:
        with wave.open(str(path), "rb") as source:
            channels = source.getnchannels()
            width = source.getsampwidth()
            rate = source.getframerate()
            frames = source.getnframes()
            raw = source.readframes(frames)
    except (wave.Error, EOFError, OSError):
        return None
    if channels < 1 or frames < 1 or not raw or width not in (1, 2, 3, 4):
        return None
    if width == 1:
        values = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif width == 2:
        values = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif width == 3:
        packed = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        signed = packed[:, 0] | (packed[:, 1] << 8) | (packed[:, 2] << 16)
        signed = np.where(signed & 0x800000, signed - 0x1000000, signed)
        values = signed.astype(np.float32) / 8388608.0
    else:
        values = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    samples = values.reshape(-1, channels).mean(axis=1).astype(np.float32)
    if rate != RATE and samples.size > 1:
        target_frames = max(1, round(samples.size * RATE / rate))
        positions = np.arange(target_frames, dtype=np.float64) * (rate / RATE)
        samples = np.interp(
            positions,
            np.arange(samples.size, dtype=np.float64),
            samples,
        ).astype(np.float32)
    return samples


def _normalize_voice(x):
    peak = np.max(np.abs(x), initial=0.0)
    if not np.isfinite(peak) or peak < 0.0005:
        raise ValueError(f"分句音频为空或无有效信号 {path}")
    # Leave a margin around weak consonants. Never remove internal pauses.
    indices = np.flatnonzero(np.abs(x) > peak * 0.008)
    x = x[max(0, indices[0] - int(RATE * 0.035)) : indices[-1] + int(RATE * 0.055) + 1]
    gain = 0.155 / max(float(np.sqrt(np.mean(x * x))), 0.0001)
    return (0.89 * np.tanh(x * gain / 0.89)).astype(np.float32)


def timeline(project, root, pilot=None, *, offline=False):
    shots = project.get("shots") if isinstance(project, dict) else None
    if not isinstance(shots, list) or not shots:
        raise ValueError("shots 需要至少一个镜头")
    bpm = float(project.get("bpm", 120))
    if not 60 <= bpm <= 200:
        raise ValueError("bpm 需在 60 到 200 之间")
    grid = FPS * 30 / bpm
    start, cuts = 0, []
    for i, row in enumerate(shots, 1):
        if not isinstance(row, dict):
            raise TypeError(f"第 {i} 镜需要一个对象")
        text, key = row.get("text"), row.get("key", "")
        if not isinstance(text, str) or not text.strip() or "\n" in text or len(text) > 18:
            raise ValueError(f"第 {i} 镜需要 1 到 18 字单行 text")
        if not isinstance(key, str) or key not in text:
            raise ValueError(f"第 {i} 镜的 key 应出现在 text 里")
        if row.get("fx") not in (None, "rev", "whoosh", "hit", "click"):
            raise ValueError(f"第 {i} 镜的 fx 无效")
        for field in ("media", "insert"):
            if field in row and not (root / row[field]).is_file():
                raise ValueError(f"第 {i} 镜找不到素材 {row[field]}")
        if "insert" in row and not key:
            raise ValueError(f"第 {i} 镜的 insert 需要 key")
        decoder = speech_offline if offline else speech
        voice = decoder(root / row.get("audio", f"voice/{i:02}.wav"))
        needed = start + math.ceil(len(voice) / SAMPLES)
        # Always snap up in absolute time, so rounding cannot accumulate.
        stop = round(math.ceil(needed / grid) * grid)
        estimate = text.index(key) / len(text) * len(voice) / RATE
        at = float(row.get("key_at", estimate))
        if not 0 <= at < len(voice) / RATE:
            raise ValueError(f"第 {i} 镜的 key_at 超出有效旁白时长")
        cuts.append(Cut(row, start, stop, voice, min(stop - start - 1, round(at * FPS))))
        start = stop
        if pilot and start >= pilot * FPS:
            break
    cuts[-1].stop += round(0.45 * FPS)
    return cuts


def soundtrack(cuts, bpm, target, music=True, style="drive"):
    if style == "silk":
        from .silk import compose
    else:
        from .score import compose
    length = cuts[-1].stop * SAMPLES
    events = [(c.start / FPS, c.shot["fx"]) for c in cuts if c.shot.get("fx")]
    events += [((c.start + c.accent) / FPS, "click") for c in cuts if c.shot.get("insert")]
    bed = compose(length / RATE, float(bpm), events, RATE, music=music)
    voice = np.zeros(length, dtype=np.float32)
    duck = np.ones(length, dtype=np.float32)
    fade = round(RATE * 0.065)
    for c in cuts:
        begin = c.start * SAMPLES
        end = begin + len(c.voice)
        voice[begin:end] = c.voice
        lo, hi = max(0, begin - fade), min(end + fade, length)
        env = np.interp(
            np.arange(lo, hi), [begin - fade, begin, end, end + fade], [1, 0.47, 0.47, 1]
        )
        duck[lo:hi] = np.minimum(duck[lo:hi], env)
    mix = voice + duck * bed
    mix *= min(1.0, 0.92 / np.max(np.abs(mix)))
    with wave.open(str(target), "wb") as f:
        f.setparams((1, 2, RATE, length, "NONE", ""))
        f.writeframes(np.rint(mix * 32767).astype("<i2").tobytes())


def timestamp(frame):
    secs, ms = divmod(round(frame * 1000 / FPS), 1000)
    mins, s = divmod(secs, 60)
    return f"{mins // 60:02}:{mins % 60:02}:{s:02},{ms:03}"


def subtitles(cuts):
    return "".join(
        f"{i}\n{timestamp(c.start)} --> {timestamp(c.stop)}\n{c.shot['text']}\n\n"
        for i, c in enumerate(cuts, 1)
    )
