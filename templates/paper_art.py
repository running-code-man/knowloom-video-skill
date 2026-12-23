"""Starter artwork for the Hand-Drawn Parchment (``paper``) style.

Keep the camera fixed and animate only the teaching action. Replace the two
starter scenes with drawings for your own topic, using the general tools from
styles.paper. Every frame must return a 1080x1920 RGB image.
"""

from PIL import ImageDraw

from engine.motion import reveal
from styles.paper import (
    BLUE,
    BROWN,
    GREEN,
    INK,
    PAPER_LIGHT,
    RED,
    WHITE,
    arrow,
    badge,
    corner_note,
    draw_dots,
    hand_circle,
    hand_line,
    heading,
    info_plate,
    node,
    paper,
    put_text,
)


def scene_opening(img, k, progress, cut):
    """Replace this drawing with the opening object and action for your topic."""
    heading(img, cut.shot.get("headline", "手绘羊皮纸"), 270, "沿一条清晰线索，看懂关键过程")
    pen = ImageDraw.Draw(img)
    path = [(150, 830), (360, 610), (700, 610), (920, 830)]
    hand_line(pen, path, INK, 8, seed=11, jitter=1.0)
    draw_dots(pen, path, k, count=12, color=RED, radius=8, speed=0.011)
    node(pen, 360, 610, 16, RED)
    node(pen, 700, 610, 16, BLUE)
    focus = reveal(cut, k, span=18)
    arrow(
        pen,
        430,
        980,
        650,
        980,
        RED,
        7,
        25,
        progress=focus,
        seed=12,
    )
    hand_circle(pen, 360, 610, 82, 82, RED, 7, seed=13, wobble=4)
    hand_circle(pen, 700, 610, 82, 82, BLUE, 7, seed=14, wobble=4)
    badge(img, "看现象", 360, 780, 210, 64, outline=RED, color=RED, size=34)
    badge(img, "找原因", 700, 780, 210, 64, outline=BLUE, color=BLUE, size=34)
    info_plate(img, "固定机位", "只让关键部件运动", 540, 1130, 440, 130, color=GREEN)
    corner_note(img, "HAND-DRAWN PARCHMENT  /  FIXED CAMERA", 92, 1350)


def scene_explain(img, k, progress, cut):
    """Replace this diagram with the process, comparison, or mechanism."""
    heading(img, cut.shot.get("headline", "把过程拆开看"), 270, "每一步只改变一个看得见的量")
    pen = ImageDraw.Draw(img)
    xs = (190, 430, 670, 910)
    ys = (690, 910, 690, 910)
    points = list(zip(xs, ys))
    hand_line(pen, points, BROWN, 5, seed=21, jitter=1.0)
    draw_dots(pen, points, k, count=10, color=RED, radius=7, speed=0.012)
    labels = ("输入", "变化", "结果", "验证")
    for index, ((x, y), label) in enumerate(zip(points, labels)):
        active = reveal(cut, k, lead=2, span=12, delay=index * 6) > 0.15
        hand_circle(
            pen,
            x,
            y,
            72,
            72,
            RED if active else BROWN,
            7,
            seed=30 + index,
            wobble=3.5,
        )
        badge(
            img,
            label,
            x,
            y + 120,
            170,
            58,
            fill=PAPER_LIGHT,
            outline=RED if active else BROWN,
            color=RED if active else BROWN,
            size=30,
        )
    arrow(
        pen,
        180,
        1130,
        900,
        1130,
        RED,
        7,
        24,
        progress=reveal(cut, k, span=20, delay=12),
        seed=40,
    )
    put_text(img, "一个变量 → 一个结果", 540, 1240, 35, INK, serif=True, max_width=760)
    corner_note(img, "ONE ACTION  /  ONE VISIBLE RESULT", 92, 1350)


SCENES = {
    "opening": scene_opening,
    "explain": scene_explain,
}


def frame(cut, k):
    name = cut.shot.get("scene")
    if name not in SCENES:
        raise ValueError(f"未知场景 {name}")
    img = paper().copy()
    progress = k / max(1, cut.length - 1)
    SCENES[name](img, k, progress, cut)
    return img
