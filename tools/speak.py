"""Generate a separate offline Mandarin narration track for each shot."""

import argparse
import json
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np


def engine(folder: Path, threads: int):
    try:
        import sherpa_onnx as sherpa
    except ImportError as exc:
        raise RuntimeError("Install sherpa-onnx first. See docs/voice.md") from exc
    for name in ("model.onnx", "voices.bin", "tokens.txt", "lexicon-us-en.txt", "lexicon-zh.txt"):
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


def render(args):
    film = json.loads(args.film.read_text(encoding="utf-8-sig"))
    shots = film.get("shots") if isinstance(film, dict) else None
    if not isinstance(shots, list) or not shots:
        raise ValueError("Expected a nonempty shots array")
    output = args.film.parent / "voice"
    clips = []
    for i, shot in enumerate(shots, 1):
        text = shot.get("say") if isinstance(shot, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Shot {i} needs nonempty say text")
        target = output / f"{i:02}.wav"
        if target.is_dir():
            raise IsADirectoryError(str(target))
        if not args.force and (target.exists() or target.is_symlink()):
            raise FileExistsError(f"{target} exists. Use --force to replace the voice tracks.")
        clips.append((text, target))

    tts = engine(args.model.resolve(), args.threads)
    output.mkdir(parents=True, exist_ok=True)
    # Preserve the previous narration if any line fails to synthesize.
    with TemporaryDirectory(dir=output) as temp:
        for text, target in clips:
            audio = tts.generate(text, sid=args.sid, speed=args.speed)
            samples = np.asarray(audio.samples, dtype=np.float32)
            if not samples.size or not np.isfinite(samples).all() or not samples.any():
                raise RuntimeError(f"No valid audio for {target.name}")
            pcm = np.rint(np.clip(samples, -1, 1) * 32767).astype("<i2")
            with wave.open(str(Path(temp) / target.name), "wb") as wav:
                wav.setparams((1, 2, audio.sample_rate, len(pcm), "NONE", "not compressed"))
                wav.writeframes(pcm.tobytes())
            print(f"{target.name}  {len(samples) / audio.sample_rate:.3f}s", flush=True)
        for _, target in clips:
            (Path(temp) / target.name).replace(target)
    print(f"Wrote {len(clips)} clips to {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film", type=Path)
    parser.add_argument(
        "--model", required=True, type=Path, help="Extracted kokoro-multi-lang-v1_1 folder"
    )
    parser.add_argument(
        "--sid", type=int, default=3, help="3-57 Mandarin female or 58-102 Mandarin male"
    )
    parser.add_argument("--speed", type=float, default=1.12)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--force", action="store_true", help="Replace existing numbered clips")
    args = parser.parse_args()
    if not 3 <= args.sid <= 102 or not 0.5 <= args.speed <= 2.0 or args.threads < 1:
        parser.error("Require sid 3-102, speed 0.5-2.0 and positive threads")
    try:
        render(args)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
