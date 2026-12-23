"""Find the first spoken keyword in each clip and write an aligned storyboard."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.timeline import RATE, speech


def recognizer(folder: Path):
    try:
        import sherpa_onnx
    except ImportError as exc:
        raise RuntimeError("请先安装 sherpa-onnx，见 docs/voice.md") from exc
    model, tokens = folder / "model.int8.onnx", folder / "tokens.txt"
    if not model.is_file() or not tokens.is_file():
        raise ValueError(f"{folder} 中需要 model.int8.onnx 和 tokens.txt")
    return sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(model), tokens=str(tokens), num_threads=4, language="zh", use_itn=False
    )


def keyword_time(result, key, duration):
    """Map the first character of a match back to its token's timestamp."""
    if not key or len(result.tokens) != len(result.timestamps):
        return None
    parts = [token.replace("▁", " ") for token in result.tokens]
    pos = "".join(parts).find(key)
    if pos < 0:
        return None
    for part, stamp in zip(parts, result.timestamps):
        if pos < len(part):
            at = round(float(stamp), 3)
            return at if 0 <= at < duration else None
        pos -= len(part)


def align(film: Path, model: Path, force: bool):
    output = film.with_name("aligned.json")
    if output.is_symlink() or (output.exists() and output.samefile(film)):
        raise ValueError("请提供独立的分镜原稿，输出不能是原文件或符号链接")
    if output.exists() and not force:
        raise FileExistsError(f"{output} 已存在，使用 --force 替换副本")
    project = json.loads(film.read_text(encoding="utf-8-sig"))
    shots = project.get("shots") if isinstance(project, dict) else None
    if not isinstance(shots, list) or not shots:
        raise ValueError("shots 需要至少一个镜头")

    asr = recognizer(model)
    review = []
    for i, shot in enumerate(shots, 1):
        if not isinstance(shot, dict):
            raise TypeError(f"第 {i} 镜需要一个对象")
        key = shot.get("spoken_key") or shot.get("key", "")
        source = shot.get("audio", f"voice/{i:02}.wav")
        if not isinstance(key, str) or not isinstance(source, str):
            raise TypeError(f"第 {i} 镜的关键词和音频路径应为字符串")
        voice = speech(film.parent / source)
        stream = asr.create_stream()
        stream.accept_waveform(RATE, voice)
        asr.decode_stream(stream)
        result = stream.result
        at = keyword_time(result, key.strip(), len(voice) / RATE)
        if at is None:
            shot.pop("key_at", None)
            review.append(str(i))
        else:
            shot["key_at"] = at
        status = "需复核" if at is None else f"{at:.3f}s"
        print(f"{i:02}  {result.text}  [{key}] {status}", flush=True)

    with output.open("w" if force else "x", encoding="utf-8") as out:
        json.dump(project, out, ensure_ascii=False, indent=2)
        out.write("\n")
    print(f"已保存 {output}。需复核的镜头为 {'、'.join(review) or '无'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film", type=Path)
    parser.add_argument(
        "--model", type=Path, required=True, help="Extracted SenseVoice INT8 folder"
    )
    parser.add_argument("--force", action="store_true", help="Replace aligned.json")
    args = parser.parse_args()
    try:
        align(args.film, args.model, args.force)
    except (TypeError, ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
