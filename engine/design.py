"""Vertical typography, shared by footage and animated scenes."""

import math
import os
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SIZE = 1080, 1920
INK, PAPER, RED, GOLD, SEA = "#121e33", "#fff0cb", "#fc4627", "#ffda36", "#55cec6"
ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=32)
def font(size):
    candidates = [
        os.getenv("SNAPCUT_FONT"),
        ROOT / ".cache/NotoSansSC.ttf",
        "C:/Windows/Fonts/msyhbd.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ]
    for path in candidates:
        if path and Path(path).is_file():
            face = ImageFont.truetype(str(path), size)
            if Path(path).name == "NotoSansSC.ttf":
                face.set_variation_by_axes([900])
            return face
    raise ValueError("请运行 python tools/font.py 或设置 SNAPCUT_FONT 为中文粗体字体路径")


@lru_cache(maxsize=96)
def label(s, size, color, width=990, slant=0):
    face = font(size)
    box = face.getbbox(s)
    layer = Image.new("RGBA", (box[2] - box[0] + 8, box[3] - box[1] + 8))
    ImageDraw.Draw(layer).text((4 - box[0], 4 - box[1]), s, font=face, fill=color)
    if slant:
        dx = int(slant * layer.height)
        layer = layer.transform(
            (layer.width + dx, layer.height),
            Image.Transform.AFFINE,
            (1, slant, -dx, 0, 1, 0),
            Image.Resampling.BICUBIC,
        )
    if layer.width > width:
        layer = layer.resize(
            (width, round(layer.height * width / layer.width)), Image.Resampling.LANCZOS
        )
    return layer


def paste(img, detail, x, y):
    img.paste(detail, (round(x - detail.width / 2), round(y - detail.height / 2)), detail)


def title(img, s, x, y, size, color, width=980, slant=0.13):
    paste(img, label(s, size, color, width, slant), x, y)


def ease(t):
    return 1 - (1 - min(1, max(0, t))) ** 3


@lru_cache(maxsize=64)
def words(text, key, active):
    # Fit the full phrase, keeping space on the right for mobile player controls.
    face = font(78)
    pad = 13
    pre, _, post = text.partition(key) if key else (text, "", "")
    parts = pre, key, post
    lengths = [face.getlength(s) for s in parts]
    layer = Image.new("RGBA", (math.ceil(sum(lengths)) + 6 * pad, 158))
    pen = ImageDraw.Draw(layer)
    x = 2 * pad
    for i, (s, length) in enumerate(zip(parts, lengths)):
        if not s:
            continue
        if i == 1:
            x += pad
            c = GOLD if active else PAPER
            pen.rounded_rectangle((x - 10, 29, x + length + 10, 133), 10, fill=c)
            pen.text((x, 76), s, anchor="lm", font=face, fill=INK)
            x += pad
        else:
            pen.text((x, 80), s, anchor="lm", font=face, fill=INK, stroke_width=8)
            pen.text(
                (x, 75), s, anchor="lm", font=face, fill="white", stroke_width=4, stroke_fill=INK
            )
        x += length
    if layer.width > 940:
        layer = layer.resize(
            (940, round(940 * layer.height / layer.width)), Image.Resampling.LANCZOS
        )
    return layer


def caption(img, cut, k):
    distance = k - cut.accent
    sub = words(cut.shot["text"], cut.shot.get("key", ""), distance >= 0)
    pop = math.sin(math.pi * distance / 7) if 0 < distance < 7 else 0
    if pop:
        sub = sub.resize(
            (round(sub.width * (1 + 0.04 * pop)), round(sub.height * (1 + 0.04 * pop))),
            Image.Resampling.BICUBIC,
        )
    paste(img, sub, 508, 1460 + 32 * (1 - ease(k / 6)) - 6 * pop)


def card(shot, progress):
    """A short typeset cutaway when an episode has no asset at this point."""
    img = Image.new("RGB", SIZE, INK)
    pen = ImageDraw.Draw(img)
    for i in range(-6, 18):
        y = i * 150
        pen.line((0, y, 1080, y - 420), "#1b3345", 4)
    pen.rectangle((110, 675, 110 + round(810 * ease(progress * 2)), 687), RED)
    title(img, shot.get("headline") or shot.get("key") or shot["text"], 524, 935, 292, GOLD, 900)
    return img
