"""Render a shot list, without a browser or hosted services."""

import argparse
import importlib.util
import json
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

from PIL import Image

from engine import design, lettering, media
from engine.motion import (
    DEFAULT_POLICY,
    NormalizedMotion,
    animation_sample_frames,
    apply_local_motion,
    normalize_local_motion,
    resolve_motion,
    validate_local_animation,
)
from engine.timeline import FPS, RATE, soundtrack, subtitles, timeline


@lru_cache(maxsize=8)
def load_art(folder: Path):
    script = folder / "art.py"
    if not script.is_file():
        from examples.wheel.art import frame

        return frame
    spec = importlib.util.spec_from_file_location(f"snapcut_art_{abs(hash(script))}", script)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载动画脚本 {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "frame"):
        raise ValueError(f"{script} 缺少 frame(cut, k) 函数")
    return module.frame


def _cut_motion(cut, journey, policy=DEFAULT_POLICY, motion=None):
    if isinstance(motion, NormalizedMotion):
        return motion
    if motion is not None:
        return normalize_local_motion(motion, policy, "local_motion")
    shot = cut.shot
    if "local_motion" in shot:
        return normalize_local_motion(shot["local_motion"], policy, "shots[].local_motion")
    if journey is not None:
        name = shot.get("world")
        spec = getattr(journey, "worlds", {}).get(name, {})
        return normalize_local_motion(
            spec.get("local_motion"), policy, f"worlds.{name}.local_motion"
        )
    return normalize_local_motion(None, policy)


def _base_frames(cut, root, keys, journey=None):
    """Yield ``(shot_frame, image)`` from one media stream or art function."""
    keys = sorted(set(int(k) for k in keys))
    if not keys:
        return
    shot = cut.shot
    split = cut.accent if "insert" in shot else cut.length
    for start, end, key in [(0, split, "media"), (split, cut.length, "insert")]:
        wanted = [k for k in keys if start <= k < end]
        if start == end or not wanted:
            continue
        wanted_set = set(wanted)
        if key in shot:
            offset = shot.get("offset" if key == "media" else "insert_offset", 0)
            last = max(wanted)
            frames = media.frames(
                root / shot[key], last - start + 1, design.SIZE, FPS, float(offset)
            )
            try:
                for index, image in enumerate(frames, start):
                    if index in wanted_set:
                        yield index, image
                    if index >= last:
                        break
            finally:
                frames.close()
        else:
            if journey is not None:

                def frame(c, k):
                    return journey.frame(c.start + k)
            elif shot.get("scene", "card") == "card":

                def frame(c, k):
                    return design.card(c.shot, k / max(1, c.length - 1))
            else:
                frame = load_art(root)
            for index in wanted:
                yield index, frame(cut, index)


def pictures(
    cut,
    root,
    sample=False,
    clean=False,
    journey=None,
    motion=None,
    only=None,
):
    """Render frames with local teaching motion, then optional captions."""
    policy = getattr(journey, "motion", DEFAULT_POLICY)
    normalized = _cut_motion(cut, journey, policy, motion)
    if only is not None:
        if sample:
            raise ValueError("pictures 的 sample 与 only 不能同时使用")
        keys = sorted(set(int(k) for k in only))
    elif sample:
        middle = min(cut.length - 1, max(cut.length // 2, cut.accent + 6))
        keys = [middle]
    else:
        keys = list(range(cut.length))
    for index, image in _base_frames(cut, root, keys, journey):
        image = apply_local_motion(image, normalized, cut, index)
        if not clean and journey is not None:
            lettering.typeset(image, cut, index, journey)
        elif not clean:
            design.caption(image, cut, index)
        yield image


def covers(project, cut, root, out, journey=None, motion=None):
    img = next(
        pictures(
            cut,
            root,
            sample=True,
            clean=True,
            journey=journey,
            motion=motion,
        )
    )
    line = project.get("cover_line") or project.get("title") or cut.shot["text"]
    # Reserve the bottom of both crops for a single hook.
    for ratio, box in [("9x16", (0, 0, 1080, 1920)), ("3x4", (0, 120, 1080, 1560))]:
        poster = img.crop(box)
        y = round(poster.height * 0.805) if ratio == "9x16" else 1285
        poster.paste(design.INK, (0, y - 87, 1080, y + 87))
        design.title(poster, line, 530, y, 105, design.GOLD, 953)
        poster.save(out / f"cover-{ratio}.jpg", quality=94, subsampling=0)


@contextmanager
def encoder(path, audio):
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-s",
        "1080x1920",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(audio),
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-crf",
        "17",
        "-preset",
        "veryfast",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            yield proc.stdin
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg 导出失败")
        finally:
            if proc.poll() is None:
                proc.kill()


def render(film: Path, out: Path, sheet_only=False, pilot=None, kit=False):
    project = json.loads(film.read_text(encoding="utf-8-sig"))
    policy = resolve_motion(project)
    load_art.cache_clear()
    cuts = timeline(project, film.parent, pilot)
    style = project.get("style", "drive")
    journey = None
    if style == "silk":
        from engine.scroll import Journey

        # Keep the complete scene schedule so previews hard-cut on section edges.
        camera_cuts = cuts
        if pilot:
            try:
                camera_cuts = timeline(project, film.parent)
            except (ValueError, OSError, subprocess.SubprocessError):
                # Later audio may not have been recorded yet.
                camera_cuts = cuts
        journey = Journey(camera_cuts, film.parent, project=project)
    motions = {}
    animation_reports = {}
    for index, cut in enumerate(cuts, 1):
        motion = _cut_motion(cut, journey, policy)
        motions[index] = motion
        frames = list(
            pictures(
                cut,
                film.parent,
                clean=True,
                journey=journey,
                motion=motion,
                only=animation_sample_frames(cut),
            )
        )
        engine_label = "Silk 固定插画" if journey is not None else "CPU/素材"
        animation_reports[index] = validate_local_animation(
            frames,
            policy,
            label=f"第 {index:02} 镜（{engine_label}）",
            cut=cut,
        )
    out.mkdir(parents=True, exist_ok=True)
    print(f"{len(cuts)} shots / {cuts[-1].stop / FPS:.2f} s / {FPS} fps", flush=True)
    changed = [report["changed_pixels"] for report in animation_reports.values()]
    print(
        f"固定舞台局部动画验收：{len(cuts)}/{len(cuts)} 镜通过"
        f"（主体区变化 {min(changed)}–{max(changed)} 像素）",
        flush=True,
    )
    cols = min(len(cuts), 5)
    sheet = Image.new(
        "RGB", (cols * 275 - 5, ((len(cuts) + cols - 1) // cols) * 485 - 5), "#08151a"
    )
    log = []
    for i, cut in enumerate(cuts):
        img = next(
            pictures(
                cut,
                film.parent,
                sample=True,
                journey=journey,
                motion=motions[i + 1],
            )
        )
        sheet.paste(
            img.resize((270, 480), Image.Resampling.LANCZOS), (i % cols * 275, i // cols * 485)
        )
        log.append(
            {
                "start_frame": cut.start,
                "end_frame_exclusive": cut.stop,
                "key_frame": cut.start + cut.accent,
                "speech_s": round(len(cut.voice) / RATE, 3),
                "text": cut.shot["text"],
                "animation_verified": True,
                "animation": animation_reports[i + 1],
            }
        )
    empty = (-len(cuts)) % cols
    if empty:
        center = (cols - empty / 2) * 275
        design.paste(
            sheet,
            lettering.line(project.get("title") or film.stem, "", 60, empty * 255, lettering.GOLD),
            center,
            sheet.height - 260,
        )
        details = f"{len(cuts)} 镜   /   {cuts[-1].stop / FPS:.1f} 秒"
        design.paste(
            sheet, lettering.line(details, "", 31, empty * 247), center, sheet.height - 175
        )
    sheet.save(out / "sheet.jpg", quality=92, subsampling=0)
    (out / "captions.srt").write_text(subtitles(cuts), encoding="utf-8")
    (out / "cuts.json").write_text(
        json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if kit:
        if journey:
            lettering.cover(journey.frame(0), project, out)
        else:
            covers(project, cuts[0], film.parent, out, motion=motions[1])
        copy = project.get("title", film.stem) + "\n\n" + project.get("description", "")
        (out / "publish.txt").write_text(copy.strip() + "\n", encoding="utf-8")
    if sheet_only:
        return
    with tempfile.TemporaryDirectory(dir=out) as temp:
        wav, movie = Path(temp) / "mix.wav", Path(temp) / "film.mp4"
        soundtrack(cuts, project.get("bpm", 120), wav, style=style)
        with encoder(movie, wav) as stream:
            for i, cut in enumerate(cuts, 1):
                print(f"shot {i:02}/{len(cuts)}", flush=True)
                for img in pictures(
                    cut, film.parent, journey=journey, motion=motions[i]
                ):
                    stream.write(img.tobytes())
        if kit:
            soundtrack(cuts, project.get("bpm", 120), wav, music=False, style=style)
            dry = Path(temp) / "no-music.mp4"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-y",
                    "-i",
                    str(movie),
                    "-i",
                    str(wav),
                    "-map",
                    "0:v",
                    "-map",
                    "1:a",
                    "-c:v",
                    "copy",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "160k",
                    "-movflags",
                    "+faststart",
                    str(dry),
                ],
                check=True,
            )
            dry.replace(out / "no-music.mp4")
        movie.replace(out / "film.mp4")
    print(out / "film.mp4")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(
        description="知织科普 · 从分句音频、分镜和本地素材导出竖屏视频"
    )
    cli.add_argument(
        "film", type=Path, nargs="?", default=design.ROOT / "examples/spring/film.json"
    )
    cli.add_argument("--out", type=Path, help="导出目录，默认为 build/项目目录名")
    cli.add_argument("--sheet", action="store_true", help="只导出拼图、字幕和切点表")
    cli.add_argument("--pilot", type=int, help="在指定秒数之后的第一个分句结尾停下")
    cli.add_argument("--kit", action="store_true", help="同时生成两种封面、发布文案和无配乐版")
    args = cli.parse_args()
    if args.pilot is not None and args.pilot < 1:
        cli.error("--pilot 需要正整数秒")
    if not shutil.which("ffmpeg"):
        cli.error("找不到 ffmpeg，请安装后加入 PATH")
    try:
        folder = args.film.resolve().parent.name + ("-pilot" if args.pilot else "")
        render(args.film, args.out or Path("build") / folder, args.sheet, args.pilot, args.kit)
    except (OSError, TypeError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        cli.error(str(exc))
