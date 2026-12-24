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

from engine import design, landscape as landscape_engine, lettering, media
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


@lru_cache(maxsize=8)
def _load_frame_script(script: Path, label: str):
    spec = importlib.util.spec_from_file_location(
        f"snapcut_{label}_{abs(hash(script))}", script
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载动画脚本 {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "frame"):
        raise ValueError(f"{script} 缺少 frame(cut, k) 函数")
    return module.frame


def load_landscape_art(folder: Path, project=None):
    """Load an optional native 1920x1080 landscape script.

    A missing implicit ``art_landscape.py`` selects the fixed teaching-stage
    fallback.  An explicitly declared ``landscape.art`` that is missing remains
    a hard error from :func:`engine.landscape.native_script`.
    """
    script = landscape_engine.native_script(project or {}, Path(folder))
    if script is None:
        return None
    return _load_frame_script(script, "landscape")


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
def encoder(path, audio, size=(1080, 1920)):
    width, height = size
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
        f"{width}x{height}",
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


def _prepare(film: Path, pilot=None, offline=False):
    project = json.loads(film.read_text(encoding="utf-8-sig"))
    policy = resolve_motion(project)
    load_art.cache_clear()
    _load_frame_script.cache_clear()
    cuts = timeline(project, film.parent, pilot, offline=offline)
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
    print(f"{len(cuts)} shots / {cuts[-1].stop / FPS:.2f} s / {FPS} fps", flush=True)
    changed = [report["changed_pixels"] for report in animation_reports.values()]
    print(
        f"固定舞台局部动画验收：{len(cuts)}/{len(cuts)} 镜通过"
        f"（主体区变化 {min(changed)}–{max(changed)} 像素）",
        flush=True,
    )
    return {
        "project": project,
        "cuts": cuts,
        "style": style,
        "journey": journey,
        "motions": motions,
        "animation_reports": animation_reports,
        "policy": policy,
    }


def _portrait_still(prepared, root: Path, index: int, cut, *, clean=True):
    frames = pictures(
        cut,
        root,
        clean=clean,
        journey=prepared["journey"],
        motion=prepared["motions"][index],
        only=[cut.length - 1],
    )
    return next(frames)


def _cut_log(cuts, animation_reports):
    return [
        {
            "start_frame": cut.start,
            "end_frame_exclusive": cut.stop,
            "key_frame": cut.start + cut.accent,
            "speech_s": round(len(cut.voice) / RATE, 3),
            "text": cut.shot["text"],
            "animation_verified": True,
            "animation": animation_reports[index],
        }
        for index, cut in enumerate(cuts, 1)
    ]


def _native_landscape_image(function, cut, k, label):
    image = function(cut, k)
    if not isinstance(image, Image.Image):
        raise ValueError(f"{label} 的横屏画稿需要返回 Pillow 图像")
    if image.size != landscape_engine.SIZE:
        raise ValueError(
            f"{label} 的横屏画稿需要 {landscape_engine.SIZE[0]}x"
            f"{landscape_engine.SIZE[1]}，实际为 {image.width}x{image.height}"
        )
    return image.convert("RGB")


def _prepare_landscape(prepared, root: Path):
    """Validate native landscape art, or return the whole fixed-stage fallback."""
    project = prepared["project"]
    cuts = prepared["cuts"]
    native = load_landscape_art(root, project)
    fallback = ""
    if native is not None:
        reports = {}
        try:
            for index, cut in enumerate(cuts, 1):
                frames = [
                    _native_landscape_image(
                        native, cut, k, f"第 {index:02} 镜原生横屏画稿"
                    )
                    for k in animation_sample_frames(cut)
                ]
                reports[index] = validate_local_animation(
                    frames,
                    landscape_engine.POLICY,
                    label=f"第 {index:02} 镜（原生横屏画稿）",
                    cut=cut,
                )
        except ValueError as exc:
            fallback = f"原生横屏画稿未通过固定舞台/局部动画验收，整套回退固定教学舞台：{exc}"
        else:
            print("横屏模式：原生画稿，固定舞台局部动画验收通过", flush=True)
            return {
                "mode": "native",
                "fallback_reason": "",
                "animation_reports": reports,
                "native": native,
                "stages": {},
            }

    stages = {}
    reports = {}
    for index, cut in enumerate(cuts, 1):
        sample = _portrait_still(prepared, root, index, cut)
        stage = landscape_engine.Stage(
            sample, project, cut, index, len(cuts)
        )
        stages[index] = stage
        portrait_frames = list(
            pictures(
                cut,
                root,
                clean=True,
                journey=prepared["journey"],
                motion=prepared["motions"][index],
                only=animation_sample_frames(cut),
            )
        )
        frames = [
            stage.compose(portrait, k)
            for portrait, k in zip(
                portrait_frames, animation_sample_frames(cut), strict=True
            )
        ]
        reports[index] = validate_local_animation(
            frames,
            landscape_engine.POLICY,
            label=f"第 {index:02} 镜（固定横屏教学舞台）",
            cut=cut,
        )
    if fallback:
        print(f"横屏模式：固定教学舞台（{fallback}）", flush=True)
    else:
        print("横屏模式：固定教学舞台，未发现原生横屏画稿", flush=True)
    return {
        "mode": "stage",
        "fallback_reason": fallback,
        "animation_reports": reports,
        "native": None,
        "stages": stages,
    }


def _landscape_still(prepared, plan, root: Path, index: int, cut, *, captions=False):
    if plan["mode"] == "native":
        image = _native_landscape_image(
            plan["native"], cut, cut.length - 1, f"第 {index:02} 镜原生横屏画稿"
        )
    else:
        portrait = _portrait_still(prepared, root, index, cut)
        image = plan["stages"][index].compose(portrait, cut.length - 1)
    if captions:
        image = image.copy()
        landscape_engine.caption(image, cut, cut.length - 1)
    return image


def _landscape_frames(prepared, plan, root: Path, index: int, cut, *, captions=False):
    if plan["mode"] == "native":
        for k in range(cut.length):
            image = _native_landscape_image(
                plan["native"], cut, k, f"第 {index:02} 镜原生横屏画稿"
            )
            if captions:
                landscape_engine.caption(image, cut, k)
            yield image
        return
    stage = plan["stages"][index]
    for k, portrait in enumerate(
        pictures(
            cut,
            root,
            clean=True,
            journey=prepared["journey"],
            motion=prepared["motions"][index],
        )
    ):
        image = stage.compose(portrait, k)
        if captions:
            landscape_engine.caption(image, cut, k)
        yield image


def _write_landscape_sheet(prepared, plan, root: Path, target: Path):
    thumbs, labels = [], []
    for index, cut in enumerate(prepared["cuts"], 1):
        image = _landscape_still(
            prepared, plan, root, index, cut, captions=True
        )
        preview = image.copy()
        preview.thumbnail((416, 234), Image.Resampling.LANCZOS)
        thumbs.append(preview)
        labels.append(f"{index:02}  {cut.shot['text']}  ·  {cut.shot.get('key', '')}")
    landscape_engine.contact_sheet(
        thumbs,
        labels,
        f"《{prepared['project'].get('title', '科普短片')}》横版分镜",
        target,
        thumb=(416, 234),
        columns=min(3, len(thumbs)),
    )


def _publish_text(project, film: Path):
    copy = project.get("title", film.stem) + "\n\n" + project.get("description", "")
    return copy.strip() + "\n"


def _vertical_sheet(film, prepared, out: Path):
    project, cuts = prepared["project"], prepared["cuts"]
    cols = min(len(cuts), 5)
    sheet = Image.new(
        "RGB", (cols * 275 - 5, ((len(cuts) + cols - 1) // cols) * 485 - 5), "#08151a"
    )
    for i, cut in enumerate(cuts):
        img = next(
            pictures(
                cut,
                film.parent,
                sample=True,
                journey=prepared["journey"],
                motion=prepared["motions"][i + 1],
            )
        )
        sheet.paste(
            img.resize((270, 480), Image.Resampling.LANCZOS),
            (i % cols * 275, i // cols * 485),
        )
    empty = (-len(cuts)) % cols
    if empty:
        center = (cols - empty / 2) * 275
        design.paste(
            sheet,
            lettering.line(
                project.get("title") or film.stem,
                "",
                60,
                empty * 255,
                lettering.GOLD,
            ),
            center,
            sheet.height - 260,
        )
        details = f"{len(cuts)} 镜   /   {cuts[-1].stop / FPS:.1f} 秒"
        design.paste(
            sheet,
            lettering.line(details, "", 31, empty * 247),
            center,
            sheet.height - 175,
        )
    sheet.save(out / "sheet.jpg", quality=92, subsampling=0)


def _encode_movie(path: Path, wav: Path, cuts, frame_sets, *, size=None):
    context = encoder(path, wav) if size is None else encoder(path, wav, size)
    with context as stream:
        for index, cut in enumerate(cuts, 1):
            print(f"shot {index:02}/{len(cuts)}", flush=True)
            for image in frame_sets(index, cut):
                stream.write(image.tobytes())


def _mux_no_music(movie: Path, dry_wav: Path, target: Path):
    target.parent.mkdir(parents=True, exist_ok=True)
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
            str(dry_wav),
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
            str(target),
        ],
        check=True,
    )


def _export_ppt(prepared, root: Path, out: Path, landscape_plan=None):
    from tools import deck

    plan = landscape_plan
    if plan is None and landscape_engine.native_script(
        prepared["project"], root
    ) is not None:
        plan = _prepare_landscape(prepared, root)
    if plan is not None and plan["mode"] == "native":
        source_kind = "native"

        def frame_provider(index, cut):
            return _landscape_still(prepared, plan, root, index, cut)

    else:
        source_kind = "portrait"

        def frame_provider(index, cut):
            return _portrait_still(prepared, root, index, cut)

    brief = deck.load_project_brief(root)
    assets, manifest = deck.export_ppt_assets(
        prepared["cuts"],
        prepared["project"],
        frame_provider,
        out,
        animation_reports=prepared["animation_reports"],
        brief=brief,
        source_kind=source_kind,
    )
    deck.build_lesson_deck(
        prepared["cuts"],
        prepared["project"],
        assets,
        out / "lesson.pptx",
        brief=brief,
    )
    return manifest, out / "lesson.pptx"


def export_ppt_only(film: Path, out: Path):
    """Export only the lesson deck, its clean full-page images, and manifest."""
    out = Path(out)
    prepared = _prepare(film, offline=True)
    out.mkdir(parents=True, exist_ok=True)
    manifest, deck_path = _export_ppt(prepared, film.parent, out)
    print(deck_path)
    return manifest, deck_path


def render(
    film: Path,
    out: Path,
    sheet_only=False,
    pilot=None,
    kit=False,
    landscape=False,
    ppt=False,
    ppt_only=False,
):
    if ppt_only:
        if sheet_only or pilot is not None or kit or landscape or ppt:
            raise ValueError(
                "--ppt-only 独立使用，不能与 --sheet、--pilot、--kit、"
                "--landscape 或 --ppt 同用"
            )
        _, deck_path = export_ppt_only(film, out)
        return deck_path
    if (landscape or ppt) and not kit:
        raise ValueError("--landscape 和 --ppt 是 --kit 的追加交付项，请与 --kit 同用")
    if ppt and (sheet_only or pilot is not None):
        raise ValueError("--sheet 和 --pilot 不生成教学 PPT，请使用完整 --kit --ppt")
    prepared = _prepare(film, pilot)
    project, cuts = prepared["project"], prepared["cuts"]
    out.mkdir(parents=True, exist_ok=True)
    _vertical_sheet(film, prepared, out)
    (out / "captions.srt").write_text(subtitles(cuts), encoding="utf-8")
    (out / "cuts.json").write_text(
        json.dumps(
            _cut_log(cuts, prepared["animation_reports"]),
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    landscape_plan = None
    landscape_out = out / "landscape"
    if kit:
        if prepared["journey"]:
            lettering.cover(prepared["journey"].frame(0), project, out)
        else:
            covers(project, cuts[0], film.parent, out, motion=prepared["motions"][1])
        (out / "publish.txt").write_text(_publish_text(project, film), encoding="utf-8")

        from tools import deck

        deck.export_portrait_storyboard(
            cuts,
            project,
            lambda index, cut: _portrait_still(prepared, film.parent, index, cut),
            out,
            animation_reports=prepared["animation_reports"],
        )

    if kit and landscape:
        landscape_plan = _prepare_landscape(prepared, film.parent)
        landscape_out.mkdir(parents=True, exist_ok=True)
        _write_landscape_sheet(
            prepared, landscape_plan, film.parent, landscape_out / "sheet.jpg"
        )
        (landscape_out / "captions.srt").write_text(
            subtitles(cuts), encoding="utf-8"
        )
        log = _cut_log(cuts, prepared["animation_reports"])
        for entry, index in zip(log, range(1, len(cuts) + 1)):
            entry["landscape_mode"] = landscape_plan["mode"]
            entry["landscape_animation"] = landscape_plan["animation_reports"][index]
            if landscape_plan["fallback_reason"]:
                entry["fallback_reason"] = landscape_plan["fallback_reason"]
        (landscape_out / "cuts.json").write_text(
            json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (landscape_out / "publish.txt").write_text(
            _publish_text(project, film), encoding="utf-8"
        )
        landscape_engine.cover(
            _landscape_still(prepared, landscape_plan, film.parent, 1, cuts[0]),
            project,
            landscape_out / "cover-16x9.jpg",
        )
        from tools import deck

        deck.export_landscape_storyboard(
            cuts,
            project,
            lambda index, cut: _landscape_still(
                prepared, landscape_plan, film.parent, index, cut
            ),
            landscape_out,
            mode=landscape_plan["mode"],
            fallback_reason=landscape_plan["fallback_reason"],
            animation_reports=landscape_plan["animation_reports"],
        )

    if kit and ppt:
        _export_ppt(prepared, film.parent, out, landscape_plan)

    if sheet_only:
        return
    with tempfile.TemporaryDirectory(dir=out) as temp:
        temp = Path(temp)
        wav = temp / "mix.wav"
        soundtrack(cuts, project.get("bpm", 120), wav, style=prepared["style"])
        dry_wav = None
        if kit:
            dry_wav = temp / "dry.wav"
            soundtrack(
                cuts,
                project.get("bpm", 120),
                dry_wav,
                music=False,
                style=prepared["style"],
            )

        movie = temp / "vertical.mp4"
        _encode_movie(
            movie,
            wav,
            cuts,
            lambda index, cut: pictures(
                cut,
                film.parent,
                journey=prepared["journey"],
                motion=prepared["motions"][index],
            ),
        )
        movie.replace(out / "film.mp4")
        if dry_wav is not None:
            _mux_no_music(out / "film.mp4", dry_wav, out / "no-music.mp4")

        if landscape_plan is not None:
            movie = temp / "landscape.mp4"
            _encode_movie(
                movie,
                wav,
                cuts,
                lambda index, cut: _landscape_frames(
                    prepared,
                    landscape_plan,
                    film.parent,
                    index,
                    cut,
                    captions=True,
                ),
                size=landscape_engine.SIZE,
            )
            movie.replace(landscape_out / "film.mp4")
            if dry_wav is not None:
                _mux_no_music(
                    landscape_out / "film.mp4",
                    dry_wav,
                    landscape_out / "no-music.mp4",
                )
    print(out / "film.mp4")


def export_storyboard_bundle(
    film: Path, out: Path, landscape=False, ppt=False, ppt_only=False
):
    """Export clean high-resolution storyboards, plus optional PPT assets."""
    from tools import deck

    if ppt_only:
        if landscape or ppt:
            raise ValueError("--ppt-only 不能与 --landscape 或 --ppt 同用")
        manifest, deck_path = export_ppt_only(film, out)
        return {"presentation_manifest": manifest, "presentation": deck_path}
    prepared = _prepare(film)
    project, cuts = prepared["project"], prepared["cuts"]
    landscape_plan = None
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    portrait = deck.export_portrait_storyboard(
        cuts,
        project,
        lambda index, cut: _portrait_still(prepared, film.parent, index, cut),
        out,
        animation_reports=prepared["animation_reports"],
    )
    result = {"portrait": portrait}
    if landscape:
        plan = _prepare_landscape(prepared, film.parent)
        landscape_plan = plan
        result["landscape"] = deck.export_landscape_storyboard(
            cuts,
            project,
            lambda index, cut: _landscape_still(
                prepared, plan, film.parent, index, cut
            ),
            out / "landscape",
            mode=plan["mode"],
            fallback_reason=plan["fallback_reason"],
            animation_reports=plan["animation_reports"],
        )
    if ppt:
        manifest, deck_path = _export_ppt(
            prepared, film.parent, out, landscape_plan
        )
        result["presentation_manifest"] = manifest
        result["presentation"] = deck_path
    return result


def render_landscape_preview(film: Path, out: Path, pilot=None):
    """Render an optional 16:9 candidate preview without touching narration."""
    prepared = _prepare(film, pilot)
    plan = _prepare_landscape(prepared, film.parent)
    target = Path(out) / "landscape.jpg"
    _write_landscape_sheet(prepared, plan, film.parent, target)
    return target


def preview_ppt_bundle(film: Path, out: Path, pilot=None):
    """Render a pure-image PPT preview from the same clean source frames."""
    from tools import deck

    prepared = _prepare(film, pilot)
    target = Path(out) / "ppt.jpg"
    plan = None
    if landscape_engine.native_script(prepared["project"], film.parent) is not None:
        plan = _prepare_landscape(prepared, film.parent)
    if plan is not None and plan["mode"] == "native":
        frame_provider = lambda index, cut: _landscape_still(
            prepared, plan, film.parent, index, cut
        )
    else:
        frame_provider = lambda index, cut: _portrait_still(
            prepared, film.parent, index, cut
        )
    deck.preview_ppt_sheet(
        prepared["cuts"],
        prepared["project"],
        frame_provider,
        target,
    )
    return target


if __name__ == "__main__":
    cli = argparse.ArgumentParser(
        description="知织科普 · 从分句音频、分镜和本地素材导出科普视频"
    )
    cli.add_argument(
        "film", type=Path, nargs="?", default=design.ROOT / "examples/spring/film.json"
    )
    cli.add_argument("--out", type=Path, help="导出目录，默认为 build/项目目录名")
    cli.add_argument("--sheet", action="store_true", help="只导出拼图、字幕和切点表")
    cli.add_argument("--pilot", type=int, help="在指定秒数之后的第一个分句结尾停下")
    cli.add_argument(
        "--kit",
        action="store_true",
        help="同时生成竖屏封面、发布文案、无配乐版、高清竖版分镜与清单",
    )
    cli.add_argument(
        "--landscape",
        action="store_true",
        help="追加 16:9 横屏成片、封面与高清横版分镜；必须与 --kit 同用",
    )
    cli.add_argument(
        "--ppt",
        action="store_true",
        help="追加以纯图分镜铺满页面的教学 PPT 与高清底图；必须与 --kit 同用",
    )
    cli.add_argument(
        "--ppt-only",
        action="store_true",
        help="只导出教学 PPT、高清底图与清单；不渲染任何视频，也不需要 FFmpeg",
    )
    args = cli.parse_args()
    if args.pilot is not None and args.pilot < 1:
        cli.error("--pilot 需要正整数秒")
    if args.ppt_only and (
        args.sheet or args.pilot is not None or args.kit or args.landscape or args.ppt
    ):
        cli.error(
            "--ppt-only 独立使用，不能与 --sheet、--pilot、--kit、"
            "--landscape 或 --ppt 同用"
        )
    elif (args.landscape or args.ppt) and not args.kit:
        cli.error("--landscape 和 --ppt 是 --kit 的追加交付项，请与 --kit 同用")
    if not args.ppt_only and not shutil.which("ffmpeg"):
        cli.error("找不到 ffmpeg，请安装后加入 PATH")
    try:
        folder = args.film.resolve().parent.name + ("-pilot" if args.pilot else "")
        render(
            args.film,
            args.out or Path("build") / folder,
            sheet_only=args.sheet,
            pilot=args.pilot,
            kit=args.kit,
            landscape=args.landscape,
            ppt=args.ppt,
            ppt_only=args.ppt_only,
        )
    except (OSError, TypeError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        cli.error(str(exc))
