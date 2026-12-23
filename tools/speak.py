"""Generate a separate Mandarin narration track for each shot.

When config/voice.json and its API-key environment variable are ready, Qwen TTS
is preferred; otherwise the existing offline Kokoro flow is used.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import wave
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "voice.json"
SAMPLE_RATE = 24_000
DEFAULT_KOKORO_SPEED = 1.12
NATIVE_TTS_PATH = "/api/v1/services/audio/tts/SpeechSynthesizer"


class ProviderUnavailable(RuntimeError):
    """Raised when a configured TTS provider cannot be used."""


@dataclass(frozen=True)
class QwenSettings:
    endpoint: str
    api_key: str
    model: str
    voice: str
    speed: float | None
    instruction: str | None
    timeout: float


def engine(folder: Path, threads: int):
    try:
        import sherpa_onnx as sherpa
    except ImportError as exc:
        raise RuntimeError("Install sherpa-onnx first. See docs/voice.md") from exc
    for name in (
        "model.onnx",
        "voices.bin",
        "tokens.txt",
        "lexicon-us-en.txt",
        "lexicon-zh.txt",
    ):
        if not (folder / name).is_file():
            raise FileNotFoundError(f"Missing Kokoro file: {folder / name}")
    kokoro = sherpa.OfflineTtsKokoroModelConfig(
        model=str(folder / "model.onnx"),
        voices=str(folder / "voices.bin"),
        tokens=str(folder / "tokens.txt"),
        lexicon=f"{folder / 'lexicon-us-en.txt'},{folder / 'lexicon-zh.txt'}",
    )
    model = sherpa.OfflineTtsModelConfig(kokoro=kokoro, num_threads=threads)
    config = sherpa.OfflineTtsConfig(model=model, silence_scale=1.0)
    if not config.validate():
        raise ValueError(f"Invalid Kokoro model in {folder}")
    return sherpa.OfflineTts(config)


def qwen_settings(config_path: Path) -> QwenSettings:
    if not config_path.is_file():
        raise ProviderUnavailable(f"Voice config not found: {config_path}")
    try:
        config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProviderUnavailable(f"Cannot read voice config {config_path}: {exc}") from exc
    if not isinstance(config, dict) or config.get("provider") != "qwen":
        raise ProviderUnavailable("Voice config provider is not qwen")
    qwen = config.get("qwen")
    if not isinstance(qwen, dict):
        raise ProviderUnavailable("Voice config is missing the qwen object")
    base_url = qwen.get("base_url")
    key_env = qwen.get("api_key_env")
    models = qwen.get("models")
    model = models.get("tts") if isinstance(models, dict) else None
    if not all(isinstance(value, str) and value.strip() for value in (base_url, key_env, model)):
        raise ProviderUnavailable(
            "Voice config needs qwen.base_url, qwen.api_key_env and qwen.models.tts"
        )
    parsed = urllib.parse.urlsplit(base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ProviderUnavailable(f"Invalid qwen.base_url: {base_url}")
    explicit_endpoint = qwen.get("endpoint")
    if explicit_endpoint is not None:
        if not isinstance(explicit_endpoint, str) or not explicit_endpoint.strip():
            raise ProviderUnavailable("qwen.endpoint must be a nonempty string")
        parsed_endpoint = urllib.parse.urlsplit(explicit_endpoint)
        if parsed_endpoint.scheme not in {"http", "https"} or not parsed_endpoint.netloc:
            raise ProviderUnavailable(f"Invalid qwen.endpoint: {explicit_endpoint}")
        endpoint = explicit_endpoint
    else:
        base_path = parsed.path.rstrip("/")
        compatible_at = base_path.find("/compatible-mode")
        path_prefix = base_path[:compatible_at] if compatible_at >= 0 else ""
        endpoint = urllib.parse.urlunsplit(
            (parsed.scheme, parsed.netloc, path_prefix + NATIVE_TTS_PATH, "", "")
        )
    api_key = os.environ.get(key_env, "").strip()
    if not api_key:
        raise ProviderUnavailable(f"Environment variable {key_env} is not set")
    voice = qwen.get("voice", "longanlufeng")
    if not isinstance(voice, str) or not voice.strip():
        raise ProviderUnavailable("qwen.voice must be a nonempty string")
    speed = qwen.get("speed")
    if speed is not None:
        try:
            speed = float(speed)
        except (TypeError, ValueError) as exc:
            raise ProviderUnavailable("qwen.speed must be a number") from exc
        if not 0.5 <= speed <= 2.0:
            raise ProviderUnavailable("qwen.speed must be between 0.5 and 2.0")
    try:
        timeout = float(qwen.get("timeout", 120))
    except (TypeError, ValueError) as exc:
        raise ProviderUnavailable("qwen.timeout must be a number") from exc
    if timeout <= 0:
        raise ProviderUnavailable("qwen.timeout must be positive")
    instruction = qwen.get("instruction")
    if instruction is not None and (
        not isinstance(instruction, str) or not instruction.strip()
    ):
        raise ProviderUnavailable("qwen.instruction must be a nonempty string")
    return QwenSettings(
        endpoint=endpoint,
        api_key=api_key,
        model=model.strip(),
        voice=voice.strip(),
        speed=speed,
        instruction=instruction.strip() if instruction is not None else None,
        timeout=timeout,
    )


def _http_error_detail(exc: urllib.error.HTTPError) -> str:
    try:
        raw = exc.read(4096).decode("utf-8", errors="replace").strip()
    except OSError:
        raw = ""
    if not raw:
        return str(exc.reason)
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return raw[:300]
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            message = error.get("message")
            if isinstance(message, str) and message:
                return message[:300]
        if isinstance(error, str) and error:
            return error[:300]
        message = payload.get("message")
        if isinstance(message, str) and message:
            return message[:300]
    return raw[:300]


def _base64_audio(encoded: Any) -> bytes | None:
    if not isinstance(encoded, str) or not encoded.strip():
        return None
    try:
        return base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError) as exc:
        raise ProviderUnavailable("Qwen TTS returned invalid base64 audio") from exc


def _audio_from_response(data: bytes, content_type: str) -> bytes:
    if data.startswith(b"RIFF") or "json" not in content_type.lower():
        return data
    try:
        payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProviderUnavailable("Qwen TTS returned invalid JSON") from exc
    encoded = payload.get("audio") if isinstance(payload, dict) else None
    if encoded is None and isinstance(payload, dict):
        rows = payload.get("data")
        if isinstance(rows, list) and rows and isinstance(rows[0], dict):
            encoded = rows[0].get("b64_json") or rows[0].get("audio")
    audio = _base64_audio(encoded)
    if audio is not None:
        return audio
    message = payload.get("message") if isinstance(payload, dict) else None
    raise ProviderUnavailable(
        f"Qwen TTS returned JSON without audio{': ' + str(message)[:200] if message else ''}"
    )


def _payload_audio_url(payload: Any) -> str | None:
    if not isinstance(payload, dict):
        return None
    output = payload.get("output")
    if not isinstance(output, dict):
        return None
    audio = output.get("audio")
    if not isinstance(audio, dict):
        return None
    url = audio.get("url")
    return url.strip() if isinstance(url, str) and url.strip() else None


def _payload_audio_data(payload: Any) -> bytes | None:
    if not isinstance(payload, dict):
        return None
    output = payload.get("output")
    audio = output.get("audio") if isinstance(output, dict) else None
    encoded = audio.get("data") if isinstance(audio, dict) else None
    return _base64_audio(encoded)


def _download_audio(url: str, timeout: float) -> bytes:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ProviderUnavailable("Qwen TTS returned an invalid audio URL")
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read()
    except urllib.error.HTTPError as exc:
        raise ProviderUnavailable(
            f"Qwen TTS audio download HTTP {exc.code}: {_http_error_detail(exc)}"
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        raise ProviderUnavailable(f"Qwen TTS audio download failed: {reason}") from exc
    if not data:
        raise ProviderUnavailable("Qwen TTS audio download returned empty data")
    return data


def _wav_samples(raw: bytes, width: int) -> np.ndarray:
    if width == 1:
        values = np.frombuffer(raw, dtype=np.uint8).astype(np.float32)
        return (values - 128.0) / 128.0
    if width == 2:
        return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if width == 3:
        values = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        signed = values[:, 0] | (values[:, 1] << 8) | (values[:, 2] << 16)
        signed = np.where(signed & 0x800000, signed - 0x1000000, signed)
        return signed.astype(np.float32) / 8388608.0
    if width == 4:
        return np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    raise ValueError(f"Unsupported WAV sample width: {width}")


def _write_normalized_wav(data: bytes, target: Path) -> float:
    with wave.open(io.BytesIO(data), "rb") as source:
        channels = source.getnchannels()
        width = source.getsampwidth()
        rate = source.getframerate()
        frames = source.getnframes()
        raw = source.readframes(frames)
    if channels < 1 or frames < 1 or not raw:
        raise ValueError("WAV contains no audio")
    samples = _wav_samples(raw, width).reshape(-1, channels).mean(axis=1)
    if rate != SAMPLE_RATE and samples.size > 1:
        target_frames = max(1, round(samples.size * SAMPLE_RATE / rate))
        positions = np.arange(target_frames, dtype=np.float64) * (rate / SAMPLE_RATE)
        samples = np.interp(
            positions,
            np.arange(samples.size, dtype=np.float64),
            samples,
        ).astype(np.float32)
    if not samples.size or not np.isfinite(samples).all() or not samples.any():
        raise ValueError("Decoded WAV contains no valid audio")
    pcm = np.rint(np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(str(target), "wb") as wav:
        wav.setparams((1, 2, SAMPLE_RATE, len(pcm), "NONE", "not compressed"))
        wav.writeframes(pcm.tobytes())
    return len(pcm) / SAMPLE_RATE


def _write_wav_any(data: bytes, target: Path) -> float:
    if not data:
        raise ProviderUnavailable("Qwen TTS returned empty audio")
    try:
        return _write_normalized_wav(data, target)
    except (wave.Error, EOFError, ValueError):
        if target.exists():
            target.unlink()
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ProviderUnavailable("Qwen TTS returned non-PCM audio and FFmpeg is unavailable")
    with TemporaryDirectory() as temp:
        source = Path(temp) / "response.audio"
        source.write_bytes(data)
        result = subprocess.run(
            [
                ffmpeg,
                "-y",
                "-v",
                "error",
                "-i",
                str(source),
                "-vn",
                "-ac",
                "1",
                "-ar",
                str(SAMPLE_RATE),
                "-c:a",
                "pcm_s16le",
                str(target),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0 or not target.is_file():
            detail = (result.stderr or "FFmpeg failed to decode audio").strip().splitlines()
            raise ProviderUnavailable(detail[-1][:300] if detail else "FFmpeg failed to decode audio")
    with wave.open(str(target), "rb") as wav:
        return wav.getnframes() / wav.getframerate()


def _qwen_audio(settings: QwenSettings, text: str, speed: float | None) -> bytes:
    parameters: dict[str, Any] = {
        "text": text,
        "voice": settings.voice,
        "format": "wav",
        "sample_rate": SAMPLE_RATE,
    }
    if speed is not None:
        parameters["rate"] = speed
    if settings.instruction is not None:
        parameters["instruction"] = settings.instruction
    payload: dict[str, Any] = {
        "model": settings.model,
        "input": parameters,
    }
    request = urllib.request.Request(
        settings.endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {settings.api_key}",
            "Content-Type": "application/json",
            "Accept": "audio/wav, audio/mpeg, application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=settings.timeout) as response:
            data = response.read()
            content_type = response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as exc:
        raise ProviderUnavailable(
            f"Qwen TTS HTTP {exc.code}: {_http_error_detail(exc)}"
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        raise ProviderUnavailable(f"Qwen TTS request failed: {reason}") from exc
    if data.startswith(b"RIFF") or "json" not in content_type.lower():
        return data
    try:
        response_payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProviderUnavailable("Qwen TTS returned invalid JSON") from exc
    audio = _payload_audio_data(response_payload)
    if audio is not None:
        return audio
    try:
        return _audio_from_response(data, content_type)
    except ProviderUnavailable:
        pass
    url = _payload_audio_url(response_payload)
    if url is not None:
        return _download_audio(url, settings.timeout)
    message = response_payload.get("message") if isinstance(response_payload, dict) else None
    code = response_payload.get("code") if isinstance(response_payload, dict) else None
    detail = message or code or "JSON response without audio"
    raise ProviderUnavailable(f"Qwen TTS returned no audio: {str(detail)[:300]}")


def _shots(film_path: Path, force: bool) -> tuple[list[tuple[str, Path]], Path]:
    film = json.loads(film_path.read_text(encoding="utf-8-sig"))
    shots = film.get("shots") if isinstance(film, dict) else None
    if not isinstance(shots, list) or not shots:
        raise ValueError("Expected a nonempty shots array")
    output = film_path.parent / "voice"
    clips = []
    for i, shot in enumerate(shots, 1):
        text = shot.get("say") if isinstance(shot, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Shot {i} needs nonempty say text")
        target = output / f"{i:02}.wav"
        if target.is_dir():
            raise IsADirectoryError(str(target))
        if not force and (target.exists() or target.is_symlink()):
            raise FileExistsError(f"{target} exists. Use --force to replace the voice tracks.")
        clips.append((text, target))
    return clips, output


def _commit_clips(clips: list[tuple[str, Path]], output: Path, synthesize) -> None:
    output.mkdir(parents=True, exist_ok=True)
    # Preserve the previous narration if any line fails to synthesize.
    with TemporaryDirectory(dir=output) as temp:
        for text, target in clips:
            duration = synthesize(text, Path(temp) / target.name)
            print(f"{target.name}  {duration:.3f}s", flush=True)
        for _, target in clips:
            (Path(temp) / target.name).replace(target)
    print(f"Wrote {len(clips)} clips to {output}")


def _render_qwen(
    clips: list[tuple[str, Path]],
    output: Path,
    settings: QwenSettings,
    speed: float | None,
) -> None:
    def synthesize(text: str, target: Path) -> float:
        audio = _qwen_audio(settings, text, speed)
        return _write_wav_any(audio, target)

    _commit_clips(clips, output, synthesize)


def _render_kokoro(clips: list[tuple[str, Path]], args, output: Path) -> None:
    if args.model is None:
        raise ProviderUnavailable("Kokoro fallback requires --model")
    tts = engine(args.model.resolve(), args.threads)
    speed = args.speed if args.speed is not None else DEFAULT_KOKORO_SPEED

    def synthesize(text: str, target: Path) -> float:
        audio = tts.generate(text, sid=args.sid, speed=speed)
        samples = np.asarray(audio.samples, dtype=np.float32)
        if not samples.size or not np.isfinite(samples).all() or not samples.any():
            raise RuntimeError(f"No valid audio for {target.name}")
        pcm = np.rint(np.clip(samples, -1, 1) * 32767).astype("<i2")
        with wave.open(str(target), "wb") as wav:
            wav.setparams((1, 2, audio.sample_rate, len(pcm), "NONE", "not compressed"))
            wav.writeframes(pcm.tobytes())
        return len(samples) / audio.sample_rate

    _commit_clips(clips, output, synthesize)


def render(args) -> None:
    clips, output = _shots(args.film, args.force)
    provider = args.provider
    if provider in {"auto", "qwen"}:
        try:
            settings = qwen_settings(args.config)
        except ProviderUnavailable as exc:
            if provider == "qwen":
                raise
            if args.model is None:
                raise ProviderUnavailable(
                    f"Qwen TTS unavailable ({exc}); pass --model for the Kokoro fallback"
                ) from exc
            if args.config.is_file():
                print(f"Qwen TTS unavailable ({exc}); using Kokoro.", file=sys.stderr)
        else:
            speed = args.speed if args.speed is not None else settings.speed
            try:
                _render_qwen(clips, output, settings, speed)
                print(f"Provider: Qwen {settings.model}", flush=True)
                return
            except (ProviderUnavailable, OSError, ValueError) as exc:
                if provider == "qwen":
                    raise ProviderUnavailable(str(exc)) from exc
                if args.model is None:
                    raise ProviderUnavailable(
                        f"Qwen TTS failed ({exc}); pass --model for the Kokoro fallback"
                    ) from exc
                print(f"Qwen TTS failed ({exc}); falling back to Kokoro.", file=sys.stderr)
    _render_kokoro(clips, args, output)
    print("Provider: Kokoro", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film", type=Path)
    parser.add_argument(
        "--model",
        type=Path,
        help="Kokoro model folder; required only for Kokoro or as an automatic fallback",
    )
    parser.add_argument(
        "--provider",
        choices=("auto", "qwen", "kokoro"),
        default="auto",
        help="auto prefers configured Qwen and falls back to Kokoro (default)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="Voice provider config path (default: config/voice.json)",
    )
    parser.add_argument(
        "--sid", type=int, default=3, help="3-57 Mandarin female or 58-102 Mandarin male"
    )
    parser.add_argument(
        "--speed",
        type=float,
        help="Speaking speed; Kokoro defaults to 1.12 and Qwen uses config/API default",
    )
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--force", action="store_true", help="Replace existing numbered clips")
    args = parser.parse_args()
    if not 3 <= args.sid <= 102 or args.threads < 1:
        parser.error("Require sid 3-102 and positive threads")
    if args.speed is not None and not 0.5 <= args.speed <= 2.0:
        parser.error("Require speed 0.5-2.0")
    try:
        render(args)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
