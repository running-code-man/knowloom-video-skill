"""Landscape teaching stage, captions, covers, and native-art routing."""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageStat

from . import design
from .motion import MotionPolicy

SIZE = 1920, 1080
WIDTH, HEIGHT = SIZE
POLICY = MotionPolicy(
    stage="locked",
    focus="local",
    width=WIDTH,
    height=HEIGHT,
    action_top=110,
    action_bottom=920,
    subtitle_top=950,
)
PORTRAIT_WIDTH = 608
CAPTION_BOTTOM = 1060

INK = "#172124"
DEEP = "#0c181b"
PAPER = "#f4e7ca"
PAPER_LIGHT = "#fbf4e4"
BROWN = "#594934"
GOLD = "#d6a54a"
BRIGHT_GOLD = "#ffda83"
RED = "#aa392f"
WHITE = "#fff7e6"


def native_script(project, root: Path):
    """Return the declared native landscape script, or the conventional default.

    Projects may set ``"landscape": {"art": "art_landscape.py"}``.  Relative
    paths are required so a project stays portable; an explicit missing file is
    an error instead of silently falling back.
    """
    root = Path(root).resolve()
    raw = (project or {}).get("landscape")
    declared = isinstance(raw, dict) and "art" in raw
    if raw is not None and not isinstance(raw, dict):
        raise ValueError("landscape 需要是一个对象")
    value = raw.get("art", "art_landscape.py") if isinstance(raw, dict) else "art_landscape.py"
    if not isinstance(value, str) or not value.strip():
        raise ValueError("landscape.art 需要是非空相对路径")
    relative = Path(value)
    if relative.is_absolute():
        raise ValueError("landscape.art 需要使用项目内相对路径")
    path = (root / relative).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise ValueError("landscape.art 不能指向项目目录之外") from exc
    if path.is_file():
        return path
    if declared:
        raise FileNotFoundError(f"找不到横屏画稿 {path}")
    return None


def _luminance(image: Image.Image) -> float:
    sample = image.convert("RGB").resize((64, 114), Image.Resampling.BILINEAR)
    return float(sum(ImageStat.Stat(sample).mean) / 3)


def palette(image: Image.Image):
    """Derive a restrained light/dark palette from the current artwork."""
    if _luminance(image) < 112:
        return {
            "mode": "dark",
            "canvas": DEEP,
            "panel": "#10262a",
            "panel_alt": "#173238",
            "primary": BRIGHT_GOLD,
            "secondary": WHITE,
            "muted": "#d7c498",
            "accent": RED,
            "border": "#876b3c",
        }
    return {
        "mode": "light",
        "canvas": "#2b2118",
        "panel": PAPER_LIGHT,
        "panel_alt": "#efe0bd",
        "primary": INK,
        "secondary": BROWN,
        "muted": "#6f5d46",
        "accent": RED,
        "border": "#8f7653",
    }


def _paste_text(
    image: Image.Image,
    value: str,
    x: float,
    y: float,
    size: int,
    color,
    max_width: int,
    *,
    serif=False,
):
    if not value:
        return 0
    face = _serif(size) if serif else design.font(size)
    box = face.getbbox(value)
    width = max(1, box[2] - box[0])
    layer = Image.new("RGBA", (width + 24, max(1, box[3] - box[1] + 24)), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(
        (12 - box[0], 12 - box[1]), value, font=face, fill=color
    )
    if layer.width > max_width:
        layer = layer.resize(
            (max_width, max(1, round(layer.height * max_width / layer.width))),
            Image.Resampling.LANCZOS,
        )
    image.paste(layer, (round(x - layer.width / 2), round(y - layer.height / 2)), layer)
    return layer.width


@lru_cache(maxsize=8)
def _serif(size: int):
    path = design.ROOT / ".cache/serif.ttf"
    if path.is_file():
        face = ImageFont.truetype(str(path), size)
        try:
            face.set_variation_by_axes([760])
        except (OSError, ValueError):
            pass
        return face
    for candidate in (
        "C:/Windows/Fonts/simsun.ttc",
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
    ):
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return design.font(size)


class Stage:
    """Reusable fixed landscape chrome fed by a complete portrait frame."""

    def __init__(self, sample: Image.Image, project: dict, cut, index: int, total: int):
        self.project = project or {}
        self.cut = cut
        self.index = index
        self.total = total
        self.theme = palette(sample)
        self.chrome = self._build_chrome(sample)

    def _build_chrome(self, sample: Image.Image):
        theme = self.theme
        canvas = Image.new("RGB", SIZE, theme["canvas"])
        pen = ImageDraw.Draw(canvas)
        # The right teaching panel stays empty while rendering clean video
        # frames.  Only stable labels live here, so every moving pixel belongs
        # to the complete portrait artwork on the left.
        pen.rounded_rectangle(
            (660, 34, 1880, 950),
            radius=12,
            fill=theme["panel"],
            outline=theme["border"],
            width=4,
        )
        pen.rounded_rectangle(
            (686, 60, 1854, 924),
            radius=8,
            outline=theme["border"],
            width=2,
        )
        pen.line((760, 226, 1780, 226), fill=theme["border"], width=3)
        pen.line((760, 678, 1780, 678), fill=theme["border"], width=3)
        _paste_text(
            canvas,
            f"{self.index:02} / {self.total:02}",
            960,
            124,
            44,
            theme["muted"],
            280,
        )
        _paste_text(
            canvas,
            self.project.get("title", ""),
            1320,
            328,
            64,
            theme["secondary"],
            1030,
            serif=True,
        )
        key = self.cut.shot.get("key") or self.cut.shot.get("text", "")
        _paste_text(
            canvas,
            key,
            1320,
            532,
            138,
            theme["primary"],
            980,
            serif=True,
        )
        _paste_text(
            canvas,
            "知识关键词",
            1320,
            748,
            35,
            theme["muted"],
            360,
        )
        # Warm edge and portrait frame remain fixed for the entire shot.
        pen.rectangle((PORTRAIT_WIDTH, 0, PORTRAIT_WIDTH + 3, HEIGHT), fill=theme["accent"])
        pen.rectangle((0, 0, PORTRAIT_WIDTH - 1, HEIGHT - 1), outline=theme["border"], width=4)
        return canvas

    def _focus_amount(self, k) -> float:
        if k is None:
            return 1.0
        accent = max(0, int(getattr(self.cut, "accent", 0)))
        value = min(1.0, max(0.0, (float(k) - (accent - 2)) / 14.0))
        return 1.0 - (1.0 - value) ** 3

    def compose(self, portrait: Image.Image, k=None) -> Image.Image:
        if portrait.size != (design.SIZE[0], design.SIZE[1]):
            raise ValueError(
                f"横屏教学舞台需要完整竖版画面 {design.SIZE[0]}x{design.SIZE[1]}，"
                f"实际为 {portrait.width}x{portrait.height}"
            )
        frame = self.chrome.copy()
        # Resize the entire portrait; never crop or cover it.  The 0.08% aspect
        # difference comes from integer pixels and keeps every safe-area pixel.
        fitted = portrait.convert("RGB").resize(
            (PORTRAIT_WIDTH, HEIGHT), Image.Resampling.LANCZOS
        )
        frame.paste(fitted, (0, 0))
        pen = ImageDraw.Draw(frame)
        pen.rectangle(
            (0, 0, PORTRAIT_WIDTH - 1, HEIGHT - 1),
            outline=self.theme["border"],
            width=4,
        )
        pen.rectangle(
            (PORTRAIT_WIDTH, 0, PORTRAIT_WIDTH + 3, HEIGHT),
            fill=self.theme["accent"],
        )
        # The complete portrait shrinks to fit the left stage.  This keyword
        # underline keeps a second local teaching cue at full resolution and
        # makes the fixed-stage animation check meaningful in landscape too.
        amount = self._focus_amount(k)
        if amount > 0:
            start_x, end_x, center_y = 826, 1814, 646
            half_height = 7
            reach = round((end_x - start_x) * amount)
            if reach > 0:
                pen.rounded_rectangle(
                    (
                        start_x,
                        center_y - half_height,
                        start_x + reach,
                        center_y + half_height,
                    ),
                    radius=7,
                    fill=self.theme["accent"],
                )
        return frame


@lru_cache(maxsize=128)
def _caption_layer(text: str, key: str, active: bool):
    face = design.font(56)
    pad_x, pad_y, gap = 30, 18, 16
    parts = text.partition(key) if key else (text, "", "")
    widths = [round(face.getlength(part)) for part in parts]
    box = face.getbbox(text, anchor="lm")
    glyph_h = max(1, box[3] - box[1])
    content_w = sum(widths) + (gap * 2 if key else 0)
    natural_width = max(1, content_w + pad_x * 2)
    height = glyph_h + pad_y * 2
    layer = Image.new("RGBA", (natural_width, height), (0, 0, 0, 0))
    pen = ImageDraw.Draw(layer)
    pen.rounded_rectangle(
        (1, 1, natural_width - 2, height - 2),
        radius=13,
        fill="#122226",
        outline="#b4873c",
        width=3,
    )
    x = pad_x
    center_y = height / 2
    for index, (part, part_width) in enumerate(zip(parts, widths)):
        if not part:
            continue
        if index == 1:
            fill = BRIGHT_GOLD if active else PAPER
            pen.rounded_rectangle(
                (round(x - 10), 6, round(x + part_width + 10), height - 7),
                radius=10,
                fill=fill,
                outline=RED,
                width=2,
            )
            pen.text(
                (round(x + 4), round(center_y)),
                part,
                font=face,
                fill=INK,
                anchor="lm",
            )
            x += part_width + gap * 2
        else:
            pen.text(
                (round(x), round(center_y)),
                part,
                font=face,
                fill=WHITE,
                anchor="lm",
            )
            x += part_width
    if natural_width > 1540:
        layer = layer.resize(
            (1540, max(1, round(height * 1540 / natural_width))),
            Image.Resampling.LANCZOS,
        )
    return layer


def caption(image: Image.Image, cut, k: int):
    """Composite a clean, high-contrast subtitle in the lower safe band."""
    layer = _caption_layer(cut.shot["text"], cut.shot.get("key", ""), k >= cut.accent)
    x = round((WIDTH - layer.width) / 2)
    y = CAPTION_BOTTOM - layer.height
    if x < 0 or y < POLICY.action_bottom or y + layer.height > HEIGHT:
        raise ValueError("横屏字幕超出预定底部安全区")
    image.paste(layer, (x, y), layer)


def slide_base(portrait: Image.Image, project: dict, cut, index: int, total: int):
    """Build a 3840x2160 image-only PPT background from a clean portrait frame.

    The complete vertical artwork stays on the left.  The right teaching panel
    is intentionally free of baked semantic text so PowerPoint can place
    editable native text boxes above this background.
    """
    if portrait.size != (design.SIZE[0], design.SIZE[1]):
        raise ValueError(
            f"PPT 底图需要完整竖版画面 {design.SIZE[0]}x{design.SIZE[1]}，"
            f"实际为 {portrait.width}x{portrait.height}"
        )
    width, height = 3840, 2160
    theme = palette(portrait)
    canvas = Image.new("RGB", (width, height), theme["canvas"])
    pen = ImageDraw.Draw(canvas)
    art_width = 1216
    fitted = portrait.convert("RGB").resize(
        (art_width, height), Image.Resampling.LANCZOS
    )
    canvas.paste(fitted, (0, 0))
    pen.rectangle((art_width, 0, art_width + 8, height), fill=theme["accent"])
    pen.rectangle((0, 0, art_width - 1, height - 1), outline=theme["border"], width=8)
    # Decorative panel only.  All titles, shot labels, teaching text, and key
    # emphasis are added as editable PowerPoint objects.
    pen.rounded_rectangle(
        (1320, 76, 3760, 2084),
        radius=24,
        fill=theme["panel"],
        outline=theme["border"],
        width=8,
    )
    pen.rounded_rectangle(
        (1364, 120, 3716, 2040),
        radius=16,
        outline=theme["border"],
        width=4,
    )
    pen.line((1512, 420, 3568, 420), fill=theme["border"], width=5)
    pen.line((1512, 1640, 3568, 1640), fill=theme["border"], width=5)
    return canvas, theme


def contact_sheet(
    images,
    labels,
    title: str,
    path: Path,
    *,
    thumb=(384, 216),
    columns=4,
):
    """Write a clean labelled contact sheet without changing source images."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not images:
        raise ValueError("分镜拼图至少需要一张图片")
    columns = max(1, min(int(columns), len(images)))
    gap, margin, header, footer = 22, 40, 112, 62
    cell_w = thumb[0]
    cell_h = thumb[1] + 76
    rows = math.ceil(len(images) / columns)
    width = margin * 2 + columns * cell_w + (columns - 1) * gap
    height = header + rows * cell_h + (rows - 1) * gap + footer + margin
    dark = palette(images[0])["mode"] == "dark"
    background = "#0b171a" if dark else PAPER_LIGHT
    foreground = WHITE if dark else INK
    muted = "#d6c49d" if dark else BROWN
    border = "#876b3c" if dark else "#8f7653"
    canvas = Image.new("RGB", (width, height), background)
    pen = ImageDraw.Draw(canvas)
    pen.rectangle((14, 14, width - 15, height - 15), outline=border, width=3)
    family = _serif(44)
    try:
        title_box = family.getbbox(title)
        title_h = max(1, title_box[3] - title_box[1])
        if pen.textlength(title, font=family) > width - margin * 2:
            family = _serif(34)
        pen.text(
            (width / 2, 58),
            title,
            font=family,
            fill=foreground,
            anchor="mm",
        )
    except (AttributeError, OSError):
        _paste_text(canvas, title, width / 2, 58, 44, foreground, width - 100, serif=True)
    for index, image in enumerate(images):
        col, row = index % columns, index // columns
        left = margin + col * (cell_w + gap)
        top = header + row * (cell_h + gap)
        preview = image.convert("RGB").copy()
        preview.thumbnail(thumb, Image.Resampling.LANCZOS)
        px = round(left + (cell_w - preview.width) / 2)
        py = round(top + (thumb[1] - preview.height) / 2)
        canvas.paste(preview, (px, py))
        pen.rectangle(
            (px - 2, py - 2, px + preview.width + 1, py + preview.height + 1),
            outline=border,
            width=2,
        )
        label = labels[index] if index < len(labels) else ""
        _paste_text(
            canvas,
            label,
            left + cell_w / 2,
            top + thumb[1] + 31,
            26,
            muted if label else background,
            cell_w,
        )
    canvas.save(path, quality=93, subsampling=0)
    return path


def cover(image: Image.Image, project: dict, path: Path):
    """Save a 16:9 cover derived from a clean landscape frame."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    poster = image.convert("RGB").resize(SIZE, Image.Resampling.LANCZOS)
    theme = palette(poster)
    shade = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    pen = ImageDraw.Draw(shade)
    pen.rounded_rectangle(
        (56, 704, 1268, 1016),
        radius=12,
        fill=(9, 19, 21, 228),
        outline=(*_rgb(GOLD), 255),
        width=4,
    )
    poster.paste(shade, (0, 0), shade)
    _paste_text(
        poster,
        project.get("title", ""),
        662,
        786,
        72,
        BRIGHT_GOLD,
        1110,
        serif=True,
    )
    line = project.get("cover_line") or project.get("description", "")
    _paste_text(poster, line, 662, 902, 35, WHITE, 1110)
    poster.save(path, quality=95, subsampling=0)
    return theme


def _rgb(value: str):
    value = value.lstrip("#")
    return tuple(int(value[index : index + 2], 16) for index in (0, 2, 4))
