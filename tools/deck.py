"""High-resolution storyboards and a pure-image PowerPoint lesson deck.

The vertical video remains the editorial master.  This module never calls TTS
and never embeds audio in the presentation.  Storyboard PNGs and PPT pages are
generated from clean final-state frames, with source and output sizes recorded
explicitly in the manifest.  A deck uses native 16:9 art when available;
otherwise it keeps the complete 9:16 composition on a matching portrait page.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine import landscape
from engine.timeline import FPS

STORYBOARD_SCHEMA = "knowloom-video-skill/storyboard/v1"
PORTRAIT_SOURCE = (1080, 1920)
LANDSCAPE_SOURCE = (1920, 1080)
HIGH_RES_SCALE = 2
NATIVE_SLIDE_SIZE = (3840, 2160)
NATIVE_SLIDE_INCHES = (13.333333, 7.5)
PORTRAIT_SLIDE_SIZE = (2160, 3840)
PORTRAIT_SLIDE_INCHES = (7.5, 13.333333)

_CJK_RUN = re.compile(r"[\u3400-\u9fff]+")
_WORD_RUN = re.compile(r"[a-zA-Z0-9]+")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_GENERIC_BIGRAMS = {
    "一个",
    "一些",
    "可以",
    "不能",
    "不是",
    "这个",
    "这些",
    "已经",
    "进行",
    "如果",
    "因为",
    "所以",
    "以及",
    "就是",
    "需要",
    "孩子",
    "我们",
    "他们",
    "通过",
    "观察",
    "说明",
    "表示",
}
# Function characters frequently sit between two content words.  Bigrams
# such as "把电" (from 把/电阻) or "或让" are not vocabulary and would
# otherwise look deceptively rare to the relevance ranker.
_FUNCTION_CHARS = frozenset("的了和与或及把被在是也而让给对从到为以于其这那一个们")


def _digest(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def load_project_brief(root: Path):
    """Load optional production brief used to enrich teacher-facing PPT notes."""
    path = Path(root) / "brief.json"
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path} 顶层需要是 JSON 对象")
    return payload


def _note_list(value):
    if isinstance(value, str):
        values = [value]
    elif isinstance(value, (list, tuple)):
        values = [item for item in value if isinstance(item, str)]
    else:
        return []
    result = []
    for item in values:
        cleaned = item.strip()
        if cleaned and cleaned not in result:
            result.append(cleaned)
    return result


def _editorial_lists(brief):
    editorial = brief.get("editorial", {}) if isinstance(brief, dict) else {}
    if not isinstance(editorial, dict):
        return {}
    keys = (
        "must_cover",
        "accuracy_rules",
        "misconceptions",
        "examples",
        "safety",
        "local_teaching_actions",
        "sources",
    )
    return {key: _note_list(editorial.get(key)) for key in keys}


def _note_tokens(text):
    # Citation URLs often contain generic slugs such as "circuit" or
    # "resistance"; matching those would make a source look relevant to an
    # unrelated slide.  Only the citation's prose/title takes part in ranking.
    normalized = _URL.sub(" ", str(text or "")).casefold()
    tokens = set()
    for run in _CJK_RUN.findall(normalized):
        if len(run) == 1 and run not in _FUNCTION_CHARS:
            tokens.add("c:" + run)
        for index in range(len(run) - 1):
            bigram = run[index : index + 2]
            if (
                bigram not in _GENERIC_BIGRAMS
                and bigram[0] not in _FUNCTION_CHARS
                and bigram[1] not in _FUNCTION_CHARS
            ):
                tokens.add("c:" + bigram)
    for word in _WORD_RUN.findall(normalized):
        if len(word) >= 2 or word.isdigit():
            tokens.add("w:" + word)
    return tokens


def _token_weights(lists):
    documents = [item for values in lists.values() for item in values]
    frequency = {}
    for item in documents:
        for token in _note_tokens(item):
            frequency[token] = frequency.get(token, 0) + 1
    total = max(1, len(documents))
    return {
        token: math.log((total + 1) / (count + 0.5)) + 0.35
        for token, count in frequency.items()
    }


def _shot_field_weights(cut, project, brief=None):
    """Weight words from the current shot far above course-wide context.

    The lesson objective is intentionally weak: without that separation every
    slide pulls the same few course-level facts and teacher notes turn into
    repeated boilerplate.  Field weights also let a key phrase outrank a word
    that merely appears somewhere in the spoken narration.
    """
    shot = cut.shot
    brief = brief if isinstance(brief, dict) else {}
    editorial = brief.get("editorial", {})
    objective = (
        editorial.get("objective", "")
        if isinstance(editorial, dict)
        else ""
    )
    core_fields = (
        (shot.get("key", ""), 3.0),
        (shot.get("text", ""), 2.0),
        (shot.get("headline", ""), 1.6),
        (str(shot.get("scene", "")).replace("_", " "), 1.0),
    )
    fields = core_fields + (
        (shot.get("say", ""), 0.6),
        (
            " ".join(
                str(value)
                for value in (
                    project.get("title", ""),
                    project.get("topic", ""),
                    brief.get("title", ""),
                    brief.get("topic", ""),
                    objective,
                )
                if value
            ),
            0.12,
        ),
    )
    weights = {}
    core_tokens = set()
    for value, factor in fields:
        for token in _note_tokens(value):
            weights[token] = max(weights.get(token, 0.0), factor)
            if factor >= 1.0:
                core_tokens.add(token)
    return weights, core_tokens


def _rank_relevant(
    items,
    query_weights,
    key,
    corpus_weights,
    limit,
    *,
    core_tokens=None,
    min_core_matches=1,
):
    """Return only items that are genuinely relevant to the current slide."""
    key_text = str(key or "").casefold().strip()
    ranked = []
    for order, item in enumerate(items):
        item_tokens = _note_tokens(item)
        if core_tokens is not None:
            if len(item_tokens & core_tokens) < min_core_matches:
                continue
        overlap = set(query_weights) & item_tokens
        score = sum(
            query_weights[token] * corpus_weights.get(token, 1.0)
            for token in overlap
        )
        key_bonus = 8.0 if len(key_text) >= 2 and key_text in item.casefold() else 0.0
        score += key_bonus
        if score > 0:
            ranked.append((-score, order, item, key_bonus))
    if not ranked:
        return []
    ranked.sort()
    best = -ranked[0][0]
    # Rare domain terms carry high corpus weights, while ubiquitous course
    # words such as "电阻" stay low.  The floor keeps a single incidental
    # shared word from filling a section, and the ratio stops weak runners-up
    # from appearing only because a section asks for more entries.
    minimum = 4.0
    runner_up_floor = max(minimum, best * 0.36)
    selected = []
    for index, (negative, _order, item, key_bonus) in enumerate(ranked):
        score = -negative
        if score < minimum and not key_bonus:
            continue
        if index > 0 and score < runner_up_floor:
            continue
        selected.append(item)
        if len(selected) >= limit:
            break
    return selected


def _custom_teacher_notes(cut, index, project, brief):
    notes = []
    for value in _note_list(cut.shot.get("teacher_notes")):
        if value not in notes:
            notes.append(value)
    for container in (brief, project):
        if not isinstance(container, dict):
            continue
        mapping = container.get("teacher_notes")
        if not isinstance(mapping, dict):
            continue
        value = mapping.get(str(index), mapping.get(f"{index:02}"))
        for item in _note_list(value):
            if item not in notes:
                notes.append(item)
    return notes


def _section(title, items):
    if not items:
        return []
    return [f"{title}："] + [f"- {item}" for item in items] + [""]


def _shot_teacher_notes(cut, index, total, project, brief):
    shot = cut.shot
    secs = cut.start / FPS
    minutes, seconds = divmod(secs, 60)
    position = "开场" if index == 1 else ("收束" if index == total else "讲解")
    lines = [
        f"第 {index:02} 镜｜建议位置：{position}",
        f"建议讲述时间：{cut.start / FPS:.2f}–{cut.stop / FPS:.2f} 秒"
        f"（{cut.length / FPS:.2f} 秒）",
        f"时间码：{int(minutes):02}:{seconds:05.2f}",
        f"关键词：{shot.get('key', '')}",
        "",
        f"完整旁白：{shot.get('say', '')}",
        "",
    ]

    lists = _editorial_lists(brief)
    weights = _token_weights(lists)
    query_weights, core_tokens = _shot_field_weights(cut, project, brief)
    key = shot.get("key", "")
    sections = (
        ("本页相关拓展知识", "must_cover", 2, 1),
        ("准确表述提醒", "accuracy_rules", 1, 1),
        ("易错点与纠正", "misconceptions", 1, 1),
        ("生活联系", "examples", 1, 1),
        ("课堂安全", "safety", 1, 1),
        ("画面讲解提示", "local_teaching_actions", 1, 2),
        ("延伸查证", "sources", 1, 1),
    )
    added = False
    for heading, field, limit, min_core in sections:
        selected = _rank_relevant(
            lists[field],
            query_weights,
            key,
            weights,
            limit,
            core_tokens=core_tokens,
            min_core_matches=min_core,
        )
        if selected:
            lines += _section(heading, selected)
            added = True

    editorial = brief.get("editorial", {}) if isinstance(brief, dict) else {}
    if not added and isinstance(editorial, dict):
        objective = str(editorial.get("objective", "")).strip()
        if objective:
            lines += _section("本课目标", [objective])

    custom = _custom_teacher_notes(cut, index, project, brief)
    lines += _section("补充教师备注", custom)
    lines += [
        "使用说明：页面仅包含一张无字幕高清分镜截图并铺满整页；"
        "不叠加标题、关键词、页码、渐变或其他图形。"
        "完整旁白、关键词和拓展资料仅保存在本页演讲者备注中。",
    ]
    return "\n".join(lines).strip()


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


def preview_ppt_sheet(cuts, project: dict, frame_provider, target: Path):
    """Render a contact sheet containing only the actual PPT page images."""
    thumbs = []
    labels = []
    for index, cut in enumerate(cuts, 1):
        source = frame_provider(index, cut)
        if not isinstance(source, Image.Image):
            raise TypeError(f"第 {index:02} 镜的 PPT 预览源帧需要是 Pillow 图像")
        native = source.size == LANDSCAPE_SOURCE
        thumb = (416, 234) if native else (270, 480)
        thumbs.append(_small_preview(source, thumb))
        labels.append(f"{index:02}  {cut.shot['text']}")
    native = thumbs[0].width >= thumbs[0].height
    landscape.contact_sheet(
        thumbs,
        labels,
        f"《{project.get('title', '科普短片')}》PPT 纯图片分镜预览",
        target,
        thumb=(416, 234) if native else (270, 480),
        columns=min(3 if native else 5, len(thumbs)),
    )
    return target


def export_ppt_assets(
    cuts,
    project: dict,
    frame_provider,
    output: Path,
    animation_reports=None,
    *,
    brief=None,
    source_kind="portrait",
):
    """Write one clean full-page image per shot and update the manifest.

    Native 1920x1080 artwork produces a 16:9 deck.  Without native artwork,
    the complete 1080x1920 frame is preserved on a matching 9:16 page.  Pages
    contain no captions, titles, keywords, page numbers, gradients, or shapes.
    """
    if source_kind not in ("native", "portrait"):
        raise ValueError("PPT source_kind 只能是 native 或 portrait")
    output = Path(output)
    root = output / "storyboard"
    native = source_kind == "native"
    expected_source = LANDSCAPE_SOURCE if native else PORTRAIT_SOURCE
    page_size = NATIVE_SLIDE_SIZE if native else PORTRAIT_SLIDE_SIZE
    page_inches = NATIVE_SLIDE_INCHES if native else PORTRAIT_SLIDE_INCHES
    directory = "slides-16x9" if native else "slides-9x16"
    images_dir = root / directory
    method = (
        "full-bleed-native-landscape"
        if native
        else "full-bleed-clean-portrait"
    )
    source_mode = "native-landscape" if native else "clean-portrait-full-frame"
    ratio = "16:9" if native else "9:16"
    thumb = (416, 234) if native else (270, 480)

    # These paths are tool-generated.  Clear stale page PNGs so an old cover
    # or a previous page ratio cannot survive a later export into the same
    # build directory.
    for folder_name in ("slides-16x9", "slides-9x16"):
        generated_dir = root / folder_name
        if generated_dir.is_dir():
            for stale in generated_dir.glob("*.png"):
                stale.unlink()

    assets = []
    thumbs = []
    labels = []
    manifest_images = []
    for index, cut in enumerate(cuts, 1):
        source = frame_provider(index, cut)
        if not isinstance(source, Image.Image):
            raise TypeError(f"第 {index:02} 镜的 PPT 底图源帧需要是 Pillow 图像")
        if source.size != expected_source:
            raise ValueError(
                f"第 {index:02} 镜的 PPT 底图源帧应为 {expected_source[0]}x"
                f"{expected_source[1]}，实际为 {source.width}x{source.height}"
            )
        page = _scale_image(source, expected_source, f"第 {index:02} 镜 PPT 分镜")
        path = images_dir / f"{index:02}.png"
        _write_png(page, path)
        assets.append(
            {
                "kind": "shot",
                "slide": index,
                "file": path,
                "cut": cut,
                "source_size": list(source.size),
                "slide_size": list(page.size),
                "slide_inches": list(page_inches),
                "method": method,
            }
        )
        entry = _timeline_fields(cut, index)
        entry.update(
            {
                "file": path.relative_to(root).as_posix(),
                "source_size": list(source.size),
                "output_size": list(page.size),
                "scale": HIGH_RES_SCALE,
                "method": method,
                "upscaled": True,
                "clean_frame": True,
                "subtitles_included": False,
                "sha256": _digest(path),
            }
        )
        if animation_reports and index in animation_reports:
            entry["animation"] = animation_reports[index]
        manifest_images.append(entry)
        thumbs.append(_small_preview(source, thumb))
        labels.append(f"{index:02}  {cut.shot['text']}")

    contact = root / "slides-contact-sheet.jpg"
    landscape.contact_sheet(
        thumbs,
        labels,
        f"《{project.get('title', '科普短片')}》PPT 纯图片分镜",
        contact,
        thumb=thumb,
        columns=min(3 if native else 5, len(thumbs)),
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
                "directory": directory,
                "contact_sheet": "slides-contact-sheet.jpg",
                "source_kind": source_kind,
                "source_size": list(expected_source),
                "source_mode": source_mode,
                "output_size": list(page_size),
                "slide_inches": list(page_inches),
                "page_ratio": ratio,
                "page_count": len(cuts),
                "full_bleed": True,
                "image_only": True,
                "overlay_elements": [],
                "subtitles_included": False,
                "upscaled": True,
                "note": (
                    (
                        "每页仅由一张 1920×1080 无字幕稳定帧经 Lanczos "
                        "放大 2 倍至 3840×2160，并精确铺满 16:9 页面。"
                        "页面不含标题、关键词、页码、渐变或其他图形。"
                    )
                    if native
                    else
                    (
                        "每页仅由一张 1080×1920 无字幕稳定帧经 Lanczos "
                        "放大 2 倍至 2160×3840，并精确铺满 9:16 页面。"
                        "不横裁、不拉伸，保留完整构图；页面不含标题、"
                        "关键词、页码、渐变或其他图形。清单明确标注 "
                        "upscaled: true，不把插值放大描述成原生 4K。"
                    )
                ),
                "teacher_notes_note": (
                    "完整旁白与按镜头筛选的拓展知识只写入演讲者备注；"
                    "演示文稿不嵌入音频，也不自动播放。"
                ),
                "teacher_notes": {
                    "brief_loaded": bool(brief),
                    "editorial_loaded": any(
                        _editorial_lists(brief).values()
                    ),
                },
                "images": manifest_images,
            },
        }
    )
    _write_json(manifest_path, manifest)
    return assets, manifest_path


def _style_notes(slide, text):
    frame = slide.notes_slide.notes_text_frame
    frame.text = text


def _add_background(slide, path: Path, width: float, height: float):
    from pptx.util import Inches

    slide.shapes.add_picture(
        str(path), Inches(0), Inches(0), width=Inches(width), height=Inches(height)
    )


def build_presentation(cuts, project: dict, assets, deck_path: Path, *, brief=None):
    """Build an image-only deck whose only slide objects are full-page pictures."""
    try:
        from pptx import Presentation
        from pptx.util import Inches
    except ImportError as exc:
        raise RuntimeError(
            "生成教学 PPT 需要 python-pptx；请运行 "
            "python -m pip install -r requirements.txt"
        ) from exc

    deck_path = Path(deck_path)
    deck_path.parent.mkdir(parents=True, exist_ok=True)
    if not assets:
        raise ValueError("生成教学 PPT 至少需要一个镜头")
    presentation = Presentation()
    slide_w, slide_h = assets[0]["slide_inches"]
    presentation.slide_width = Inches(slide_w)
    presentation.slide_height = Inches(slide_h)
    blank = presentation.slide_layouts[6]
    presentation.core_properties.title = project.get("title", "")
    presentation.core_properties.subject = project.get("description", "")
    presentation.core_properties.author = "Knowloom Video Skill"
    presentation.core_properties.comments = (
        "Image-only lesson deck generated from clean storyboard frames. "
        "Each slide contains one full-page picture and no visible overlays. "
        "Teacher notes carry the narration and extensions. No audio media is "
        "embedded and slides do not auto-advance."
    )

    for asset in assets:
        slide = presentation.slides.add_slide(blank)
        _add_background(slide, asset["file"], slide_w, slide_h)
        cut = asset["cut"]
        index = asset["slide"]
        _style_notes(
            slide,
            _shot_teacher_notes(cut, index, len(cuts), project, brief),
        )

    presentation.save(str(deck_path))
    return deck_path


def build_lesson_deck(cuts, project: dict, assets, deck_path: Path, *, brief=None):
    return build_presentation(cuts, project, assets, deck_path, brief=brief)


def main():
    parser = argparse.ArgumentParser(
        description="从 film.json 生成高清分镜与纯图片教学 PPT（不重新配音）"
    )
    parser.add_argument("film", type=Path, help="已有 film.json，对应 WAV 必须齐全")
    parser.add_argument("--out", type=Path, help="输出目录，默认 build/<项目名>")
    parser.add_argument("--landscape", action="store_true", help="追加横版高清分镜")
    parser.add_argument("--ppt", action="store_true", help="生成 PPT 底图和 lesson.pptx")
    parser.add_argument(
        "--ppt-only",
        action="store_true",
        help="只生成 lesson.pptx、高清底图与清单，不导出竖版或横版分镜",
    )
    args = parser.parse_args()
    try:
        from snapcut import export_storyboard_bundle

        output = args.out or Path("build") / args.film.resolve().parent.name
        export_storyboard_bundle(
            args.film,
            output,
            landscape=args.landscape,
            ppt=args.ppt,
            ppt_only=args.ppt_only,
        )
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
