"""Original paper-engineering explainer about shadows.

Everything is drawn locally with Pillow/aggdraw. The fixed sheet of paper stays
still; only rays, moving dots, the child, and the shadow change inside a shot.
"""

from math import cos, pi, sin

from PIL import ImageDraw

from styles.paper import (
    BLUE,
    BROWN,
    FADED,
    GOLD,
    GREEN,
    INK,
    PAPER_DARK,
    PAPER_LIGHT,
    RED,
    WHITE,
    arrow,
    badge,
    check_mark,
    corner_note,
    cross_out,
    draw_dots,
    ease,
    hand_circle,
    hand_line,
    heading,
    info_plate,
    panel_box,
    paper,
    put_text,
)

SHADOW = "#79684f"
GLASS = "#c9d7cf"


def ground(img, y=1110, left=96, right=984):
    pen = ImageDraw.Draw(img)
    hand_line(pen, [(left, y), (right, y)], INK, 7, seed=301, jitter=0.9)
    for x in range(left + 22, right - 10, 48):
        pen.line((x, y + 15, x + 24, y + 15), fill=FADED, width=3)


def sun(img, x, y, radius=58, pulse=0.0):
    pen = ImageDraw.Draw(img)
    r = radius * (1 + 0.025 * pulse)
    pen.ellipse(
        (x - r, y - r, x + r, y + r),
        fill="#e4bd69",
        outline=INK,
        width=5,
    )
    hand_circle(pen, x, y, r + 10, r + 10, RED, 4, seed=17, wobble=2.5)
    for index in range(10):
        angle = 2 * pi * index / 10 + 0.12
        inner = r + 22
        outer = r + 48 + (8 if index % 2 == 0 else 0)
        pen.line(
            (
                x + cos(angle) * inner,
                y + sin(angle) * inner,
                x + cos(angle) * outer,
                y + sin(angle) * outer,
            ),
            fill=RED,
            width=5,
        )


def torch(img, x, y, scale=1.0):
    """A simple hand torch pointing to the right."""
    pen = ImageDraw.Draw(img)
    s = scale
    pen.rounded_rectangle(
        (x - 88 * s, y - 43 * s, x + 28 * s, y + 43 * s),
        18 * s,
        fill=PAPER_LIGHT,
        outline=INK,
        width=max(4, round(6 * s)),
    )
    pen.polygon(
        [
            (x + 22 * s, y - 43 * s),
            (x + 86 * s, y - 67 * s),
            (x + 86 * s, y + 67 * s),
            (x + 22 * s, y + 43 * s),
        ],
        PAPER_DARK,
    )
    hand_line(
        pen,
        [
            (x + 22 * s, y - 43 * s),
            (x + 86 * s, y - 67 * s),
            (x + 86 * s, y + 67 * s),
            (x + 22 * s, y + 43 * s),
        ],
        INK,
        max(4, round(6 * s)),
        seed=31,
        jitter=0.6,
        closed=True,
    )
    pen.rounded_rectangle(
        (x - 43 * s, y - 22 * s, x + 7 * s, y + 22 * s),
        8 * s,
        fill=RED,
        outline=RED,
    )
    pen.ellipse(
        (x + 54 * s, y - 42 * s, x + 95 * s, y + 42 * s),
        fill=GLASS,
        outline=INK,
        width=max(3, round(4 * s)),
    )


def person(img, x, feet_y, scale=1.0, shadow=False, moving=0.0):
    """Front-facing child icon; shadow=True draws a solid silhouette."""
    pen = ImageDraw.Draw(img)
    s = scale
    fill = SHADOW if shadow else PAPER_LIGHT
    line = SHADOW if shadow else INK
    width = 1 if shadow else max(4, round(5 * s))
    bob = -abs(sin(moving)) * 4 * s if moving else 0
    head_y = feet_y - 264 * s + bob
    head_rx, head_ry = 39 * s, 45 * s
    pen.ellipse(
        (x - head_rx, head_y - head_ry, x + head_rx, head_y + head_ry),
        fill=fill,
        outline=line,
        width=width,
    )
    shoulder = feet_y - 207 * s + bob
    waist = feet_y - 114 * s + bob
    pen.polygon(
        [
            (x - 42 * s, shoulder),
            (x + 42 * s, shoulder),
            (x + 54 * s, waist),
            (x - 54 * s, waist),
        ],
        fill,
    )
    if not shadow:
        hand_line(
            pen,
            [
                (x - 42 * s, shoulder),
                (x - 54 * s, waist),
                (x + 54 * s, waist),
                (x + 42 * s, shoulder),
            ],
            line,
            max(4, round(5 * s)),
            seed=41,
            jitter=0.5,
            closed=True,
        )
        hand_line(
            pen,
            [(x - 42 * s, shoulder), (x - 78 * s, feet_y - 143 * s + bob), (x - 67 * s, feet_y - 84 * s + bob)],
            line,
            max(5, round(7 * s)),
            seed=42,
            jitter=0.5,
        )
        hand_line(
            pen,
            [(x + 42 * s, shoulder), (x + 78 * s, feet_y - 143 * s + bob), (x + 69 * s, feet_y - 84 * s + bob)],
            line,
            max(5, round(7 * s)),
            seed=43,
            jitter=0.5,
        )
        pen.ellipse(
            (x - 69 * s, feet_y - 101 * s + bob, x - 49 * s, feet_y - 70 * s + bob),
            fill=PAPER_LIGHT,
            outline=line,
            width=max(3, round(4 * s)),
        )
        pen.ellipse(
            (x + 49 * s, feet_y - 101 * s + bob, x + 69 * s, feet_y - 70 * s + bob),
            fill=PAPER_LIGHT,
            outline=line,
            width=max(3, round(4 * s)),
        )
        # A red scarf gives the eye one local landmark while the child moves.
        hand_line(
            pen,
            [(x - 34 * s, shoulder + 6 * s), (x + 32 * s, shoulder + 6 * s)],
            RED,
            max(7, round(11 * s)),
            seed=44,
            jitter=0.5,
        )
        pen.polygon(
            [(x + 20 * s, shoulder + 7 * s), (x + 56 * s, shoulder + 35 * s), (x + 31 * s, shoulder + 13 * s)],
            RED,
        )
    leg_top = waist
    pen.polygon(
        [
            (x - 48 * s, leg_top),
            (x - 4 * s, leg_top),
            (x - 16 * s, feet_y),
            (x - 53 * s, feet_y),
        ],
        fill,
    )
    pen.polygon(
        [
            (x + 4 * s, leg_top),
            (x + 48 * s, leg_top),
            (x + 53 * s, feet_y),
            (x + 16 * s, feet_y),
        ],
        fill,
    )
    if not shadow:
        for points, seed in (
            ([(x - 48 * s, leg_top), (x - 53 * s, feet_y), (x - 16 * s, feet_y), (x - 4 * s, leg_top)], 45),
            ([(x + 4 * s, leg_top), (x + 16 * s, feet_y), (x + 53 * s, feet_y), (x + 48 * s, leg_top)], 46),
        ):
            hand_line(
                pen,
                points,
                line,
                max(4, round(5 * s)),
                seed=seed,
                jitter=0.45,
            )
        # Face and pocket are small enough not to compete with the subtitle.
        pen.ellipse((x - 19 * s, head_y - 5 * s, x - 12 * s, head_y + 2 * s), fill=INK)
        pen.ellipse((x + 12 * s, head_y - 5 * s, x + 19 * s, head_y + 2 * s), fill=INK)
        pen.arc(
            (x - 15 * s, head_y + 5 * s, x + 15 * s, head_y + 27 * s),
            start=15,
            end=165,
            fill=INK,
            width=max(3, round(4 * s)),
        )
        hand_line(
            pen,
            [(x - 18 * s, feet_y - 152 * s + bob), (x + 18 * s, feet_y - 152 * s + bob)],
            BROWN,
            max(3, round(4 * s)),
            seed=47,
            jitter=0.3,
        )


def ground_shadow(img, x, feet_y, length, scale=1.0):
    """Project a vertical child onto flat ground as a long silhouette."""
    pen = ImageDraw.Draw(img)
    length = max(30.0, length)
    near_half = 31 * scale
    far_half = 22 * scale
    pen.polygon(
        [
            (x - near_half, feet_y + 13),
            (x + near_half, feet_y + 13),
            (x + length + far_half, feet_y + 3),
            (x + length + far_half, feet_y + 35),
            (x - near_half, feet_y + 35),
        ],
        SHADOW,
    )
    head_x = x + length
    pen.ellipse(
        (
            head_x - 21 * scale,
            feet_y + 3,
            head_x + 35 * scale,
            feet_y + 37,
        ),
        fill=SHADOW,
    )


def ray_path(img, points, k, count=9, speed=0.017, color=GOLD, seed=51):
    pen = ImageDraw.Draw(img)
    hand_line(pen, points, color, 5, seed=seed, jitter=0.45)
    draw_dots(pen, points, k, count=count, color=RED, radius=7, speed=speed)


def shadow_geometry(source_x, source_y, child_x, feet_y, scale=1.0):
    head_top = feet_y - (264 + 45) * scale
    dx = child_x - source_x
    dy = head_top - source_y
    if abs(dy) < 1:
        return child_x + 640, (child_x, head_top)
    end_x = child_x + (feet_y - head_top) * dx / dy
    end_x = min(980.0, max(child_x + 35.0, end_x))
    return end_x, (child_x, head_top)


def scene_shadow_hook(img, k, progress, cut):
    heading(img, "一转身，影子也跟着动？", 270, "先盯住：光、身体和地上的影子")
    pen = ImageDraw.Draw(img)
    ground_y = 1120
    ground(img, ground_y)
    source_x, source_y = 205, 535
    child_x = 442 + 124 * ease(progress)
    end_x, head_top = shadow_geometry(source_x, source_y, child_x, ground_y, 0.96)
    ground_shadow(img, child_x, ground_y, end_x - child_x, 0.96)
    ray_path(
        img,
        [(source_x + 55, source_y + 10), head_top, (end_x, ground_y + 18)],
        k,
        count=10,
        speed=0.018,
        seed=81,
    )
    sun(img, source_x, source_y, 58, sin(k * 0.12))
    person(img, child_x, ground_y, 0.96, moving=progress * pi * 3)
    badge(img, "影子", end_x - 28, ground_y - 100, 168, 62, outline=RED, color=RED, size=34)
    pen = ImageDraw.Draw(img)
    arrow(pen, end_x - 28, ground_y - 67, end_x - 10, ground_y + 8, RED, 5, 18, progress=1, seed=82)
    badge(img, "跟着动", 796, 600, 230, 66, fill=PAPER_LIGHT, outline=RED, color=RED, size=34)
    put_text(img, "光是直的，遮挡会留下暗区", 540, 1270, 34, BROWN, serif=True, max_width=780)
    corner_note(img, "LIGHT  /  OBJECT  /  SHADOW", 92, 1360)


def scene_straight_light(img, k, progress, cut):
    heading(img, "光沿着直线传播", 270, "在均匀的空气里，光走直线")
    pen = ImageDraw.Draw(img)
    torch(img, 185, 790, 1.02)
    starts = [(290, 758), (290, 797), (290, 836)]
    ends = [(908, 585), (908, 810), (908, 1035)]
    for index, (start, end) in enumerate(zip(starts, ends)):
        ray_path(img, [start, end], k + index * 9, count=8, speed=0.019, color=GOLD, seed=91 + index)
    badge(img, "直线", 675, 810, 250, 86, fill=RED, outline=RED, color=WHITE, size=49, radius=10, line_width=3)
    panel_box(img, (105, 1120, 975, 1265), outline=GREEN)
    check_mark(img, [(154, 1191), (192, 1226), (264, 1148)], GREEN, 10, progress=ease(progress * 2.2), seed=95)
    put_text(img, "均匀介质中，光沿直线传播", 590, 1192, 35, INK, serif=True, max_width=660)
    corner_note(img, "STRAIGHT-LINE PROPAGATION  /  RAY MODEL", 92, 1360)


def scene_block_light(img, k, progress, cut):
    heading(img, "身体挡住光，后面出现影子", 270, "光过不去，只能绕开或停下")
    pen = ImageDraw.Draw(img)
    wall = (894, 525, 992, 1198)
    pen.rounded_rectangle(wall, 8, fill=PAPER_DARK, outline=INK, width=7)
    for y in range(560, 1170, 54):
        pen.line((912, y, 974, y + 20), fill=FADED, width=2)
    # This dark patch is the shadow projected onto the wall behind the child.
    pen.rounded_rectangle((902, 675, 985, 1018), 34, fill=SHADOW, outline=SHADOW, width=1)
    torch_y = 790
    torch(img, 170, torch_y, 1.00)
    source = (282, torch_y)
    top_end = (897, 575)
    bottom_end = (897, 1126)
    ray_path(img, [source, top_end], k, count=10, speed=0.023, color=GOLD, seed=101)
    ray_path(img, [source, bottom_end], k + 12, count=11, speed=0.023, color=GOLD, seed=102)
    # Two central rays visibly stop on the child.
    ray_path(img, [source, (531, 755)], k + 5, count=4, speed=0.028, color=GOLD, seed=103)
    ray_path(img, [source, (548, 883)], k + 9, count=4, speed=0.028, color=GOLD, seed=104)
    person(img, 575, 1135, 1.13, moving=0)
    cross_out(img, 588, 860, 52, 52, RED, 9, progress=ease(progress * 1.8), seed=105)
    badge(img, "挡住光", 575, 550, 235, 70, fill=PAPER_LIGHT, outline=RED, color=RED, size=38)
    badge(img, "影子", 946, 848, 145, 62, fill=RED, outline=RED, color=WHITE, size=32, radius=8)
    arrow(pen, 872, 930, 743, 986, BROWN, 5, 18, dashed=True, progress=ease(progress * 2), seed=106)
    put_text(img, "物体后方，光到不了", 440, 1265, 34, BROWN, serif=True, max_width=640)
    corner_note(img, "OPAQUE OBJECT  /  BLOCKED LIGHT  /  SHADOW", 92, 1360)


def angle_scene(img, k, progress, cut, low=False):
    pen = ImageDraw.Draw(img)
    ground_y = 1120
    ground(img, ground_y)
    child_x = 430
    scale = 1.04
    # Leave room for the moving sun and its rays below the frozen title band.
    high = (280, 480)
    low_pos = (105, 675)
    if low:
        start, end = high, low_pos
        badge_text = "光源低"
        plate_title = "光源越低，影子越长"
        plate_sub = "光线斜斜地擦过身体"
    else:
        start, end = low_pos, high
        badge_text = "光源高"
        plate_title = "光源越高，影子越短"
        plate_sub = "光线更陡地照下来"
    blend = ease(progress)
    source_x = start[0] + (end[0] - start[0]) * blend
    source_y = start[1] + (end[1] - start[1]) * blend
    end_x, head_top = shadow_geometry(source_x, source_y, child_x, ground_y, scale)
    ground_shadow(img, child_x, ground_y, end_x - child_x, scale)
    ray_path(
        img,
        [(source_x, source_y), head_top, (end_x, ground_y + 18)],
        k,
        count=9,
        speed=0.019 if not low else 0.015,
        color=GOLD,
        seed=111 if not low else 121,
    )
    # A second ray reaches the ground beside the feet to make the cone visible.
    pen = ImageDraw.Draw(img)
    hand_line(
        pen,
        [(source_x, source_y + 30), (child_x - 34, ground_y - 8)],
        GOLD,
        4,
        seed=113 if not low else 123,
        jitter=0.4,
    )
    person(img, child_x, ground_y, scale, moving=0)
    sun(img, source_x, source_y, 52, sin(k * 0.13))
    badge(img, badge_text, 815, 600, 225, 64, fill=PAPER_LIGHT, outline=RED, color=RED, size=34)
    badge(
        img,
        "短" if not low else "长",
        child_x + (end_x - child_x) * (0.48 if not low else 0.58),
        ground_y - 78,
        92,
        62,
        fill=PAPER_LIGHT,
        outline=BLUE,
        color=BLUE,
        size=34,
    )
    put_text(img, plate_sub, 410, 1280, 27, BROWN, max_width=560)
    info_plate(img, plate_title, "固定物体，只改变光源高度", 540, 1190, 650, 118, color=INK)
    corner_note(
        img,
        "HIGH SOURCE  /  SHORT SHADOW" if not low else "LOW SOURCE  /  LONG SHADOW",
        92,
        1360,
    )


def scene_high_light(img, k, progress, cut):
    heading(img, "光源越高，影子越短", 270, "同一个孩子，站在同一个位置")
    angle_scene(img, k, progress, cut, low=False)


def scene_low_light(img, k, progress, cut):
    heading(img, "光源越低，影子越长", 270, "不是影子变重了，是光线更斜了")
    angle_scene(img, k, progress, cut, low=True)


def recap_card(img, box, number, label, active):
    panel_box(img, box, outline=RED if active else BROWN)
    left, top, right, bottom = box
    badge(
        img,
        str(number),
        left + 43,
        top + 42,
        48,
        48,
        fill=RED if active else PAPER_LIGHT,
        outline=RED if active else BROWN,
        color=WHITE if active else BROWN,
        size=26,
        radius=24,
        line_width=3,
    )
    put_text(img, label, (left + right) / 2, bottom - 54, 31, INK, serif=True, max_width=right - left - 32)


def scene_shadow_recap(img, k, progress, cut):
    heading(img, "影子会跟着你动", 270, "不是影子有脚，是光被挡住了")
    boxes = [(72, 620, 350, 1030), (391, 620, 689, 1030), (730, 620, 1008, 1030)]
    active = min(2, int(progress * 3.15))
    recap_card(img, boxes[0], 1, "光直走", active == 0)
    recap_card(img, boxes[1], 2, "被挡住", active == 1)
    recap_card(img, boxes[2], 3, "留影子", active == 2)
    pen = ImageDraw.Draw(img)
    # 1: a straight ray with moving light dots.
    path1 = [(108, 890), (310, 710)]
    hand_line(pen, path1, GOLD, 5, seed=131, jitter=0.45)
    draw_dots(pen, path1, k, count=5, color=RED, radius=6, speed=0.026)
    # 2: a small opaque block interrupts the ray.
    path2 = [(430, 730), (650, 910)]
    hand_line(pen, path2, GOLD, 5, seed=132, jitter=0.45)
    pen.rounded_rectangle((506, 786, 572, 854), 8, fill=SHADOW, outline=INK, width=5)
    draw_dots(pen, [(430, 730), (506, 790)], k, count=3, color=RED, radius=6, speed=0.028)
    hand_circle(pen, 583, 850, 44, 44, RED, 6, seed=133, wobble=3)
    # 3: child and a short ground shadow.
    ground_y = 918
    person(img, 806, ground_y, 0.50, moving=0)
    ground_shadow(img, 814, ground_y, 112, 0.50)
    ray_path(img, [(756, 698), (806, 786), (888, ground_y + 15)], k, count=4, speed=0.027, seed=134)
    badge(img, "光被挡住", 540, 1185, 360, 82, fill=RED, outline=RED, color=WHITE, size=44, radius=10, line_width=3)
    check_mark(img, [(165, 1185), (207, 1224), (285, 1143)], GREEN, 11, ease((progress - 0.12) * 1.4), seed=136)
    put_text(img, "光源位置改变，影子长短也改变", 540, 1290, 31, BROWN, serif=True, max_width=760)
    corner_note(img, "LIGHT  +  OBSTACLE  =  SHADOW", 92, 1360)


SCENES = {
    "shadow_hook": scene_shadow_hook,
    "straight_light": scene_straight_light,
    "block_light": scene_block_light,
    "high_light": scene_high_light,
    "low_light": scene_low_light,
    "shadow_recap": scene_shadow_recap,
}


def frame(cut, k):
    name = cut.shot.get("scene")
    if name not in SCENES:
        raise ValueError(f"未知场景 {name}")
    img = paper().copy()
    progress = k / max(1, cut.length - 1)
    SCENES[name](img, k, progress, cut)
    return img
