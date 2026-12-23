"""Build shared-WAV style trials from real artwork for the current topic.

The editorial film.json is the timing and narration master.  Every style
candidate must provide topic-specific artwork for the same shot sequence:
Silk candidates copy real ``art/`` plates and world bindings, while CPU
candidates supply a real ``art.py`` and per-shot scenes.  Neither narration
nor media files are synthesized or copied into candidate directories.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.landscape import native_script
from snapcut import preview_ppt_bundle, render, render_landscape_preview
from styles.paper import BROWN, INK, PAPER_LIGHT, put_text

SCHEMA = "knowloom-video-skill/style-trial/v2"
TOPIC_SOURCE_SCHEMA = "knowloom-video-skill/topic-trial-source/v1"
LEGACY_SCHEMAS = {
    "knowloom-video-skill/style-trial/v1",
    "vibe-short-video/style-trial/v1",
}
READABLE_SCHEMAS = {SCHEMA, *LEGACY_SCHEMAS}
MARKER = ".style-trial.json"
TOPIC_MARKER = ".trial-source.json"
TOPIC_ART_MARKER = ".style-trial-art.json"

STYLE_SPECS = (
    {
        "id": "guofeng",
        "name": "国风工笔",
        "kind": "silk",
        "motes": "gold",
        "leaves": True,
        "note": "宣纸、青绿山水、窗棂与灯笼；本候选使用当前课题的真实分镜插画。",
    },
    {
        "id": "cosmic-amber",
        "name": "宇宙暗金",
        "kind": "silk",
        "motes": "amber",
        "leaves": False,
        "note": "深空黑金、金线轨迹与琥珀星点；本候选使用当前课题的真实分镜插画。",
    },
    {
        "id": "deep-sea",
        "name": "深海荧光",
        "kind": "silk",
        "motes": "cyan",
        "leaves": False,
        "note": "深海青黑、荧光轨迹与冷色光束；本候选使用当前课题的真实分镜插画。",
    },
    {
        "id": "papercut",
        "name": "复古剪纸",
        "kind": "papercut",
        "note": "叠纸色块、切边层次与局部知识揭示；本候选由当前课题的真实场景脚本绘制。",
    },
    {
        "id": "paper",
        "name": "手绘羊皮纸",
        "kind": "paper",
        "note": "米黄羊皮纸纹、深棕手绘线与朱红重点；本候选由当前课题的真实场景脚本绘制。",
    },
)
STYLE_BY_ID = {item["id"]: item for item in STYLE_SPECS}

ROOT_EDITORIAL_FIELDS = ("title", "cover_line", "description", "bpm", "shots")
ROOT_VISUAL_FIELDS = (
    "style",
    "motion",
    "landscape",
    "motes",
    "leaves",
    "worlds",
    "counter",
    "finale",
)
EDITORIAL_SHOT_FIELDS = {
    "say",
    "text",
    "key",
    "spoken_key",
    "key_at",
    "audio",
    "fx",
}
SHOT_VISUAL_FIELDS = {
    "media",
    "insert",
    "offset",
    "insert_offset",
    "scene",
    "world",
    "headline",
    "count",
}
FIXED_MOTION = {"stage": "locked", "focus": "local"}


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON 无法解析：{path}：{exc}") from exc


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _portable_path(target: Path, start: Path):
    """Prefer a relative path; stay usable on Windows when files are on another drive."""
    try:
        return Path(os.path.relpath(target.resolve(), start.resolve())).as_posix()
    except ValueError:
        return target.resolve().as_posix()


def _selected_styles(value):
    if value is None:
        return list(STYLE_SPECS)
    if isinstance(value, str):
        names = [part.strip() for part in value.split(",") if part.strip()]
    else:
        names = list(value)
    if not names:
        raise ValueError("--styles 至少需要一个风格编号")
    unknown = [name for name in names if name not in STYLE_BY_ID]
    if unknown:
        raise ValueError(
            f"未知风格编号 {', '.join(unknown)}；可选 {', '.join(STYLE_BY_ID)}"
        )
    wanted = set(names)
    return [spec for spec in STYLE_SPECS if spec["id"] in wanted]


def _parse_sources(items):
    parsed = {}
    for raw in items or []:
        if "=" not in raw:
            raise ValueError(f"--source 需要写成 编号=同课题项目目录：{raw}")
        slug, value = (part.strip() for part in raw.split("=", 1))
        if slug not in STYLE_BY_ID:
            raise ValueError(
                f"--source 使用未知风格编号 {slug}；可选 {', '.join(STYLE_BY_ID)}"
            )
        if not value:
            raise ValueError(f"--source {slug}= 需要一个项目目录")
        if slug in parsed:
            raise ValueError(f"重复指定了 --source {slug}")
        parsed[slug] = Path(value).expanduser().resolve()
    return parsed


def _preflight(film_path: Path):
    if not film_path.is_file():
        raise FileNotFoundError(f"找不到分镜文件 {film_path}")
    project = _read_json(film_path)
    if not isinstance(project, dict):
        raise ValueError("film.json 顶层需要是一个对象")
    shots = project.get("shots")
    if not isinstance(shots, list) or not shots:
        raise ValueError("film.json 需要至少一个镜头")
    audios = []
    missing = []
    for index, shot in enumerate(shots, 1):
        if not isinstance(shot, dict):
            raise TypeError(f"第 {index} 镜需要是一个对象")
        rel = shot.get("audio", f"voice/{index:02}.wav")
        if not isinstance(rel, str) or not rel.strip():
            raise ValueError(f"第 {index} 镜的 audio 需要是非空路径")
        audio = (film_path.parent / rel).resolve()
        audios.append(audio)
        if not audio.is_file():
            missing.append(f"{index:02}: {audio}")
    if missing:
        raise ValueError(
            "找不到以下分句音频：\n"
            + "\n".join(missing)
            + "\nstyle_trial 只复用已有 WAV，不会自动运行配音合成。"
        )
    return project, audios


def _assert_same_topic(master, source, source_film: Path):
    source_shots = source.get("shots")
    if not isinstance(source_shots, list):
        raise ValueError(f"{source_film} 缺少 shots 数组")
    if len(source_shots) != len(master["shots"]):
        raise ValueError(
            f"{source_film} 有 {len(source_shots)} 镜，"
            f"与母版 {len(master['shots'])} 镜不一致"
        )
    for index, (source_shot, master_shot) in enumerate(
        zip(source_shots, master["shots"]), 1
    ):
        if not isinstance(source_shot, dict):
            raise TypeError(f"{source_film} 第 {index} 镜需要是一个对象")
        for field in ("say", "text", "key"):
            if source_shot.get(field) != master_shot.get(field):
                raise ValueError(
                    f"{source_film} 第 {index:02} 镜的 {field} 与母版不一致；"
                    "风格试选只能复用同一课题的真实画面"
                )


def _relative_art_path(source_dir: Path, art_rel) -> Path:
    if not isinstance(art_rel, str) or not art_rel.strip():
        raise ValueError(f"{source_dir / 'film.json'} 的 worlds.art 需要是非空路径")
    relative = Path(art_rel)
    if relative.is_absolute():
        raise ValueError(f"{source_dir / 'film.json'} 的插画应使用相对 art/ 的路径：{art_rel}")
    art_root = (source_dir / "art").resolve()
    resolved = (source_dir / relative).resolve()
    try:
        inside = resolved.relative_to(art_root)
    except ValueError as exc:
        raise ValueError(
            f"{source_dir / 'film.json'} 的 worlds.art 必须位于 {art_root}：{art_rel}"
        ) from exc
    if not resolved.is_file():
        raise FileNotFoundError(f"缺少课题插画：{resolved}")
    return inside


def _validate_source(spec, master, source_dir: Path):
    if not source_dir.is_dir():
        raise FileNotFoundError(
            f"找不到 {spec['name']} 的课题画面源：{source_dir}\n"
            f"请先在 {source_dir} 为当前主题绘制分镜画面，"
            f"或使用 --source {spec['id']}=<同课题项目目录>"
        )
    source_film_path = source_dir / "film.json"
    if not source_film_path.is_file():
        raise FileNotFoundError(
            f"{spec['name']} 的课题画面源缺少 film.json：{source_film_path}"
        )
    source = _read_json(source_film_path)
    if not isinstance(source, dict):
        raise ValueError(f"{source_film_path} 顶层需要是一个对象")
    _assert_same_topic(master, source, source_film_path)
    # An explicitly declared landscape script must exist; an omitted script
    # simply means this candidate will use the fixed landscape teaching stage.
    native_script(source, source_dir)

    if spec["kind"] == "silk":
        if source.get("style") != "silk":
            raise ValueError(
                f"{source_film_path} 需要声明 \"style\": \"silk\" 才能作为 "
                f"{spec['name']} 候选"
            )
        worlds = source.get("worlds")
        if not isinstance(worlds, dict) or not worlds:
            raise ValueError(
                f"{source_film_path} 缺少课题 worlds；不能用内容中立背景代替真实分镜"
            )
        for name, world in worlds.items():
            if not isinstance(world, dict):
                raise ValueError(f"{source_film_path} 的 world '{name}' 需要是一个对象")
            _relative_art_path(source_dir, world.get("art"))
        for index, shot in enumerate(source["shots"], 1):
            world_name = shot.get("world")
            if not isinstance(world_name, str) or world_name not in worlds:
                raise ValueError(
                    f"{source_film_path} 第 {index:02} 镜需要引用已定义的课题 world，"
                    f"当前为 {world_name!r}"
                )
        art_dir = source_dir / "art"
        if not art_dir.is_dir():
            raise FileNotFoundError(f"{spec['name']} 缺少真实课题插画目录：{art_dir}")
    else:
        if source.get("style") == "silk":
            raise ValueError(
                f"{source_film_path} 是 Silk 项目，不能作为 {spec['name']} 的 CPU 画面源"
            )
        if not (source_dir / "art.py").is_file():
            raise FileNotFoundError(
                f"{spec['name']} 缺少真实课题场景脚本：{source_dir / 'art.py'}"
            )
        for index, shot in enumerate(source["shots"], 1):
            scene = shot.get("scene")
            if not isinstance(scene, str) or not scene.strip() or scene == "card":
                raise ValueError(
                    f"{source_film_path} 第 {index:02} 镜需要提供真实 scene，"
                    "不能使用 card 或空场景"
                )
    return source


def _copy_native_landscape(source, source_dir: Path, candidate_dir: Path):
    """Copy a candidate's optional native landscape script, never the master's."""
    source_script = native_script(source, source_dir)
    if source_script is None:
        return None
    relative = source_script.relative_to(source_dir.resolve())
    target = (candidate_dir / relative).resolve()
    try:
        target.relative_to(candidate_dir.resolve())
    except ValueError as exc:
        raise ValueError(f"横屏画稿路径越出候选目录：{relative}") from exc
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_script, target)
    return relative.as_posix()


def _visual_bindings(spec, source):
    bindings = []
    for index, shot in enumerate(source["shots"], 1):
        if spec["kind"] == "silk":
            world_name = shot["world"]
            world = source["worlds"][world_name]
            bindings.append(
                {
                    "shot": index,
                    "world": world_name,
                    "art": world["art"],
                    "relief": world.get("relief", "canopy"),
                }
            )
        else:
            binding = {"shot": index, "scene": shot["scene"]}
            if shot.get("headline"):
                binding["headline"] = shot["headline"]
            bindings.append(binding)
    return bindings


def _copy_optional_tree(source: Path, target: Path) -> None:
    if source.is_dir():
        shutil.copytree(source, target)


def _merge_optional_tree(source: Path, target: Path) -> None:
    """Copy supporting project assets without overwriting different files."""
    if not source.is_dir():
        return
    for item in sorted(source.rglob("*")):
        if not item.is_file():
            continue
        relative = item.relative_to(source)
        destination = target / relative
        if destination.exists():
            if destination.is_file() and destination.read_bytes() == item.read_bytes():
                continue
            raise ValueError(
                f"提升 CPU 候选会覆盖不同的同名素材：{destination}；"
                "请先调整候选素材路径或备份原素材"
            )
    target.mkdir(parents=True, exist_ok=True)
    for item in sorted(source.rglob("*")):
        if item.is_file():
            destination = target / item.relative_to(source)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, destination)


def _candidate_shot(raw_master, raw_source, candidate_dir: Path, audio: Path):
    shot = copy.deepcopy(raw_master)
    for field in SHOT_VISUAL_FIELDS:
        shot.pop(field, None)
    for field, value in raw_source.items():
        if field in EDITORIAL_SHOT_FIELDS or field in {
            "media",
            "insert",
            "offset",
            "insert_offset",
        }:
            continue
        shot[field] = copy.deepcopy(value)
    shot["audio"] = _portable_path(audio, candidate_dir)
    return shot


def _build_candidate(
    spec,
    master,
    audios,
    source,
    source_dir: Path,
    source_origin: str,
    candidate_dir: Path,
    project_dir: Path,
):
    candidate = copy.deepcopy(master)
    for field in ROOT_VISUAL_FIELDS:
        candidate.pop(field, None)
    for field, value in source.items():
        if field in ROOT_EDITORIAL_FIELDS or field in ROOT_VISUAL_FIELDS:
            continue
        candidate[field] = copy.deepcopy(value)
    for field in (
        "style",
        "landscape",
        "motes",
        "leaves",
        "worlds",
        "counter",
        "finale",
    ):
        if field in source:
            candidate[field] = copy.deepcopy(source[field])
    candidate["motion"] = dict(FIXED_MOTION)

    candidate["shots"] = [
        _candidate_shot(raw_master, raw_source, candidate_dir, audio)
        for raw_master, raw_source, audio in zip(
            master["shots"], source["shots"], audios
        )
    ]
    if spec["kind"] == "silk":
        candidate["style"] = "silk"
        candidate.setdefault("motes", spec["motes"])
        candidate.setdefault("leaves", spec["leaves"])
    elif spec["kind"] == "paper":
        candidate["style"] = "paper"

    if spec["kind"] == "silk":
        _copy_optional_tree(source_dir / "art", candidate_dir / "art")
    else:
        shutil.copy2(source_dir / "art.py", candidate_dir / "art.py")
        _copy_optional_tree(source_dir / "art", candidate_dir / "art")
        _copy_optional_tree(source_dir / "assets", candidate_dir / "assets")
    landscape_art = _copy_native_landscape(source, source_dir, candidate_dir)

    bindings = _visual_bindings(spec, source)
    marker = {
        "schema": SCHEMA,
        "style": spec["id"],
        "title": master.get("title", ""),
        "topic_specific": True,
        "trial_art_is_final": True,
        "animation_verified": False,
        "animation_gate": "fixed-stage-local",
        "visual_source": _portable_path(source_dir, project_dir),
        "visual_source_origin": source_origin,
        "visual_bindings": bindings,
        "landscape_art": landscape_art,
        "motion": dict(FIXED_MOTION),
    }
    _write_json(candidate_dir / MARKER, marker)
    return candidate, bindings


def _style_options(manifest, target: Path, project_dir: Path):
    entries = manifest["styles"]
    aux_options = (
        ("landscape_preview", "16:9 横屏预览"),
        ("ppt_preview", "教学 PPT 预览"),
    )
    available_aux = tuple(
        (key, label)
        for key, label in aux_options
        if any(
            entry.get(key)
            and (project_dir / entry[key]).resolve().is_file()
            for entry in entries
        )
    )
    show_aux = bool(available_aux)
    cols, margin, gap = 2, 36, 24
    cell_w, thumb_w, thumb_h = 670, 620, 600
    cell_h = 1080 if show_aux else 690
    rows = max(1, math.ceil(len(entries) / cols))
    width = margin * 2 + cols * cell_w + (cols - 1) * gap
    height = 154 + rows * cell_h + (rows - 1) * gap + 90 + margin
    canvas = Image.new("RGB", (width, height), PAPER_LIGHT)
    pen = ImageDraw.Draw(canvas)
    pen.rectangle((18, 18, width - 18, height - 18), outline=BROWN, width=3)
    put_text(
        canvas,
        f"《{manifest['title']}》五风格课题试稿",
        width / 2,
        62,
        46,
        INK,
        serif=True,
        max_width=width - 110,
    )
    put_text(
        canvas,
        (
            f"同一份 {manifest['shot_count']} 镜旁白 WAV  ·  "
            "每套均为当前课题真实分镜  ·  固定舞台局部动画"
            + ("  ·  含追加交付预览" if show_aux else "")
        ),
        width / 2,
        116,
        25,
        BROWN,
        max_width=width - 110,
    )
    for index, entry in enumerate(entries):
        col, row = index % cols, index // cols
        left = margin + col * (cell_w + gap)
        top = 154 + row * (cell_h + gap)
        pen.rounded_rectangle(
            (left, top, left + cell_w, top + cell_h),
            8,
            fill="#fbf4e2",
            outline=BROWN,
            width=3,
        )
        put_text(
            canvas,
            f"{entry['name']}  ·  {entry['id']}",
            left + cell_w / 2,
            top + 35,
            31,
            INK,
            serif=True,
            max_width=cell_w - 36,
        )
        sheet_path = (project_dir / entry["sheet"]).resolve()
        with Image.open(sheet_path) as source:
            preview = source.convert("RGB")
            preview.thumbnail((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        x = round(left + (cell_w - preview.width) / 2)
        y = round(top + 66 + (thumb_h - preview.height) / 2)
        canvas.paste(preview, (x, y))
        pen.rectangle(
            (x - 1, y - 1, x + preview.width, y + preview.height),
            outline=BROWN,
            width=2,
        )
        if show_aux:
            slot_gap = 18
            slot_w = (cell_w - 40 - slot_gap * (len(available_aux) - 1)) / len(
                available_aux
            )
            for aux_index, (key, label) in enumerate(available_aux):
                slot_left = left + 20 + aux_index * (slot_w + slot_gap)
                put_text(
                    canvas,
                    label,
                    slot_left + slot_w / 2,
                    top + 694,
                    22,
                    BROWN,
                    max_width=slot_w - 14,
                )
                aux_rel = entry.get(key)
                if not aux_rel:
                    continue
                aux_path = (project_dir / aux_rel).resolve()
                if not aux_path.is_file():
                    continue
                with Image.open(aux_path) as source:
                    aux = source.convert("RGB")
                    aux.thumbnail(
                        (max(1, int(slot_w - 20)), 310),
                        Image.Resampling.LANCZOS,
                    )
                ax = round(slot_left + (slot_w - aux.width) / 2)
                ay = round(top + 722 + (310 - aux.height) / 2)
                canvas.paste(aux, (ax, ay))
                pen.rectangle(
                    (ax - 1, ay - 1, ax + aux.width, ay + aux.height),
                    outline=BROWN,
                    width=2,
                )
    if len(entries) % cols:
        left = margin + (len(entries) % cols) * (cell_w + gap)
        top = 154 + (len(entries) // cols) * (cell_h + gap)
        pen.rounded_rectangle(
            (left, top, left + cell_w, top + cell_h),
            8,
            fill="#f9efda",
            outline=BROWN,
            width=3,
        )
        put_text(canvas, "等待选择", left + cell_w / 2, top + 250, 54, INK, serif=True)
        put_text(
            canvas,
            "选定编号后直接提升该课题的真实画面，voice/ 保持原样",
            left + cell_w / 2,
            top + 340,
            28,
            BROWN,
            max_width=cell_w - 64,
        )
    put_text(
        canvas,
        "每套候选均由当前主题真实画面生成，选定后可直接进入试片与成片",
        width / 2,
        height - 54,
        24,
        BROWN,
        max_width=width - 110,
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(target, quality=93, subsampling=0)


def _source_map(project_dir: Path, selected, explicit_sources):
    resolved = {}
    missing = []
    for spec in selected:
        slug = spec["id"]
        if slug in explicit_sources:
            source_dir = explicit_sources[slug]
            origin = "explicit"
        else:
            source_dir = (project_dir / "trial-sources" / slug).resolve()
            origin = "project"
        if not source_dir.is_dir():
            missing.append(
                f"{slug}: {source_dir}（或 --source {slug}=<同课题项目目录>）"
            )
        resolved[slug] = (source_dir, origin)
    if missing:
        raise FileNotFoundError(
            "以下风格还没有当前课题的真实画面源：\n"
            + "\n".join(missing)
            + "\n请先运行 --prepare 并按逐镜契约完成画面，"
            "或通过 --source 复用同课题已完成项目；不会回退为占位模板。"
        )
    return resolved


def _mark_topic_source_ready(source_dir: Path, slug: str, source_film: Path):
    marker_path = source_dir / TOPIC_MARKER
    if not marker_path.is_file():
        return
    marker = _read_json(marker_path)
    if (
        isinstance(marker, dict)
        and marker.get("schema") == TOPIC_SOURCE_SCHEMA
        and marker.get("style") == slug
    ):
        marker["status"] = "ready"
        marker["source_film"] = source_film.name
        _write_json(marker_path, marker)


def run_trial(
    film,
    out=None,
    styles=None,
    force=False,
    sources=None,
    landscape=False,
    ppt=False,
):
    film_path = Path(film).resolve()
    if not film_path.is_file():
        raise FileNotFoundError(f"找不到分镜文件 {film_path}")
    project, audios = _preflight(film_path)
    selected = _selected_styles(styles)
    explicit_sources = _parse_sources(sources)
    wanted = {spec["id"] for spec in selected}
    unused = sorted(set(explicit_sources) - wanted)
    if unused:
        raise ValueError(
            f"--source 指定的 {', '.join(unused)} 不在本次 --styles 范围内"
        )

    project_dir = film_path.parent
    resolved_sources = _source_map(project_dir, selected, explicit_sources)
    validated = {}
    for spec in selected:
        source_dir, origin = resolved_sources[spec["id"]]
        validated[spec["id"]] = {
            "dir": source_dir,
            "origin": origin,
            "source": _validate_source(spec, project, source_dir),
        }

    output = (
        Path(out).resolve()
        if out is not None
        else (project_dir / ".style-trials").resolve()
    )
    if output == project_dir:
        raise ValueError("--out 不能直接指向项目根目录，请使用专用子目录")
    if output.exists() and not output.is_dir():
        raise FileExistsError(f"试稿输出路径不是目录：{output}")

    manifest_path = output / "manifest.json"
    previous_entries = {}
    previous_selected = None
    if manifest_path.exists():
        existing = _read_json(manifest_path)
        if not isinstance(existing, dict) or existing.get("schema") not in READABLE_SCHEMAS:
            raise ValueError(f"{manifest_path} 不是本工具生成的 manifest，拒绝覆盖")
        if existing.get("schema") == SCHEMA:
            previous_selected = existing.get("selected")
            previous_entries = {
                item["id"]: item
                for item in existing.get("styles", [])
                if isinstance(item, dict) and item.get("id") in STYLE_BY_ID
            }
        # Legacy v1 entries were content-neutral placeholders; never mix them
        # into a v2 topic-specific trial set.

    for spec in selected:
        candidate_dir = output / spec["id"]
        if not candidate_dir.exists():
            continue
        if not force:
            raise FileExistsError(
                f"{candidate_dir} 已存在；追加 --force 可重建该候选"
            )
        marker = candidate_dir / MARKER
        if not marker.is_file():
            raise ValueError(f"{candidate_dir} 不是本工具创建的候选目录，拒绝覆盖")
        existing_marker = _read_json(marker)
        if (
            not isinstance(existing_marker, dict)
            or existing_marker.get("schema") != SCHEMA
            or existing_marker.get("style") != spec["id"]
        ):
            raise ValueError(f"{marker} 不是当前版本的风格候选标记，拒绝覆盖")

    output.mkdir(parents=True, exist_ok=True)
    generated = {}
    for spec in selected:
        candidate_dir = output / spec["id"]
        if candidate_dir.exists():
            shutil.rmtree(candidate_dir)
        candidate_dir.mkdir(parents=True)
        source_info = validated[spec["id"]]
        source_dir = source_info["dir"]
        source = source_info["source"]
        candidate, bindings = _build_candidate(
            spec,
            project,
            audios,
            source,
            source_dir,
            source_info["origin"],
            candidate_dir,
            project_dir,
        )
        candidate_film = candidate_dir / "film.json"
        _write_json(candidate_film, candidate)
        preview = candidate_dir / "preview"
        landscape_preview = None
        ppt_preview = None
        try:
            render(candidate_film, preview, sheet_only=True)
            if landscape:
                landscape_preview = render_landscape_preview(
                    candidate_film, preview
                )
            if ppt:
                ppt_preview = preview_ppt_bundle(candidate_film, preview)
        except Exception:
            shutil.rmtree(candidate_dir, ignore_errors=True)
            raise
        if not (preview / "sheet.jpg").is_file():
            shutil.rmtree(candidate_dir, ignore_errors=True)
            raise RuntimeError(f"{spec['name']} 未生成分镜拼图")
        marker = _read_json(candidate_dir / MARKER)
        if not isinstance(marker, dict) or marker.get("schema") != SCHEMA:
            shutil.rmtree(candidate_dir, ignore_errors=True)
            raise RuntimeError(f"{spec['name']} 的候选标记在渲染后丢失")
        if landscape_preview is not None and not Path(landscape_preview).is_file():
            shutil.rmtree(candidate_dir, ignore_errors=True)
            raise RuntimeError(f"{spec['name']} 未生成横屏预览")
        if ppt_preview is not None and not Path(ppt_preview).is_file():
            shutil.rmtree(candidate_dir, ignore_errors=True)
            raise RuntimeError(f"{spec['name']} 未生成 PPT 预览")
        marker["animation_verified"] = True
        marker["animation_gate"] = "fixed-stage-local"
        if landscape_preview is not None:
            marker["landscape_preview"] = _portable_path(
                Path(landscape_preview), candidate_dir
            )
            marker["landscape_preview_rendered"] = True
        if ppt_preview is not None:
            marker["ppt_preview"] = _portable_path(Path(ppt_preview), candidate_dir)
            marker["ppt_preview_rendered"] = True
        _write_json(candidate_dir / MARKER, marker)
        _mark_topic_source_ready(source_dir, spec["id"], source_dir / "film.json")
        entry = {
            "id": spec["id"],
            "name": spec["name"],
            "kind": spec["kind"],
            "engine": "silk" if spec["kind"] == "silk" else "cpu",
            "film": _portable_path(candidate_film, project_dir),
            "sheet": _portable_path(preview / "sheet.jpg", project_dir),
            "preview": _portable_path(preview, project_dir),
            "art": "art/" if spec["kind"] == "silk" else "art.py",
            "shared_wav": True,
            "topic_specific": True,
            "trial_art_is_final": True,
            "animation_verified": True,
            "animation_gate": "fixed-stage-local",
            "visual_source": {
                "path": _portable_path(source_dir, project_dir),
                "film": _portable_path(source_dir / "film.json", project_dir),
                "origin": source_info["origin"],
            },
            "visual_bindings": bindings,
            "note": spec["note"],
        }
        if landscape_preview is not None:
            entry["landscape_preview"] = _portable_path(
                Path(landscape_preview), project_dir
            )
        if ppt_preview is not None:
            entry["ppt_preview"] = _portable_path(Path(ppt_preview), project_dir)
        generated[spec["id"]] = entry
        print(f"{spec['name']}：{preview / 'sheet.jpg'}", flush=True)
        if landscape_preview is not None:
            print(f"{spec['name']} 横屏预览：{landscape_preview}", flush=True)
        if ppt_preview is not None:
            print(f"{spec['name']} PPT 预览：{ppt_preview}", flush=True)

    previous_entries.update(generated)
    entries = [
        previous_entries[spec["id"]]
        for spec in STYLE_SPECS
        if spec["id"] in previous_entries
        and (project_dir / previous_entries[spec["id"]]["sheet"]).is_file()
        and previous_entries[spec["id"]].get("topic_specific") is True
        and previous_entries[spec["id"]].get("animation_verified") is True
        and previous_entries[spec["id"]].get("animation_gate") == "fixed-stage-local"
    ]
    manifest = {
        "schema": SCHEMA,
        "title": project.get("title", film_path.stem),
        "bpm": project.get("bpm", 120),
        "shot_count": len(project["shots"]),
        "source_film": _portable_path(film_path, project_dir),
        "shared_audio": [_portable_path(audio, project_dir) for audio in audios],
        "trial_art_is_final": True,
        "topic_specific": True,
        "styles": entries,
        "selected": previous_selected,
    }
    _write_json(manifest_path, manifest)
    options = output / "style-options.jpg"
    _style_options(manifest, options, project_dir)
    print(f"试稿总览：{options}", flush=True)
    print(f"清单：{manifest_path}", flush=True)
    return manifest


def prepare_sources(film, styles=None, force=False):
    film_path = Path(film).resolve()
    project, _ = _preflight(film_path)
    selected = _selected_styles(styles)
    project_dir = film_path.parent
    source_root = project_dir / "trial-sources"

    decisions = []
    for spec in selected:
        target = source_root / spec["id"]
        action = "create"
        if target.exists():
            if not target.is_dir():
                raise FileExistsError(f"课题画面源路径不是目录：{target}")
            marker_path = target / TOPIC_MARKER
            if not marker_path.is_file():
                raise ValueError(f"{target} 不是 --prepare 创建的目录，拒绝覆盖")
            marker = _read_json(marker_path)
            if (
                not isinstance(marker, dict)
                or marker.get("schema") != TOPIC_SOURCE_SCHEMA
            ):
                raise ValueError(f"{marker_path} 的 schema 不匹配，拒绝覆盖")
            completed = (
                marker.get("status") == "ready"
                or (target / "art.py").is_file()
                or (target / "art" / "01.jpg").is_file()
                or any((target / "art").glob("*.jpg"))
            )
            if completed and force:
                raise ValueError(
                    f"{target} 已完成或已包含课题画面，拒绝用 --prepare --force 覆盖"
                )
            action = "replace" if force else "keep"
        decisions.append((spec, target, action))

    for spec, target, action in decisions:
        if action == "keep":
            print(f"保留已有课题画面源：{target}", flush=True)
            continue
        if action == "replace":
            shutil.rmtree(target)
        target.mkdir(parents=True)
        skeleton = {
            "title": project.get("title", film_path.stem),
            "cover_line": project.get("cover_line", ""),
            "description": project.get("description", ""),
            "bpm": project.get("bpm", 100),
            "motion": dict(FIXED_MOTION),
            "shots": [
                {
                    "say": shot.get("say", ""),
                    "text": shot.get("text", ""),
                    "key": shot.get("key", ""),
                }
                for shot in project["shots"]
            ],
        }
        if spec["kind"] == "silk":
            skeleton["style"] = "silk"
            skeleton["motes"] = spec["motes"]
            skeleton["leaves"] = spec["leaves"]
            required = [
                "worlds：为每个真实场景登记 art/ 下现有的课题插画",
                "shots[].world：每镜绑定一个已定义的课题场景",
                "局部动画：为所用 world 添加有效 local_motion，至少一个动作停在主体区域 y=360..1390",
                "关键词触发：local_motion 必须在旁白关键词附近出现并稳定停留，不能只放静态插画",
            ]
        else:
            if spec["kind"] == "paper":
                skeleton["style"] = "paper"
            required = [
                "art.py：原创实现当前课题的逐镜场景",
                "shots[].scene：每镜填写 art.py 中真实存在的场景名",
                "局部动画：每个 scene 必须随 cut.accent 真实改变部件、路径、节点或状态，固定背景与标题",
                "验收：始终返回同一张静态画面的 art.py 会被固定舞台/局部动画门禁拒绝",
            ]
        _write_json(target / "film.json", skeleton)
        marker = {
            "schema": TOPIC_SOURCE_SCHEMA,
            "style": spec["id"],
            "name": spec["name"],
            "engine": "silk" if spec["kind"] == "silk" else "cpu",
            "title": project.get("title", film_path.stem),
            "status": "needs_topic_art",
            "shot_count": len(project["shots"]),
            "motion": dict(FIXED_MOTION),
            "local_motion_required": True,
            "animation_gate": "fixed-stage-local",
            "shots": [
                {
                    "shot": index,
                    "say": shot.get("say", ""),
                    "text": shot.get("text", ""),
                    "key": shot.get("key", ""),
                }
                for index, shot in enumerate(project["shots"], 1)
            ],
            "required": required,
        }
        _write_json(target / TOPIC_MARKER, marker)
        print(f"已创建待绘制课题画面源：{target}", flush=True)
    print(
        "这里只生成逐镜绘制契约，不生成占位图；"
        "完成画面后再运行 style_trial.py <film.json> --styles <编号>。",
        flush=True,
    )
    return source_root


def _check_silk_destination(project_dir: Path, slug: str):
    destination = project_dir / "art" / f"topic-trial-{slug}"
    if destination.exists():
        marker = destination / TOPIC_ART_MARKER
        if not destination.is_dir() or not marker.is_file():
            raise ValueError(
                f"{destination} 不是本工具提升的课题插画目录，拒绝覆盖"
            )
        existing = _read_json(marker)
        if not isinstance(existing, dict) or existing.get("schema") != SCHEMA:
            raise ValueError(f"{marker} 不是当前版本风格资产标记，拒绝覆盖")
    return destination


def _backup_file(path: Path):
    """Back up a project file without overwriting an unrelated older backup."""
    preferred = path.with_name(f"{path.stem}.before-style{path.suffix}")
    if not preferred.exists():
        shutil.copy2(path, preferred)
        return preferred
    data = path.read_bytes()
    if preferred.read_bytes() == data:
        return preferred
    digest = hashlib.sha256(data).hexdigest()[:8]
    backup = path.with_name(
        f"{path.stem}.before-style-{digest}{path.suffix}"
    )
    if backup.exists():
        if backup.is_file() and backup.read_bytes() == data:
            return backup
        raise ValueError(f"横屏画稿备份路径已存在且内容不同：{backup}")
    shutil.copy2(path, backup)
    return backup


def _project_relative_target(project_dir: Path, candidate_dir: Path, script: Path):
    try:
        relative = script.resolve().relative_to(candidate_dir.resolve())
    except ValueError as exc:
        raise ValueError(f"候选横屏画稿不能指向候选目录之外：{script}") from exc
    target = (project_dir / relative).resolve()
    try:
        target.relative_to(project_dir.resolve())
    except ValueError as exc:
        raise ValueError(f"横屏画稿路径越出项目目录：{relative}") from exc
    if target.exists() and not target.is_file():
        raise ValueError(f"横屏画稿目标不是文件：{target}")
    return target, relative


def select_trial(film, slug, out=None):
    if slug not in STYLE_BY_ID:
        raise ValueError(
            f"未知风格编号 {slug}；可选 {', '.join(STYLE_BY_ID)}"
        )
    film_path = Path(film).resolve()
    project_dir = film_path.parent
    if not film_path.is_file():
        raise FileNotFoundError(f"找不到分镜文件 {film_path}")
    output = (
        Path(out).resolve()
        if out is not None
        else (project_dir / ".style-trials").resolve()
    )
    manifest_path = output / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"找不到试稿清单 {manifest_path}，请先生成课题试稿")
    manifest = _read_json(manifest_path)
    if manifest.get("schema") in LEGACY_SCHEMAS:
        raise ValueError(
            "旧版 v1 试稿使用内容中立占位画面，不能直接提升；"
            "请用真实课题画面源重新生成 v2 试稿"
        )
    if manifest.get("schema") != SCHEMA:
        raise ValueError(f"{manifest_path} 的 schema 不匹配")
    if manifest.get("topic_specific") is not True or manifest.get("trial_art_is_final") is not True:
        raise ValueError("该试稿清单未标记为可直接使用的课题真实画面，拒绝提升")
    entry = next(
        (item for item in manifest.get("styles", []) if item.get("id") == slug),
        None,
    )
    if entry is None:
        raise ValueError(
            f"{output} 中没有 {slug}；请先为该风格生成课题试稿"
        )
    if entry.get("topic_specific") is not True or entry.get("trial_art_is_final") is not True:
        raise ValueError(f"{slug} 不是可直接使用的课题真实分镜，拒绝提升")
    if (
        entry.get("animation_verified") is not True
        or entry.get("animation_gate") != "fixed-stage-local"
    ):
        raise ValueError(
            f"{slug} 缺少固定舞台/局部动画验收记录，拒绝提升；请重新生成课题试稿"
        )

    candidate_dir = output / slug
    marker_path = candidate_dir / MARKER
    if not marker_path.is_file():
        raise ValueError(f"{candidate_dir} 不是本工具创建的候选目录，拒绝提升")
    marker = _read_json(marker_path)
    if (
        not isinstance(marker, dict)
        or marker.get("schema") != SCHEMA
        or marker.get("style") != slug
        or marker.get("topic_specific") is not True
        or marker.get("trial_art_is_final") is not True
        or marker.get("animation_verified") is not True
        or marker.get("animation_gate") != "fixed-stage-local"
    ):
        raise ValueError(f"{marker_path} 不是已通过局部动画验收的课题真实分镜标记，拒绝提升")
    candidate_film = candidate_dir / "film.json"
    if not candidate_film.is_file():
        raise FileNotFoundError(f"候选分镜已经丢失：{candidate_film}")
    selected = _read_json(candidate_film)
    master = _read_json(film_path)
    _assert_same_topic(master, selected, candidate_film)
    try:
        with tempfile.TemporaryDirectory(prefix="knowloom-select-") as temp:
            render(candidate_film, Path(temp), sheet_only=True)
    except Exception as exc:
        raise ValueError(
            f"{slug} 未通过固定舞台/局部动画复验，拒绝提升：{exc}"
        ) from exc

    kind = entry.get("kind")
    if kind not in ("silk", "paper", "papercut"):
        raise ValueError(f"{slug} 的候选类型无效：{kind!r}")
    destination = None
    if kind == "silk":
        if not (candidate_dir / "art").is_dir():
            raise FileNotFoundError(f"{candidate_dir / 'art'} 已丢失")
        destination = _check_silk_destination(project_dir, slug)
    else:
        if not (candidate_dir / "art.py").is_file():
            raise FileNotFoundError(f"{candidate_dir / 'art.py'} 已丢失")
        # Validate optional supporting assets before changing the project.
        for dirname in ("art", "assets"):
            source_assets = candidate_dir / dirname
            if not source_assets.is_dir():
                continue
            target_root = project_dir / dirname
            for item in source_assets.rglob("*"):
                if not item.is_file():
                    continue
                target = target_root / item.relative_to(source_assets)
                if target.exists() and (
                    not target.is_file() or target.read_bytes() != item.read_bytes()
                ):
                    raise ValueError(
                        f"提升 CPU 候选会覆盖不同的同名素材：{target}"
                    )

    candidate_landscape = native_script(selected, candidate_dir)
    landscape_relative = None
    landscape_target = None
    if candidate_landscape is not None:
        landscape_target, relative = _project_relative_target(
            project_dir, candidate_dir, candidate_landscape
        )
        landscape_relative = relative.as_posix()
    old_landscape = native_script(master, project_dir)

    for shot in selected.get("shots", []):
        audio = (candidate_dir / shot["audio"]).resolve()
        if not audio.is_file():
            raise FileNotFoundError(f"候选引用的共享音频已丢失：{audio}")
        shot["audio"] = _portable_path(audio, project_dir)

    backup = project_dir / "film.before-style.json"
    if not backup.exists():
        shutil.copyfile(film_path, backup)
    landscape_backup = None
    if old_landscape is not None and old_landscape.is_file():
        landscape_backup = _backup_file(old_landscape)
        old_landscape.unlink()

    if kind == "silk":
        project_art = project_dir / "art"
        project_art.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(candidate_dir / "art", destination)
        _write_json(
            destination / TOPIC_ART_MARKER,
            {"schema": SCHEMA, "style": slug, "source": entry.get("visual_source")},
        )
        for world in selected.get("worlds", {}).values():
            art_rel = Path(world["art"])
            parts = art_rel.parts
            if not parts or parts[0] != "art":
                raise ValueError(f"候选 worlds.art 不在候选 art/ 中：{world['art']}")
            relative = Path(*parts[1:])
            world["art"] = _portable_path(destination / relative, project_dir)
    else:
        old_art = project_dir / "art.py"
        if old_art.is_file():
            art_backup = project_dir / "art.before-style.py"
            if not art_backup.exists():
                shutil.copyfile(old_art, art_backup)
        for dirname in ("art", "assets"):
            _merge_optional_tree(candidate_dir / dirname, project_dir / dirname)
        shutil.copyfile(candidate_dir / "art.py", project_dir / "art.py")

    if candidate_landscape is not None:
        landscape_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(candidate_landscape, landscape_target)

    temp = project_dir / ".film.json.tmp"
    _write_json(temp, selected)
    os.replace(temp, film_path)
    manifest["selected"] = {
        "id": slug,
        "name": entry["name"],
        "film_backup": _portable_path(backup, project_dir),
        "topic_specific": True,
        "trial_art_is_final": True,
        "animation_verified": True,
        "animation_gate": "fixed-stage-local",
        "landscape_art": landscape_relative,
        "landscape_backup": (
            _portable_path(landscape_backup, project_dir)
            if landscape_backup is not None
            else None
        ),
    }
    _write_json(manifest_path, manifest)
    print(f"已选用 {entry['name']}：{film_path}", flush=True)
    print(f"原始分镜备份：{backup}", flush=True)
    return film_path


def main():
    parser = argparse.ArgumentParser(
        description=(
            "用同一份分句 WAV 生成五套当前课题的真实风格分镜拼图；"
            "不会回退到内容中立占位模板"
        )
    )
    parser.add_argument("film", type=Path, help="已有 film.json，对应的 voice WAV 必须齐全")
    parser.add_argument(
        "--out",
        type=Path,
        help="试稿目录，默认是 film.json 同级的 .style-trials",
    )
    parser.add_argument(
        "--styles",
        help="逗号分隔的候选编号：guofeng,cosmic-amber,deep-sea,papercut,paper；默认全部",
    )
    parser.add_argument(
        "--source",
        action="append",
        metavar="SLUG=DIR",
        help="指定某风格的同课题已完成项目目录；可重复使用",
    )
    parser.add_argument(
        "--prepare",
        action="store_true",
        help="创建 trial-sources/<编号> 的逐镜绘制契约，不生成占位图",
    )
    parser.add_argument("--force", action="store_true", help="重建已存在的候选试稿")
    parser.add_argument("--select", metavar="SLUG", help="把已确认的课题真实候选提升到项目根")
    parser.add_argument(
        "--landscape",
        action="store_true",
        help="为每个候选项追加 16:9 横屏拼图预览，不单独导出横屏成片",
    )
    parser.add_argument(
        "--ppt",
        action="store_true",
        help="为每个候选项追加教学 PPT 版式预览，不生成正式课件",
    )
    args = parser.parse_args()
    try:
        if args.select:
            if (
                args.styles
                or args.force
                or args.prepare
                or args.source
                or args.landscape
                or args.ppt
            ):
                raise ValueError(
                    "--select 不能与 --styles、--source、--prepare、--force、"
                    "--landscape 或 --ppt 同时使用"
                )
            select_trial(args.film, args.select, args.out)
        elif args.prepare:
            if args.source:
                raise ValueError("--prepare 不能与 --source 同时使用")
            if args.landscape or args.ppt:
                raise ValueError(
                    "--prepare 只创建逐镜绘制契约，不能与 --landscape 或 --ppt 同时使用"
                )
            if args.out is not None:
                raise ValueError("--prepare 始终写入项目内 trial-sources/，不能同时使用 --out")
            prepare_sources(args.film, args.styles, args.force)
        else:
            run_trial(
                args.film,
                args.out,
                args.styles,
                args.force,
                args.source,
                landscape=args.landscape,
                ppt=args.ppt,
            )
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
