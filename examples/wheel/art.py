"""Original cut-paper racing illustration. All angles run clockwise from 12 o'clock."""

from functools import lru_cache
from math import cos, radians, sin

import aggdraw
from PIL import Image, ImageDraw

from engine.design import GOLD, INK, PAPER, RED, SEA, SIZE, ease, paste, title
from engine.motion import reveal

RUBBER, STEEL, FOG = "#0b1324", "#53647a", "#acc8ca"


def point(x, y, radius, angle):
    angle = radians(angle)
    return round(x + sin(angle) * radius), round(y - cos(angle) * radius)


def circle(pen, x, y, r, color):
    pen.ellipse((x - r, y - r, x + r, y + r), color)


@lru_cache(maxsize=48)
def tire(d, angle=0, red=-1, yellow=-1):
    # Twelve indistinguishable spokes; no asymmetric details on the tire.
    s = min(3, max(1, 1160 // d))
    img = Image.new("RGBA", (s * d, s * d))
    pen = ImageDraw.Draw(img)
    r = d * s / 2
    for ratio, color in [
        (1, RUBBER),
        (0.96, INK),
        (0.94, RUBBER),
        (0.87, INK),
        (0.85, RUBBER),
        (0.787, PAPER),
        (0.76, STEEL),
        (0.71, RUBBER),
        (0.60, INK),
        (0.55, RUBBER),
    ]:
        circle(pen, r, r, r * ratio, color)
    for i in range(12):
        a = angle + 30 * i
        color = RED if i == red else GOLD if i == yellow else PAPER

        def blade(start, end, shade, angle=a):
            points = [
                point(r, r, r * ratio, angle + offset)
                for ratio, offset in (
                    (0.12, -13),
                    (0.46, start),
                    (0.745, start * 1.2),
                    (0.745, end * 1.2),
                    (0.46, end),
                    (0.12, 13),
                )
            ]
            pen.polygon(points, shade)

        blade(-5, 5, color)
        if i not in (red, yellow):
            blade(2, 5, FOG)
        circle(pen, *point(r, r, 0.27 * r, a), 0.019 * r, STEEL)
    for ratio, color in [
        (0.21, STEEL),
        (0.185, PAPER),
        (0.147, INK),
        (0.081, RED),
        (0.048, RUBBER),
    ]:
        circle(pen, r, r, r * ratio, color)
    return img.resize((d, d), Image.Resampling.LANCZOS) if s > 1 else img


@lru_cache(maxsize=3)
def chassis(scale):
    # Base drawing is 1000 by 380. The axle centres are (204, 267) and (795, 267).
    img = Image.new("RGBA", (round(1000 * scale), round(380 * scale)))
    g = aggdraw.Draw(img)
    g.settransform((scale, 0, 0, 0, scale, 0))

    def shape(path, color):
        g.symbol((0, 0), aggdraw.Symbol(path), aggdraw.Brush(color))

    shape(
        "M20 230 L32 131 L5 98 L126 98 L141 122 L201 112 L330 45 Q460 9 582 53 L725 149 L893 176 Q960 187 971 230 L986 299 L41 299 Z",
        RUBBER,
    )
    shape(
        "M29 221 L37 142 L159 118 L311 51 Q380 19 545 36 Q575 40 620 72 L738 145 L903 173 Q963 186 974 245 L980 281 L28 277 Z",
        RED,
    )
    shape(
        "M28 233 L31 204 L142 138 L311 61 Q407 20 552 45 Q567 45 615 78 L720 148 L880 176 L532 166 L354 174 L260 195 Z",
        PAPER,
    )
    shape("M82 167 L275 91 L310 102 L192 163 Z", RED)
    shape("M10 101 L139 101 L150 115 L26 121 Z", RED)
    shape("M189 146 L333 61 Q394 39 542 53 Q564 54 587 71 L695 146 Z", INK)
    shape("M245 133 L339 67 L374 62 L335 134 Z", STEEL)
    shape("M387 62 L532 61 L579 75 L641 127 L374 130 Z", "#244255")
    shape("M385 65 L492 65 L417 118 L365 124 Z", "#659292")
    shape("M555 62 L581 76 L650 128 L630 128 Z", "#a6d1ce")
    shape("M272 135 L353 72 L303 134 Z", INK)
    # Driver's helmet, mirror, cockpit and door seams.
    shape("M464 132 L465 106 Q478 72 510 93 L529 128 Z", PAPER)
    shape("M490 108 L517 104 L527 116 L493 119 Z", RUBBER)
    shape("M610 125 L615 110 L642 107 L648 128 L632 132 L629 146 L618 146 L622 131 Z", RED)
    shape("M31 186 L143 176 L143 250 L29 245 Z", RUBBER)
    shape("M27 177 L134 170 L128 198 L25 197 Z", "#b41f1d")
    shape("M826 183 L943 196 L965 223 L880 215 Z", INK)
    shape("M855 188 L931 199 L949 214 L883 209 Z", GOLD)
    shape("M935 237 L984 236 L989 262 L930 268 Z", INK)
    shape("M974 241 L988 241 L989 252 L973 252 Z", PAPER)
    shape("M293 245 L684 239 L668 280 L299 281 Z", "#9d2724")
    shape("M298 254 L680 247 L675 261 L304 270 Z", PAPER)
    shape("M353 162 L602 159 L568 169 L363 176 Z", INK)
    shape("M607 159 L613 159 L613 253 L604 253 Z", "#b72f26")
    shape("M203 274 L225 272 Q251 144 328 187 L360 214 L338 238 L302 276 Z", INK)
    shape("M395 183 L361 243 L382 242 L417 183 Z", GOLD)
    shape("M427 182 L393 242 L405 242 L439 182 Z", PAPER)
    shape("M559 184 L566 184 L576 233 L568 233 Z", PAPER)
    shape("M574 184 L581 184 L590 233 L582 233 Z", PAPER)
    shape("M38 278 L982 272 L993 293 L44 303 Z", RUBBER)
    g.flush()
    p = ImageDraw.Draw(img)
    for x in (204, 795):
        p.pieslice(((x - 113) * scale, 154 * scale, (x + 113) * scale, 380 * scale), 180, 360, RED)
        p.pieslice(
            ((x - 108) * scale, 159 * scale, (x + 108) * scale, 375 * scale), 180, 360, RUBBER
        )
    circle(p, 492 * scale, 207 * scale, 65 * scale, PAPER)
    title(img, "12", 491 * scale, 206 * scale, round(77 * scale), INK, round(109 * scale))
    return img


@lru_cache(maxsize=1)
def coast():
    sky = Image.new("RGB", SIZE, "#86d4ce")
    p = ImageDraw.Draw(sky)
    circle(p, 803, 706, 306, "#ffda69")
    for i in range(9):
        y = 680 + 32 * i
        p.rectangle((400, y, 1080, y + 2 + i * 2), "#86d4ce")
    for x, y, w in [
        (686, 282, 225),
        (766, 305, 383),
        (-18, 660, 440),
        (80, 676, 600),
        (730, 809, 405),
    ]:
        p.polygon([(x, y), (x + w * 0.77, y - 15), (x + w, y)], PAPER)
    # Three layers of coastal cliffs, the distant ocean, then the roadside.
    p.polygon(
        [
            (0, 705),
            (239, 668),
            (392, 753),
            (601, 802),
            (853, 780),
            (1080, 813),
            (1080, 990),
            (0, 990),
        ],
        "#53a5ab",
    )
    p.polygon(
        [(0, 779), (205, 725), (384, 780), (505, 783), (636, 839), (810, 876), (0, 901)], "#23637c"
    )
    p.polygon([(0, 765), (180, 811), (330, 799), (594, 895), (0, 932)], "#22415b")
    p.rectangle((0, 890, 1080, 1190), "#3c99a5")
    for i in range(22):
        y = 894 + 6 * i
        x = 816 + int(58 * sin(i * 4.7))
        length = (20 if i % 3 == 0 else 72) + i * 2
        p.rectangle((x - length, y, x + length, y + 3), PAPER)
    p.rectangle((0, 1037, 1080, 1920), INK)
    p.rectangle((0, 1036, 1080, 1110), "#557284")
    p.rectangle((0, 1044, 1080, 1049), PAPER)
    p.rectangle((0, 1110, 1080, 1118), RUBBER)
    p.rectangle((0, 1259, 1080, 1267), PAPER)
    p.polygon([(0, 1700), (1080, 1634), (1080, 1920), (0, 1920)], "#0e1728")
    for i in range(16):
        p.polygon(
            [
                (i * 120 - 280, 1760),
                (i * 120 - 190, 1753),
                (i * 120 - 330, 1920),
                (i * 120 - 423, 1920),
            ],
            "#202e46",
        )
    return sky


def race(frame_index, k, scene):
    img = coast().copy()
    p = ImageDraw.Draw(img)
    for y, w, color in [
        (954, 238, PAPER),
        (1005, 158, SEA),
        (1056, 128, INK),
        (1276, 520, GOLD),
        (1600, 373, "#40536b"),
    ]:
        for j in range(5):
            x = j * 619 - 650
            p.polygon([(x, y), (x + w, y), (x + w - 14, y + 16), (x - 14, y + 16)], color)
    close = scene in ("close", "still")
    stopped = scene in ("running", "still")
    step = 30 if stopped else 27
    scale = 2.85 if close else 1
    cx = 510 if close else 506
    cy = 996 if close else 1120
    dx = round(cx - (795 if close else 500) * scale)
    dy = round(cy - 267 * scale)
    p.ellipse((dx, cy + 70 * scale, dx + 1000 * scale, cy + 108 * scale), RUBBER)
    body = chassis(scale)
    img.paste(body, (dx, dy), body)
    for x in (204, 795):
        paste(img, tire(round(199 * scale), (frame_index * step) % 30), dx + x * scale, cy)
    if close:
        s = "停了？" if stopped else "倒转？"
        title(img, s, 511, 419, 228, INK)
        if not stopped:
            arc_arrow(p, cx, cy, 335, 50, -95 * ease((k + 1) / 30), INK, 25)
            arc_arrow(p, cx, cy, 335, 50, -95 * ease((k + 1) / 30), GOLD, 15)
    else:
        title(img, "车还在跑" if stopped else "倒转的", 421, 336, 197, INK, 722)
        if not stopped:
            title(img, "车轮", 358, 550, 227, PAPER, 719)
            title(img, "车轮", 348, 539, 227, RED, 719)
    return img


def arc_arrow(p, x, y, radius, a, b, color, width):
    pts = [point(x, y, radius, a + (b - a) * i / 60) for i in range(61)]
    p.line(pts, fill=color, width=width, joint="curve")
    direction = b + (90 if b > a else -90)
    p.polygon(
        [
            point(*pts[-1], width * 2.4, direction),
            point(*pts[-1], width * 1.6, b),
            point(*pts[-1], width * 1.6, b + 180),
        ],
        color,
    )


@lru_cache(maxsize=2)
def stock(dark):
    board = Image.new("RGB", SIZE, INK if dark else PAPER)
    p = ImageDraw.Draw(board)
    for i in range(20, 1920, 64):
        shade = "#223049" if dark else "#eddcb9"
        p.line((i, 0, i, 1920), shade, 2)
        p.line((0, i, 1080, i), shade, 2)
    for i in range(20, 1080, 256):
        for j in range(20, 1920, 256):
            circle(p, i, j, 4, "#35425b" if dark else "#decca7")
    return board


def strip(k, cut):
    img = stock(False).copy()
    title(img, "逐帧拆开", 525, 337, 180, INK, 902)
    p = ImageDraw.Draw(img)
    focus = reveal(cut, k, span=18)
    for y in (663, 1159):
        p.rectangle((0, y - 245, 1080, y + 245), RUBBER)
        for i in range(-1, 19):
            x = 63 * i
            for z in [y - 216, y + 216]:
                p.rounded_rectangle((x, z - 12, x + 34, z + 12), 3, PAPER)
        for i, x in enumerate((290, 790)):
            p.rectangle((x - 195, y - 187, x + 195, y + 187), RED if y == 663 else SEA)
            angle = (-3 * (i + (0 if y == 663 else 3))) % 30
            paste(img, tire(322, angle), x, y)
            active = i == (1 if y == 663 else 0)
            if active and focus > 0.01:
                width = max(1, round(14 * focus))
                p.rectangle(
                    (x - 205, y - 197, x + 205, y + 197),
                    outline=GOLD,
                    width=width,
                )
    return img


def compare(k, cut):
    img = stock(True).copy()
    p = ImageDraw.Draw(img)
    title(img, "认错了？", 520, 336, 191, PAPER, 900)
    for j in range(2):
        x = 277 + j * 506
        p.rectangle((x - 242, 558, x + 242, 1244), PAPER if not j else SEA)
        angle = -3 * j
        paste(img, tire(451, angle, 0 if not j else -1, 0 if j else -1), x, 859)
        px, py = point(x, 859, 257, angle)
        circle(p, px, py, 22, INK)
        circle(p, px, py, 12, RED if not j else GOLD)
        title(img, "下一帧" if j else "前一帧", x, 1159, 73, INK, 342)
    focus = reveal(cut, k, span=20)
    if focus > 0.01:
        x = 287 + round(464 * focus)
        p.line((287, 531, x, 531), GOLD, 7)
        circle(p, x, 531, 13, GOLD)
    return img


def guide(pen, x, y, r, angle, color):
    for distance in range(104, r, 33):
        pen.line((point(x, y, distance, angle), point(x, y, distance + 17, angle)), color, 5)


def diagram(name, k, progress, cut):
    dark = name in ("reverse", "alias", "exact")
    img = stock(dark).copy()
    pen = ImageDraw.Draw(img)
    x, y, r = 524, 961, 398
    base = PAPER if dark else INK
    # The highlighted spoke starts at 0°. Its predecessor starts at -30°.
    phase = ease((k + 2) / max(12, cut.accent))
    red, yellow, angle = 0, -1, 0
    heading = ""
    if name == "count":
        red = -1
        n = min(12, 1 + int(12 * progress * 1.28))
        heading = f"{n:02} / 12"
    elif name == "gap":
        red, yellow = 1, 0
        heading = "360° ÷ 12"
    elif name == "mark":
        heading = "盯住红线"
    elif name == "advance":
        angle = round(27 * phase)
        heading = f"+{angle}°"
    elif name in ("follow", "delta"):
        angle, yellow = 27, 11
        heading = "后一根" if name == "follow" else "27° − 30°"
    elif name == "reverse":
        red = -1
        angle = (-3 * (k // 4)) % 30
        heading = "−3° / 帧"
    elif name == "alias":
        red = -1
        angle = (-3 * k) % 30
        heading = "时间混叠"
    elif name == "exact":
        angle = round(30 * phase)
        heading = f"+{angle}°"
    else:
        raise ValueError(f"未知镜头 {name}")
    if name in ("gap", "delta"):
        title(img, heading, 520, 214, 77, base, 890)
        title(img, "30°" if name == "gap" else "−3°", 512, 375, 180, RED, 850)
    else:
        # Dynamic counters/angles live below the frozen title band and clear
        # the wheel rim, so the fixed-stage gate never mistakes them for drift.
        dynamic = name in ("count", "advance", "exact")
        heading_y, heading_size = (442, 140) if dynamic else (329, 163)
        title(img, heading, 514, heading_y, heading_size, GOLD if dark else INK, 888)
    for i in range(120):
        a = i * 3
        pen.line(
            (point(x, y, 415, a), point(x, y, 444 if i % 10 == 0 else 427, a)),
            base,
            6 if i % 10 == 0 else 2,
        )
    paste(img, tire(2 * r, angle, red, yellow), x, y)
    if name == "count":
        for j in range(n):
            circle(pen, *point(x, y, 345, 30 * j), 22, GOLD if j == n - 1 else RED)
    elif name in ("reverse", "alias"):
        arc_arrow(pen, x, y, 405, 80, -60 - 120 * progress, SEA, 14)
    else:
        if name in ("advance", "delta", "follow", "exact"):
            guide(pen, x, y, 456, 0, SEA if dark else "#40bac1")
        if name in ("advance", "exact", "gap"):
            a = 30 * ease(k / 29) if name == "gap" else angle
            if a > 3:
                arc_arrow(pen, x, y, 384, 0, a - 2, RED, 12)
        if name in ("follow", "delta"):
            # Highlight the predecessor while keeping the original reference line fixed.
            for a, c in [(0, SEA), (-3, GOLD)]:
                pos = point(x, y, 390, a)
                circle(pen, *pos, 9, c)
            dot = point(x, y, 254, -3)
            focus = reveal(cut, k, span=16)
            circle(pen, *dot, 40 + round(12 * focus), INK)
            circle(pen, *dot, 30 + round(9 * focus), GOLD)
        if name == "mark":
            circle(pen, x, y - 335, 20 + round(6 * reveal(cut, k, span=16)), RED)
    return img


def frame(cut, k):
    name = cut.shot["scene"]
    progress = k / max(1, cut.length - 1)
    if name in ("drive", "close", "running", "still"):
        return race(cut.start + k, k, name)
    if name == "film":
        return strip(k, cut)
    if name == "compare":
        return compare(k, cut)
    return diagram(name, k, progress, cut)
