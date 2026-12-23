"""General drawing tools for the built-in Hand-Drawn Parchment style.

The ``paper`` style is content-neutral: it supplies a warm parchment surface, ink-like
linework, vermilion emphasis, labels, panels, and local-motion helpers.
Project artwork decides which objects and teaching scenes to draw.
"""

from functools import lru_cache
from math import atan2, cos, pi, sin
from pathlib import Path
from random import Random

import aggdraw
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = 1080, 1920
PAPER = "#ead8b4"
PAPER_LIGHT = "#f4e7ca"
PAPER_DARK = "#cdb58b"
INK = "#29251f"
BROWN = "#594934"
FADED = "#8f7b60"
RED = "#aa392f"
RED_LIGHT = "#c96852"
BLUE = "#416b72"
GREEN = "#617354"
GOLD = "#c28a32"
WHITE = "#fff7e6"

SKILL_ROOT = Path(__file__).resolve().parents[1]
SERIF_FONTS = (
    SKILL_ROOT / ".cache/serif.ttf",
    Path("C:/Windows/Fonts/NotoSerifSC-VF.ttf"),
    Path("C:/Windows/Fonts/simsun.ttc"),
    Path("/System/Library/Fonts/Supplemental/Songti.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"),
)
SANS_FONTS = (
    SKILL_ROOT / ".cache/NotoSansSC.ttf",
    Path("C:/Windows/Fonts/NotoSansSC-VF.ttf"),
    Path("C:/Windows/Fonts/msyhbd.ttc"),
    Path("/System/Library/Fonts/PingFang.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
)


def ease(value):
    """Clamp and ease a normalized animation value."""
    value = min(1.0, max(0.0, value))
    return 1 - (1 - value) ** 3


@lru_cache(maxsize=64)
def font(size, serif=False, bold=True):
    choices = SERIF_FONTS if serif else SANS_FONTS
    for path in choices:
        if path.is_file():
            face = ImageFont.truetype(str(path), size)
            if "VF" in path.name or path.name == "NotoSansSC.ttf":
                try:
                    face.set_variation_by_axes([800 if bold else 520])
                except (OSError, ValueError):
                    pass
            return face
    raise ValueError("No usable Chinese font found; run python tools/font.py")


@lru_cache(maxsize=512)
def text_sprite(
    value,
    size,
    color,
    serif=False,
    bold=True,
    stroke=0,
    max_width=920,
):
    max_width = max(1, int(max_width))
    face = font(size, serif, bold)
    box = face.getbbox(value, stroke_width=stroke)
    pad = 10 + stroke
    layer = Image.new(
        "RGBA",
        (max(1, box[2] - box[0] + pad * 2), max(1, box[3] - box[1] + pad * 2)),
        (0, 0, 0, 0),
    )
    pen = ImageDraw.Draw(layer)
    pen.text(
        (pad - box[0], pad - box[1]),
        value,
        font=face,
        fill=color,
        stroke_width=stroke,
        stroke_fill=color,
    )
    if layer.width > max_width:
        layer = layer.resize(
            (max_width, max(1, round(layer.height * max_width / layer.width))),
            Image.Resampling.LANCZOS,
        )
    return layer


def put_text(
    img,
    value,
    x,
    y,
    size,
    color=INK,
    serif=False,
    bold=True,
    stroke=0,
    max_width=920,
):
    sprite = text_sprite(value, size, color, serif, bold, stroke, max_width)
    img.paste(sprite, (round(x - sprite.width / 2), round(y - sprite.height / 2)), sprite)


def badge(
    img,
    value,
    x,
    y,
    width,
    height,
    fill=PAPER_LIGHT,
    outline=INK,
    color=INK,
    size=30,
    radius=8,
    line_width=4,
):
    pen = ImageDraw.Draw(img)
    box = (
        round(x - width / 2),
        round(y - height / 2),
        round(x + width / 2),
        round(y + height / 2),
    )
    pen.rounded_rectangle(box, radius, fill=fill, outline=outline, width=line_width)
    put_text(img, value, x, y - 1, size, color, max_width=width - 20)


def info_plate(
    img,
    title,
    subtitle,
    x,
    y,
    width,
    height,
    color=INK,
    fill=PAPER_LIGHT,
):
    pen = ImageDraw.Draw(img)
    pen.rounded_rectangle(
        (x - width / 2, y - height / 2, x + width / 2, y + height / 2),
        8,
        fill=fill,
        outline=color,
        width=4,
    )
    put_text(
        img,
        title,
        x,
        y - height * 0.17,
        min(38, height * 0.34),
        color,
        serif=True,
        max_width=width - 28,
    )
    put_text(
        img,
        subtitle,
        x,
        y + height * 0.24,
        min(26, height * 0.21),
        BROWN,
        max_width=width - 28,
    )


@lru_cache(maxsize=1)
def paper():
    """Return the 1080x1920 warm, fibrous engineering-paper background."""
    width, height = SIZE
    rng = np.random.default_rng(81016)
    base = np.empty((height, width, 3), dtype=np.float32)
    base[:] = (234, 216, 180)
    grain = rng.normal(0, 3.8, (height, width, 1)).astype(np.float32)
    low = rng.normal(0, 1, (height // 36 + 1, width // 36 + 1)).astype(np.float32)
    low_img = Image.fromarray(np.uint8(np.clip(low * 46 + 128, 0, 255))).resize(
        SIZE, Image.Resampling.BICUBIC
    )
    cloud = ((np.asarray(low_img, dtype=np.float32) - 128) / 46 * 4.4)[..., None]
    arr = np.clip(base + grain + cloud, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB").convert("RGBA")

    stains = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    stain_pen = ImageDraw.Draw(stains)
    random = Random(1008)
    for _ in range(16):
        x, y = random.randrange(-80, width + 80), random.randrange(-80, height + 80)
        rx, ry = random.randrange(95, 310), random.randrange(75, 250)
        stain_pen.ellipse(
            (x - rx, y - ry, x + rx, y + ry),
            fill=(120, 88, 48, random.randrange(7, 14)),
        )
    stained = Image.alpha_composite(img, stains.filter(ImageFilter.GaussianBlur(44)))

    grid = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    pen = ImageDraw.Draw(grid)
    for x in range(24, width, 74):
        pen.line((x, 0, x, height), fill=(83, 67, 45, 12), width=1)
    for y in range(24, height, 74):
        pen.line((0, y, width, y), fill=(83, 67, 45, 12), width=1)
    random = Random(4102)
    for _ in range(170):
        x, y = random.randrange(width), random.randrange(height)
        length = random.randrange(8, 40)
        angle = random.random() * pi
        pen.line(
            (x, y, x + cos(angle) * length, y + sin(angle) * length),
            fill=(78, 61, 40, random.randrange(8, 20)),
            width=1,
        )
    img = Image.alpha_composite(stained, grid).convert("RGB")

    pen = ImageDraw.Draw(img)
    pen.rectangle((36, 36, 1044, 1884), outline=INK, width=4)
    pen.rectangle((47, 47, 1033, 1873), outline=BROWN, width=1)
    for x, y, sx, sy in (
        (36, 36, 1, 1),
        (1044, 36, -1, 1),
        (36, 1884, 1, -1),
        (1044, 1884, -1, -1),
    ):
        pen.line((x + sx * 20, y, x + sx * 20, y + sy * 20), INK, 5)
        pen.line((x, y + sy * 20, x + sx * 20, y + sy * 20), INK, 5)
    for y in (322, 1452):
        pen.line((64, y, 96, y), FADED, 2)
        pen.line((984, y, 1016, y), FADED, 2)
    return img


def hand_points(points, seed=1, jitter=1.1, step=28):
    """Subdivide a polyline and add deterministic hand-drawn wobble."""
    result = []
    for index, (start, end) in enumerate(zip(points, points[1:])):
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = max(1.0, (dx * dx + dy * dy) ** 0.5)
        count = max(1, round(length / step))
        nx, ny = -dy / length, dx / length
        for i in range(count):
            t = i / count
            wobble = sin((seed * 5.9 + index * 4.7 + i * 2.3) * 1.13) * jitter
            result.append(
                (
                    start[0] + dx * t + nx * wobble,
                    start[1] + dy * t + ny * wobble,
                )
            )
    result.append(points[-1])
    return result


def hand_line(pen, points, fill=INK, width=5, seed=1, jitter=1.0, closed=False):
    if closed:
        points = list(points) + [points[0]]
    pen.line(hand_points(points, seed, jitter), fill=fill, width=width, joint="curve")


def hand_circle(pen, x, y, rx, ry, fill=RED, width=6, seed=1, wobble=4.0):
    points = []
    for i in range(72):
        angle = 2 * pi * i / 72
        drift = sin(i * 1.7 + seed) * wobble + cos(i * 3.1 + seed) * wobble * 0.35
        points.append((x + cos(angle) * (rx + drift), y + sin(angle) * (ry + drift)))
    pen.line(points + [points[0]], fill=fill, width=width, joint="curve")


def arrow(
    pen,
    x1,
    y1,
    x2,
    y2,
    color=INK,
    width=6,
    head=23,
    dashed=False,
    progress=1.0,
    seed=0,
):
    """Draw a hand-inked arrow, optionally revealed by progress."""
    progress = min(1.0, max(0.0, progress))
    if progress <= 0.01:
        return
    ex = x1 + (x2 - x1) * progress
    ey = y1 + (y2 - y1) * progress
    angle = atan2(ey - y1, ex - x1)
    body_end_x = ex - cos(angle) * head * 0.72
    body_end_y = ey - sin(angle) * head * 0.72
    if dashed:
        dx, dy = body_end_x - x1, body_end_y - y1
        length = max(1.0, (dx * dx + dy * dy) ** 0.5)
        ux, uy = dx / length, dy / length
        at = 0.0
        while at < length:
            stop = min(length, at + 19)
            pen.line(
                (x1 + ux * at, y1 + uy * at, x1 + ux * stop, y1 + uy * stop),
                fill=color,
                width=width,
            )
            at += 33
    else:
        hand_line(
            pen,
            [(x1, y1), (body_end_x, body_end_y)],
            color,
            width,
            seed,
            jitter=0.75,
        )
    pen.polygon(
        [
            (ex, ey),
            (ex - cos(angle - 0.60) * head, ey - sin(angle - 0.60) * head),
            (ex - cos(angle + 0.60) * head, ey - sin(angle + 0.60) * head),
        ],
        color,
    )


def agg_polyline(img, points, color, width, closed=False):
    graphics = aggdraw.Draw(img)
    path = aggdraw.Path()
    path.moveto(points[0][0], points[0][1])
    for x, y in points[1:]:
        path.lineto(x, y)
    if closed:
        path.close()
    graphics.path(path, None, aggdraw.Pen(color, width))
    graphics.flush()


def agg_polygon(img, points, fill="#d9c59c", outline=INK, width=7):
    graphics = aggdraw.Draw(img)
    path = aggdraw.Path()
    path.moveto(points[0][0], points[0][1])
    for x, y in points[1:]:
        path.lineto(x, y)
    path.close()
    graphics.path(path, aggdraw.Brush(fill), aggdraw.Pen(outline, width))
    graphics.flush()


def point_on_path(points, t):
    """Return the point at normalized distance t along a polyline."""
    lengths = []
    total = 0.0
    for start, end in zip(points, points[1:]):
        length = ((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** 0.5
        lengths.append(max(1e-6, length))
        total += length
    distance = (t % 1.0) * total
    for (start, end), length in zip(zip(points, points[1:]), lengths):
        if distance <= length:
            ratio = distance / length
            return (
                start[0] + (end[0] - start[0]) * ratio,
                start[1] + (end[1] - start[1]) * ratio,
            )
        distance -= length
    return points[-1]


def draw_dots(
    pen,
    points,
    k,
    count=10,
    color=RED,
    radius=7,
    speed=0.012,
    closed=False,
):
    """Animate teaching dots along a path without moving the background."""
    if closed:
        points = list(points) + [points[0]]
    for index in range(count):
        t = k * speed + index / count
        x, y = point_on_path(points, t)
        pen.ellipse(
            (x - radius, y - radius, x + radius, y + radius),
            fill=PAPER_LIGHT,
            outline=color,
            width=3,
        )
        inner = radius * 0.46
        pen.ellipse((x - inner, y - inner, x + inner, y + inner), fill=color)


def cross_out(img, x, y, rx, ry, color=RED, width=10, progress=1.0, seed=5):
    pen = ImageDraw.Draw(img)
    arrow(pen, x - rx, y - ry, x + rx, y + ry, color, width, 27, progress=progress, seed=seed)
    arrow(
        pen,
        x + rx,
        y - ry,
        x - rx,
        y + ry,
        color,
        width,
        27,
        progress=progress,
        seed=seed + 1,
    )


def check_mark(img, points, color=GREEN, width=10, progress=1.0, seed=5):
    """Draw an inked check mark, optionally revealed by progress."""
    progress = min(1.0, max(0.0, progress))
    if progress <= 0.01:
        return
    first, middle, last = points
    pen = ImageDraw.Draw(img)
    if progress <= 0.5:
        ratio = progress / 0.5
        end = (
            first[0] + (middle[0] - first[0]) * ratio,
            first[1] + (middle[1] - first[1]) * ratio,
        )
        hand_line(pen, [first, end], color, width, seed, jitter=0.45)
        return
    ratio = (progress - 0.5) / 0.5
    hand_line(pen, [first, middle], color, width, seed, jitter=0.45)
    end = (
        middle[0] + (last[0] - middle[0]) * ratio,
        middle[1] + (last[1] - middle[1]) * ratio,
    )
    hand_line(pen, [middle, end], color, width, seed + 1, jitter=0.45)


def heading(img, value, y=270, sub=None):
    put_text(img, value, 540, y, 64, INK, serif=True, max_width=920)
    pen = ImageDraw.Draw(img)
    hand_line(pen, [(385, y + 55), (695, y + 55)], RED, 6, seed=17, jitter=1.4)
    if sub:
        put_text(img, sub, 540, y + 96, 30, BROWN, max_width=900)


def corner_note(img, text, x=92, y=1360):
    sprite = text_sprite(text, 23, FADED, False, True, 0, 800)
    img.paste(sprite, (round(x), round(y - sprite.height / 2)), sprite)
    pen = ImageDraw.Draw(img)
    pen.line((x - 32, y + 2, x - 10, y + 2), fill=FADED, width=3)


def node(pen, x, y, radius=12, color=RED):
    pen.ellipse(
        (x - radius, y - radius, x + radius, y + radius),
        fill=PAPER_LIGHT,
        outline=color,
        width=5,
    )
    pen.ellipse((x - 4, y - 4, x + 4, y + 4), fill=color)


def panel_box(img, box, outline=BROWN):
    pen = ImageDraw.Draw(img)
    left, top, right, bottom = box
    pen.rounded_rectangle(box, 8, fill=PAPER_LIGHT, outline=outline, width=4)
    for x, y, sx, sy in (
        (left + 14, top, 1, 1),
        (right - 14, top, 1, 1),
        (left + 14, bottom, 1, -1),
        (right - 14, bottom, 1, -1),
    ):
        pen.line((x, y, x, y + sy * 18), fill=RED, width=3)
