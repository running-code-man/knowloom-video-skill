"""High-resolution storyboards and an editable 16:9 PowerPoint lesson deck.

The vertical video remains the editorial master.  This module never calls TTS
and never embeds audio in the presentation.  Storyboard PNGs are generated from
clean final-state frames, then resampled at 2x with the source and output sizes
recorded explicitly in the manifest.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine import design, landscape
from engine.timeline import FPS

STORYBOARD_SCHEMA = "knowloom-video-skill/storyboard/v1"
PORTRAIT_SOURCE = (1080, 1920)
LANDSCAPE_SOURCE = (1920, 1080)
HIGH_RES_SCALE = 2
PPT_SLIDE_SIZE = (3840, 2160)


def _digest(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def _load_manifest(path: Path, *, title: str, shot_count: int):
    if path.is_file():
        current = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(current, dict) and current.get("schema") == STORYBOARD_SCHEMA:
            return current
    return {
        "schema": STORYBOARD_SCHEMA,
        "title": title,
        "shot_count": shot_count,
    }


def _scale_image(image: Image.Image, target, label: str):
    if image.size != target:
        raise ValueError(
            f"{label} 的源画面应为 {target[0]}x{target[1]}，实际为 {image.width}x{image.height}"
        )
    return image.convert("RGB").resize(
        (target[0] * HIGH_RES_SCALE, target[1] * HIGH_RES_SCALE),
        Image.Resampling.LANCZOS,
    )


def _small_preview(image: Image.Image, size):
    preview = image.convert("RGB").copy()
    preview.thumbnail(size, Image.Resampling.LANCZOS)
    return preview


def _write_png(image: Image.Image, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG", compress_level=6)


def _timeline_fields(cut, index: int):
    return {
        "shot": index,
        "start_frame": cut.start,
        "end_frame_exclusive": cut.stop,
        "key_frame": cut.start + cut.accent,
        "speech_s": round(len(cut.voice) / 48000, 3),
        "text": cut.shot["text"],
        "key": cut.shot.get("key", ""),
        "say": cut.shot.get("say", ""),
    }


def export_portrait_storyboard(
    cuts,
    project: dict,
    frame_provider,
    output: Path,
    animation_reports=None,
):
    """Write 2160x3840 clean vertical storyboard PNGs and a v1 manifest."""
    output = Path(output)
    root = output / "storyboard"
    images_dir = root / "9x16"
    images = []
    thumbs = []
    labels = []
    for index, cut in enumerate(cuts, 1):
        source = frame_provider(index, cut)
        if not isinstance(source, Image.Image):
            raise TypeError(f"第 {index:02} 镜的高清分镜源帧需要是 Pillow 图像")
        hd = _scale_image(source, PORTRAIT_SOURCE, f"第 {index:02} 镜竖版分镜")
        target = images_dir / f"{index:02}.png"
        _write_png(hd, target)
        entry = _timeline_fields(cut, index)
        entry.update(
            {
                "file": target.relative_to(root).as_posix(),
                "source_size": list(PORTRAIT_SOURCE),
                "output_size": list(hd.size),
                "scale": HIGH_RES_SCALE,
                "method": "lanczos-upscale-from-clean-final-frame",
                "upscaled": True,
                "sha256": _digest(target),
            }
        )
        if animation_reports and index in animation_reports:
            entry["animation"] = animation_reports[index]
        images.append(entry)
        thumbs.append(_small_preview(source, (270, 480)))
        labels.append(f"{index:02}  {cut.shot['text']}  ·  {cut.shot.get('key', '')}")

    contact = root / "contact-sheet.jpg"
    landscape.contact_sheet(
        thumbs,
        labels,
        f"《{project.get('title', '科普短片')}》竖版高清分镜",
        contact,
        thumb=(270, 480),
        columns=min(5, len(thumbs)),
    )
    manifest_path = root / "manifest.json"
    manifest = _load_manifest(
        manifest_path, title=project.get("title", ""), shot_count=len(cuts)
    )
    manifest.update(
        {
            "title": project.get("title", ""),
            "shot_count": len(cuts),
            "bpm": project.get("bpm", 120),
            "portrait": {
                "directory": "9x16",
                "contact_sheet": "contact-sheet.jpg",
                "source_size": list(PORTRAIT_SOURCE),
                "output_size": [
                    PORTRAIT_SOURCE[0] * HIGH_RES_SCALE,
                    PORTRAIT_SOURCE[1] * HIGH_RES_SCALE,
                ],
                "scale": HIGH_RES_SCALE,
                "upscaled": True,
                "note": "从 1080×1920 无字幕稳定帧以 Lanczos 放大 2 倍，清单保留源尺寸与倍率。",
                "images": images,
            },
        }
    )
    _write_json(manifest_path, manifest)
    return manifest_path


def export_landscape_storyboard(
    cuts,
    project: dict,
    frame_provider,
    output: Path,
    *,
    mode: str,
    fallback_reason: str = "",
    animation_reports=None,
):
    """Write 3840x2160 clean landscape storyboard PNGs."""
    if mode not in ("native", "stage"):
        raise ValueError("横屏分镜 mode 只能是 native 或 stage")
    output = Path(output)
    root = output / "storyboard"
    images_dir = root / "16x9"
    images = []
    thumbs = []
    labels = []
    for index, cut in enumerate(cuts, 1):
        source = frame_provider(index, cut)
        if not isinstance(source, Image.Image):
            raise TypeError(f"第 {index:02} 镜的横屏分镜源帧需要是 Pillow 图像")
        hd = _scale_image(source, LANDSCAPE_SOURCE, f"第 {index:02} 镜横版分镜")
        target = images_dir / f"{index:02}.png"
        _write_png(hd, target)
        entry = _timeline_fields(cut, index)
        entry.update(
            {
                "file": target.relative_to(root).as_posix(),
                "source_size": list(LANDSCAPE_SOURCE),
                "output_size": list(hd.size),
                "scale": HIGH_RES_SCALE,
                "method": "lanczos-upscale-from-clean-final-frame",
                "upscaled": True,
                "landscape_mode": mode,
                "sha256": _digest(target),
            }
        )
        if animation_reports and index in animation_reports:
            entry["animation"] = animation_reports[index]
        images.append(entry)
        thumbs.append(_small_preview(source, (416, 234)))
        labels.append(
            f"{index:02}  {cut.shot['text']}  ·  "
            f"{'原生横屏' if mode == 'native' else '固定教学舞台'}"
        )

    contact = root / "contact-sheet.jpg"
    landscape.contact_sheet(
        thumbs,
        labels,
        f"《{project.get('title', '科普短片')}》横版高清分镜",
        contact,
        thumb=(416, 234),
        columns=min(3, len(thumbs)),
    )
    manifest_path = root / "manifest.json"
    manifest = _load_manifest(
        manifest_path, title=project.get("title", ""), shot_count=len(cuts)
    )
    landscape_entry = {
        "directory": "16x9",
        "contact_sheet": "contact-sheet.jpg",
        "source_size": list(LANDSCAPE_SOURCE),
        "output_size": [
            LANDSCAPE_SOURCE[0] * HIGH_RES_SCALE,
            LANDSCAPE_SOURCE[1] * HIGH_RES_SCALE,
        ],
        "scale": HIGH_RES_SCALE,
        "upscaled": True,
        "mode": mode,
        "note": (
            "由项目原生横屏画稿绘制的 1920×1080 无字幕稳定帧放大 2 倍。"
            if mode == "native"
            else "由完整竖版固定舞台合成的 1920×1080 无字幕稳定帧放大 2 倍；"
            "不裁切、不拉长竖版画面。"
        ),
        "images": images,
    }
    if fallback_reason:
        landscape_entry["fallback_reason"] = fallback_reason
    manifest.update(
        {
            "title": project.get("title", ""),
            "shot_count": len(cuts),
            "bpm": project.get("bpm", 120),
            "landscape": landscape_entry,
        }
    )
    _write_json(manifest_path, manifest)
    return manifest_path


def _draw_mock_text(
    image: Image.Image,
    value: str,
    x: int,
    y: int,
    size: int,
    fill,
    max_width: int,
    *,
    serif=False,
):
    landscape._paste_text(
        image,
        value,
        x,
        y,
        size,
        fill,
        max_width,
        serif=serif,
    )


def ppt_slide_base(portrait: Image.Image, project: dict, cut, index: int, total: int):
    """Return one 3840x2160 image-only PowerPoint background and its palette."""
    return landscape.slide_base(portrait, project, cut, index, total)


def _mock_ppt_slide(portrait, project, cut, index, total, *, cover=False):
    base, theme = ppt_slide_base(portrait, project, cut, index, total)
    dark = theme["mode"] == "dark"
    if cover:
        _draw_mock_text(
            base,
            "知识普及课件 · 16:9",
            2470,
            496,
            44,
            theme["muted"],
            2020,
        )
        _draw_mock_text(
            base,
            project.get("title", ""),
            2470,
            900,
            112,
            theme["primary"],
            2020,
            serif=True,
        )
        _draw_mock_text(
            base,
            project.get("cover_line") or project.get("description", ""),
            2470,
            1330,
            54,
            theme["secondary"],
            1960,
        )
    else:
        _draw_mock_text(
            base,
            f"第 {index:02} 镜  ·  {cut.start / FPS:06.2f} s",
            2470,
            478,
            44,
            theme["muted"],
            1760,
        )
        _draw_mock_text(
            base,
            cut.shot["text"],
            2470,
            930,
            140,
            theme["secondary"] if dark else theme["primary"],
            1960,
            serif=True,
        )
        pen = ImageDraw.Draw(base)
        pen.rounded_rectangle(
            (1470, 1628, 2292, 1772),
            radius=30,
            fill=theme["accent"],
        )
        _draw_mock_text(
            base,
            f"关键词 · {cut.shot.get('key', '')}",
            1880,
            1700,
            44,
            "#fff7e6",
            760,
        )
        _draw_mock_text(
            base,
            f"{index:02} / {total:02}",
            3310,
            1700,
            44,
            theme["muted"],
            520,
        )
    return base, theme


def preview_ppt_sheet(cuts, project: dict, frame_provider, target: Path):
    """Render a fast visual contact sheet of the PPT layout for style trials."""
    thumbs = []
    labels = []
    source0 = frame_provider(1, cuts[0])
    cover, _ = _mock_ppt_slide(source0, project, cuts[0], 0, len(cuts), cover=True)
    cover_preview = _small_preview(cover, (640, 360))
    thumbs.append(cover_preview)
    labels.append("封面")
    for index, cut in enumerate(cuts, 1):
        source = frame_provider(index, cut)
        mock, _ = _mock_ppt_slide(source, project, cut, index, len(cuts))
        thumbs.append(_small_preview(mock, (640, 360)))
        labels.append(f"{index:02}  {cut.shot['text']}")
    landscape.contact_sheet(
        thumbs,
        labels,
        f"《{project.get('title', '科普短片')}》PPT 教学底图预览",
        target,
        thumb=(416, 234),
        columns=2,
    )
    return target


def export_ppt_assets(
    cuts,
    project: dict,
    frame_provider,
    output: Path,
    animation_reports=None,
):
    """Write image-only 3840x2160 slide backgrounds and update the manifest."""
    output = Path(output)
    root = output / "storyboard"
    images_dir = root / "slides-16x9"
    assets = []
    thumbs = []
    labels = []

    source0 = frame_provider(1, cuts[0])
    cover, cover_theme = ppt_slide_base(source0, project, cuts[0], 0, len(cuts))
    cover_path = images_dir / "00-cover.png"
    _write_png(cover, cover_path)
    assets.append(
        {
            "kind": "cover",
            "slide": 0,
            "file": cover_path,
            "theme": cover_theme,
            "text": project.get("title", ""),
        }
    )
    thumbs.append(_small_preview(cover, (640, 360)))
    labels.append("封面")

    manifest_images = []
    for index, cut in enumerate(cuts, 1):
        source = frame_provider(index, cut)
        slide_base, theme = ppt_slide_base(
            source, project, cut, index, len(cuts)
        )
        path = images_dir / f"{index:02}.png"
        _write_png(slide_base, path)
        assets.append(
            {
                "kind": "shot",
                "slide": index,
                "file": path,
                "theme": theme,
                "cut": cut,
            }
        )
        entry = _timeline_fields(cut, index)
        entry.update(
            {
                "file": path.relative_to(root).as_posix(),
                "source_size": list(PORTRAIT_SOURCE),
                "output_size": list(PPT_SLIDE_SIZE),
                "method": "complete-portrait-plus-empty-editable-panel",
                "sha256": _digest(path),
                "editable_text": [cut.shot["text"], cut.shot.get("key", "")],
            }
        )
        if animation_reports and index in animation_reports:
            entry["animation"] = animation_reports[index]
        manifest_images.append(entry)
        thumbs.append(_small_preview(slide_base, (640, 360)))
        labels.append(f"{index:02}  {cut.shot['text']}")

    contact = root / "slides-contact-sheet.jpg"
    landscape.contact_sheet(
        thumbs,
        labels,
        f"《{project.get('title', '科普短片')}》PPT 教学底图",
        contact,
        thumb=(416, 234),
        columns=2,
    )
    manifest_path = root / "manifest.json"
    manifest = _load_manifest(
        manifest_path, title=project.get("title", ""), shot_count=len(cuts)
    )
    manifest.update(
        {
            "title": project.get("title", ""),
            "shot_count": len(cuts),
            "bpm": project.get("bpm", 120),
            "presentation": {
                "directory": "slides-16x9",
                "contact_sheet": "slides-contact-sheet.jpg",
                "output_size": list(PPT_SLIDE_SIZE),
                "page_count": len(cuts) + 1,
                "note": (
                    "每页左侧为完整无字幕竖版稳定帧，右侧留空供 PowerPoint "
                    "原生可编辑文本框使用；演示文稿不嵌入音频，不自动播放。"
                ),
                "images": manifest_images,
            },
        }
    )
    _write_json(manifest_path, manifest)
    return assets, manifest_path


def _rgb(value: str):
    value = value.lstrip("#")
    return tuple(int(value[index : index + 2], 16) for index in (0, 2, 4))


def _set_run_font(run, size, *, bold=False, color="#172124"):
    from pptx.dml.color import RGBColor
    from pptx.util import Pt

    run.font.name = "Microsoft YaHei"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(*_rgb(color))


def _add_textbox(
    slide,
    text,
    left,
    top,
    width,
    height,
    size,
    color,
    *,
    bold=False,
    align=None,
):
    from pptx.util import Inches, Pt

    shape = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    frame = shape.text_frame
    frame.clear()
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    if align is not None:
        paragraph.alignment = align
    run = paragraph.add_run()
    run.text = text
    _set_run_font(run, size, bold=bold, color=color)
    return shape


def _add_highlight_text(
    slide,
    text,
    key,
    left,
    top,
    width,
    height,
    size,
    main_color,
    key_color,
):
    from pptx.util import Inches

    shape = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    frame = shape.text_frame
    frame.clear()
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    before, separator, after = text.partition(key) if key else (text, "", "")
    parts = (
        [(before, False), (separator, True), (after, False)]
        if key
        else [(text, False)]
    )
    for value, emphasized in parts:
        if not value:
            continue
        run = paragraph.add_run()
        run.text = value
        _set_run_font(
            run,
            size,
            bold=emphasized,
            color=key_color if emphasized else main_color,
        )
    return shape


def _style_notes(slide, text):
    frame = slide.notes_slide.notes_text_frame
    frame.text = text


def _add_background(slide, path: Path, width: float, height: float):
    from pptx.util import Inches

    slide.shapes.add_picture(
        str(path), Inches(0), Inches(0), width=Inches(width), height=Inches(height)
    )


def build_presentation(cuts, project: dict, assets, deck_path: Path):
    """Build a standard 16:9 deck with native editable text and speaker notes."""
    try:
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.enum.text import PP_ALIGN
        from pptx.util import Inches, Pt
    except ImportError as exc:
        raise RuntimeError(
            "生成教学 PPT 需要 python-pptx；请运行 "
            "python -m pip install -r requirements.txt"
        ) from exc

    deck_path = Path(deck_path)
    deck_path.parent.mkdir(parents=True, exist_ok=True)
    presentation = Presentation()
    slide_w, slide_h = 13.333333, 7.5
    presentation.slide_width = Inches(slide_w)
    presentation.slide_height = Inches(slide_h)
    blank = presentation.slide_layouts[6]
    presentation.core_properties.title = project.get("title", "")
    presentation.core_properties.subject = project.get("description", "")
    presentation.core_properties.author = "Knowloom Video Skill"
    presentation.core_properties.comments = (
        "16:9 editable lesson deck generated from the same film.json timeline. "
        "No audio media is embedded and slides do not auto-advance."
    )

    for asset in assets:
        slide = presentation.slides.add_slide(blank)
        _add_background(slide, asset["file"], slide_w, slide_h)
        theme = asset["theme"]
        dark = theme["mode"] == "dark"
        main_color = theme["secondary"] if dark else theme["primary"]
        key_color = theme["primary"] if dark else theme["accent"]
        muted = theme["muted"]
        if asset["kind"] == "cover":
            _add_textbox(
                slide,
                "知识普及课件 · 16:9",
                5.1,
                1.55,
                7.2,
                0.5,
                18,
                muted,
            )
            title = project.get("title", "")
            _add_textbox(
                slide,
                title,
                5.1,
                2.25,
                7.2,
                1.45,
                34 if len(title) <= 12 else 28,
                theme["primary"],
                bold=True,
            )
            line = project.get("cover_line") or project.get("description", "")
            _add_textbox(
                slide,
                line,
                5.1,
                4.05,
                7.15,
                1.55,
                17,
                theme["secondary"],
            )
            _style_notes(
                slide,
                (
                    f"课件封面｜{title}\n"
                    f"副标题：{line}\n"
                    f"配套镜头数：{len(cuts)}\n"
                    "画面来自同一份 film.json 的无字幕竖版稳定帧；"
                    "本演示文稿不嵌入音频，也不自动播放。"
                ),
            )
            continue

        cut = asset["cut"]
        index = asset["slide"]
        secs = cut.start / FPS
        minutes, seconds = divmod(secs, 60)
        _add_textbox(
            slide,
            f"第 {index:02} 镜  ·  {int(minutes):02}:{seconds:05.2f}",
            5.1,
            1.55,
            7.2,
            0.5,
            17,
            muted,
        )
        _add_highlight_text(
            slide,
            cut.shot["text"],
            cut.shot.get("key", ""),
            5.1,
            2.4,
            7.05,
            1.75,
            36 if len(cut.shot["text"]) <= 10 else 30,
            main_color,
            key_color,
        )
        chip = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(5.1),
            Inches(5.65),
            Inches(2.85),
            Inches(0.5),
        )
        chip.fill.solid()
        chip.fill.fore_color.rgb = __import__(
            "pptx.dml.color", fromlist=["RGBColor"]
        ).RGBColor(*_rgb(theme["accent"]))
        chip.line.fill.background()
        chip.text_frame.clear()
        chip.text_frame.margin_left = Inches(0.18)
        chip.text_frame.margin_right = Inches(0.12)
        chip.text_frame.margin_top = 0
        chip.text_frame.margin_bottom = 0
        run = chip.text_frame.paragraphs[0].add_run()
        run.text = f"关键词 · {cut.shot.get('key', '')}"
        _set_run_font(run, 15, bold=True, color="#fff7e6")
        _add_textbox(
            slide,
            f"{index:02} / {len(cuts):02}",
            10.85,
            5.73,
            1.3,
            0.34,
            12,
            muted,
            align=PP_ALIGN.RIGHT,
        )
        position = "开场" if index == 1 else ("收束" if index == len(cuts) else "讲解")
        _style_notes(
            slide,
            (
                f"第 {index:02} 镜｜建议位置：{position}\n"
                f"建议讲述时间：{cut.start / FPS:.2f}–{cut.stop / FPS:.2f} 秒"
                f"（{cut.length / FPS:.2f} 秒）\n"
                f"关键词：{cut.shot.get('key', '')}\n\n"
                f"完整旁白：{cut.shot.get('say', '')}\n\n"
                "PPT 使用说明：右侧标题与原句为 PowerPoint 原生可编辑文本框；"
                "左侧插画与装饰底板属于图片。"
            ),
        )

    presentation.save(str(deck_path))
    return deck_path


def build_lesson_deck(cuts, project: dict, assets, deck_path: Path):
    return build_presentation(cuts, project, assets, deck_path)


def main():
    parser = argparse.ArgumentParser(
        description="从 film.json 生成高清分镜与可编辑 16:9 教学 PPT（不重新配音）"
    )
    parser.add_argument("film", type=Path, help="已有 film.json，对应 WAV 必须齐全")
    parser.add_argument("--out", type=Path, help="输出目录，默认 build/<项目名>")
    parser.add_argument("--landscape", action="store_true", help="追加横版高清分镜")
    parser.add_argument("--ppt", action="store_true", help="生成 PPT 底图和 lesson.pptx")
    args = parser.parse_args()
    try:
        from snapcut import export_storyboard_bundle

        output = args.out or Path("build") / args.film.resolve().parent.name
        export_storyboard_bundle(
            args.film,
            output,
            landscape=args.landscape,
            ppt=args.ppt,
        )
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
