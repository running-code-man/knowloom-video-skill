"""Fixed-stage policy, local-motion primitives, and pixel-level animation gates.

Silk plates and static ``art.py`` backgrounds are intentionally frozen.  Visible
teaching motion comes from a small declarative action layer (``local_motion``)
or from real state changes inside a CPU ``art.py``.  Every render therefore
checks clean base frames before subtitles are added: title and subtitle zones
must stay still, while the teaching area must contain a local keyword-aligned
change without turning into full-frame motion.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import ceil, hypot, isfinite
from numbers import Real

import numpy as np
from PIL import Image, ImageDraw


@dataclass(frozen=True)
class MotionPolicy:
    stage: str = "locked"
    focus: str = "local"
    width: int = 1080
    height: int = 1920
    action_top: int = 360
    action_bottom: int = 1390
    subtitle_top: int = 1450


DEFAULT_POLICY = MotionPolicy()


@dataclass(frozen=True)
class NormalizedMotion:
    """Validated, reusable action bundle for one shot."""

    actions: tuple
    bounds: tuple = (0, 0, 0, 0)


NAMED_COLORS = {
    "amber": (255, 184, 84),
    "gold": (255, 218, 131),
    "cyan": (97, 230, 250),
    "mint": (106, 231, 190),
    "white": (255, 247, 223),
    "cream": (244, 231, 202),
    "red": (198, 68, 53),
    "vermilion": (184, 48, 38),
    "teal": (65, 107, 114),
    "ink": (41, 37, 31),
    "brown": (89, 73, 52),
}

COMMON_FIELDS = {"type", "color", "delay", "lead", "span"}
ACTION_FIELDS = {
    "flow": COMMON_FIELDS
    | {"points", "particles", "radius", "speed", "trail", "closed", "reverse"},
    "trace": COMMON_FIELDS | {"points", "width", "arrow", "closed"},
    "pulse": COMMON_FIELDS | {"points", "radius", "stagger", "rings", "steady"},
    "toggle": COMMON_FIELDS
    | {"from", "to", "width", "radius", "base_color", "rail"},
}


def resolve_motion(project):
    """Validate a film's motion contract and fill the fixed-stage defaults."""
    if project is None:
        return DEFAULT_POLICY
    if not isinstance(project, dict):
        raise ValueError("film.json 顶层需要是一个对象")
    raw = project.get("motion")
    if raw is None:
        return DEFAULT_POLICY
    if not isinstance(raw, dict):
        raise ValueError("motion 需要是一个对象")
    unknown = sorted(set(raw) - {"stage", "focus"})
    if unknown:
        raise ValueError(f"motion 包含未知字段：{', '.join(unknown)}")
    stage = raw.get("stage", DEFAULT_POLICY.stage)
    focus = raw.get("focus", DEFAULT_POLICY.focus)
    if stage != "locked":
        raise ValueError("科普短片的 motion.stage 只能是 locked：画面整体必须静止")
    if focus != "local":
        raise ValueError("科普短片的 motion.focus 只能是 local：只允许局部知识动画")
    return DEFAULT_POLICY


def clamp(value, low=0.0, high=1.0):
    value = float(value)
    if not isfinite(value):
        raise ValueError("动效进度必须为有限数值")
    return min(high, max(low, value))


def accent_of(cut, fallback_fraction=0.32):
    """Keyword frame relative to the shot start, with a safe preview fallback."""
    accent = getattr(cut, "accent", None)
    if accent is None:
        length = max(1, int(getattr(cut, "length", 30)))
        accent = round(length * fallback_fraction)
    return max(0, int(accent))


def reveal(cut, k, *, lead=2, span=18, delay=0):
    """Ease one local state change around the spoken keyword and then hold it.

    ``cut.accent`` is the keyword frame relative to the start of the shot.
    The reveal starts ``lead`` frames before the keyword and reaches its
    settled state after ``span`` frames, shifted by ``delay``.
    """
    if lead < 0 or span < 1 or delay < 0:
        raise ValueError("reveal 需要 lead >= 0、span >= 1、delay >= 0")
    start = accent_of(cut) - lead + delay
    value = clamp((k - start) / span)
    return 1 - (1 - value) ** 3


def local_state(cut, k, *, states=2, lead=2, span=18):
    """Return a settled state index from 0 to states - 1 around the keyword."""
    if not isinstance(states, int) or states < 2:
        raise ValueError("local_state 至少需要 2 个状态")
    amount = reveal(cut, k, lead=lead, span=span)
    return min(states - 1, int(amount * states))


def in_action_area(y, policy=DEFAULT_POLICY):
    """Whether a teaching action stays inside the subject safety band."""
    return policy.action_top <= float(y) <= policy.action_bottom


def _number(value, field, where, *, low=None, high=None):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{where}.{field} 需要是数值")
    value = float(value)
    if not isfinite(value):
        raise ValueError(f"{where}.{field} 需要是有限数值")
    if low is not None and value < low:
        raise ValueError(f"{where}.{field} 不能小于 {low}")
    if high is not None and value > high:
        raise ValueError(f"{where}.{field} 不能大于 {high}")
    return value


def _integer(value, field, where, *, low=None, high=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{where}.{field} 需要是整数")
    if low is not None and value < low:
        raise ValueError(f"{where}.{field} 不能小于 {low}")
    if high is not None and value > high:
        raise ValueError(f"{where}.{field} 不能大于 {high}")
    return value


def _boolean(value, field, where):
    if not isinstance(value, bool):
        raise ValueError(f"{where}.{field} 需要是 true 或 false")
    return value


def _color(value, default, field, where):
    value = default if value is None else value
    if isinstance(value, str):
        key = value.strip().lower()
        if key.startswith("#") and len(key) == 7:
            try:
                return tuple(int(key[i : i + 2], 16) for i in (1, 3, 5))
            except ValueError as exc:
                raise ValueError(f"{where}.{field} 不是合法十六进制颜色：{value}") from exc
        if key in NAMED_COLORS:
            return NAMED_COLORS[key]
        raise ValueError(
            f"{where}.{field} 颜色无效：{value}；可使用 #RRGGBB、RGB 数组或 "
            + "、".join(sorted(NAMED_COLORS))
        )
    if isinstance(value, (list, tuple)) and len(value) == 3:
        channels = []
        for channel in value:
            if isinstance(channel, bool) or not isinstance(channel, int) or not 0 <= channel <= 255:
                raise ValueError(f"{where}.{field} 的 RGB 通道需要是 0-255 整数")
            channels.append(channel)
        return tuple(channels)
    raise ValueError(f"{where}.{field} 需要是颜色名、#RRGGBB 或 RGB 数组")


def _point(value, field, where):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"{where}.{field} 需要是 [x, y]")
    return (
        _number(value[0], f"{field}[0]", where),
        _number(value[1], f"{field}[1]", where),
    )


def _points(value, field, where, *, minimum=2):
    if not isinstance(value, (list, tuple)) or len(value) < minimum:
        raise ValueError(f"{where}.{field} 至少需要 {minimum} 个 [x, y] 点")
    return tuple(_point(item, f"{field}[{index}]", where) for index, item in enumerate(value))


def _check_fields(raw, field, where):
    unknown = sorted(set(raw) - {"actions"})
    if unknown:
        raise ValueError(f"{where} 包含未知字段：{', '.join(unknown)}")


def _check_bounds(points, margin, policy, where):
    margin = ceil(margin)
    min_y = policy.action_top + margin
    max_y = policy.action_bottom - margin
    for x, y in points:
        if x < margin or x > policy.width - margin:
            raise ValueError(
                f"{where} 的横坐标 {x:g} 超出主体动作区 "
                f"({margin}..{policy.width - margin})"
            )
        if y < min_y or y > max_y:
            raise ValueError(
                f"{where} 的纵坐标 {y:g} 超出主体动作区 "
                f"({min_y}..{max_y})；底部 {policy.subtitle_top} 起为字幕安全区"
            )


def _normalize_action(raw, index, policy, where):
    if not isinstance(raw, dict):
        raise ValueError(f"{where}[{index}] 需要是一个对象")
    kind = raw.get("type")
    if kind not in ACTION_FIELDS:
        raise ValueError(
            f"{where}[{index}].type 需要是 {'、'.join(ACTION_FIELDS)} 之一"
        )
    unknown = sorted(set(raw) - ACTION_FIELDS[kind])
    if unknown:
        raise ValueError(
            f"{where}[{index}] 的 {kind} 动作包含未知字段：{', '.join(unknown)}"
        )
    lead = _number(raw.get("lead", 2), "lead", f"{where}[{index}]", low=0)
    span = _number(raw.get("span", 18), "span", f"{where}[{index}]", low=1)
    delay = _number(raw.get("delay", 0), "delay", f"{where}[{index}]", low=0)
    color = _color(raw.get("color"), "amber", "color", f"{where}[{index}]")
    action = {
        "type": kind,
        "color": color,
        "lead": lead,
        "span": span,
        "delay": delay,
    }

    if kind == "flow":
        points = _points(raw.get("points"), "points", f"{where}[{index}]")
        radius = _number(raw.get("radius", 8), "radius", f"{where}[{index}]", low=2, high=40)
        speed = _number(
            raw.get("speed", 0.0075), "speed", f"{where}[{index}]", low=0.0001, high=0.08
        )
        _check_bounds(points, radius * 2.7, policy, f"{where}[{index}]")
        action.update(
            {
                "points": points,
                "particles": _integer(
                    raw.get("particles", 7), "particles", f"{where}[{index}]", low=1, high=24
                ),
                "radius": radius,
                "speed": speed,
                "trail": _integer(
                    raw.get("trail", 3), "trail", f"{where}[{index}]", low=0, high=12
                ),
                "closed": _boolean(raw.get("closed", False), "closed", f"{where}[{index}]"),
                "reverse": _boolean(
                    raw.get("reverse", False), "reverse", f"{where}[{index}]"
                ),
            }
        )
        margin = radius * 2.7
    elif kind == "trace":
        points = _points(raw.get("points"), "points", f"{where}[{index}]")
        width = _number(raw.get("width", 6), "width", f"{where}[{index}]", low=1, high=24)
        arrow = _boolean(raw.get("arrow", True), "arrow", f"{where}[{index}]")
        margin = max(width * 3.2, width * 2.2) if arrow else width * 1.4
        _check_bounds(points, margin, policy, f"{where}[{index}]")
        action.update(
            {
                "points": points,
                "width": width,
                "arrow": arrow,
                "closed": _boolean(raw.get("closed", False), "closed", f"{where}[{index}]"),
            }
        )
    elif kind == "pulse":
        points = _points(raw.get("points"), "points", f"{where}[{index}]", minimum=1)
        radius = _number(raw.get("radius", 15), "radius", f"{where}[{index}]", low=3, high=60)
        margin = radius * 2.8
        _check_bounds(points, margin, policy, f"{where}[{index}]")
        action.update(
            {
                "points": points,
                "radius": radius,
                "stagger": _number(
                    raw.get("stagger", 4), "stagger", f"{where}[{index}]", low=0, high=30
                ),
                "rings": _integer(
                    raw.get("rings", 2), "rings", f"{where}[{index}]", low=0, high=4
                ),
                "steady": _boolean(
                    raw.get("steady", True), "steady", f"{where}[{index}]"
                ),
            }
        )
    else:
        start = _point(raw.get("from"), "from", f"{where}[{index}]")
        end = _point(raw.get("to"), "to", f"{where}[{index}]")
        width = _number(raw.get("width", 7), "width", f"{where}[{index}]", low=1, high=24)
        radius = _number(raw.get("radius", 14), "radius", f"{where}[{index}]", low=4, high=50)
        margin = max(radius * 2.7, width * 2)
        _check_bounds((start, end), margin, policy, f"{where}[{index}]")
        action.update(
            {
                "from": start,
                "to": end,
                "width": width,
                "radius": radius,
                "base_color": _color(
                    raw.get("base_color"),
                    "brown",
                    "base_color",
                    f"{where}[{index}]",
                ),
                "rail": _boolean(raw.get("rail", True), "rail", f"{where}[{index}]"),
            }
        )
    return action, margin


def normalize_local_motion(raw, policy=DEFAULT_POLICY, where="local_motion"):
    """Validate ``local_motion`` and return a reusable normalized bundle.

    Accepted forms are a list of actions, one action object, or
    ``{"actions": [...]}``.  ``None`` means "no declarative overlay"; CPU art
    can still supply real motion by itself, and the renderer will verify it.
    """
    if isinstance(raw, NormalizedMotion):
        return raw
    if raw is None:
        return NormalizedMotion(())
    if isinstance(raw, dict):
        if "actions" in raw:
            _check_fields(raw, "actions", where)
            items = raw["actions"]
        else:
            items = [raw]
    elif isinstance(raw, (list, tuple)):
        items = list(raw)
    else:
        raise ValueError(f"{where} 需要是动作数组、单个动作或 {{'actions': [...]}}")
    if not isinstance(items, (list, tuple)) or not items:
        raise ValueError(f"{where} 至少需要一个局部教学动作")

    actions = []
    bounds = [policy.width, policy.height, 0, 0]
    for index, item in enumerate(items):
        action, margin = _normalize_action(item, index, policy, where)
        actions.append(action)
        coordinates = []
        if action["type"] == "toggle":
            coordinates = [action["from"], action["to"]]
        else:
            coordinates = list(action["points"])
        for x, y in coordinates:
            bounds[0] = min(bounds[0], x - margin)
            bounds[1] = min(bounds[1], y - margin)
            bounds[2] = max(bounds[2], x + margin)
            bounds[3] = max(bounds[3], y + margin)
    return NormalizedMotion(tuple(actions), tuple(int(ceil(v)) for v in bounds))


def _path_lengths(points, closed=False):
    path = list(points) + ([points[0]] if closed else [])
    lengths = []
    for start, end in zip(path, path[1:]):
        lengths.append(max(1e-6, hypot(end[0] - start[0], end[1] - start[1])))
    return path, lengths


def _point_on_path(points, t, closed=False):
    path, lengths = _path_lengths(points, closed)
    distance = (t % 1.0) * sum(lengths)
    for start, end, length in zip(path, path[1:], lengths):
        if distance <= length:
            ratio = distance / length
            return (
                start[0] + (end[0] - start[0]) * ratio,
                start[1] + (end[1] - start[1]) * ratio,
            )
        distance -= length
    return path[-1]


def _draw_glow(pen, x, y, radius, color, alpha, offset):
    ox, oy = offset
    for scale, strength in ((2.7, 0.13), (1.65, 0.24), (1.0, 0.95)):
        r = radius * scale
        pen.ellipse(
            (x - r - ox, y - r - oy, x + r - ox, y + r - oy),
            fill=(*color, round(alpha * strength)),
        )


def _draw_line(pen, points, color, width, alpha, offset):
    ox, oy = offset
    shifted = [(x - ox, y - oy) for x, y in points]
    if len(shifted) >= 2:
        pen.line(shifted, fill=(*color, alpha), width=max(1, round(width)), joint="curve")


def _draw_flow(pen, action, cut, k, offset):
    started = accent_of(cut) - action["lead"] + action["delay"]
    gain = reveal(
        cut, k, lead=action["lead"], span=min(action["span"], 10), delay=action["delay"]
    )
    if gain <= 0:
        return
    elapsed = max(0.0, k - started)
    direction = -1 if action["reverse"] else 1
    for index in range(action["particles"]):
        for trail in range(action["trail"], -1, -1):
            phase = (
                index / action["particles"]
                + direction * elapsed * action["speed"]
                - direction * trail * action["speed"] * 0.42
            )
            x, y = _point_on_path(action["points"], phase, action["closed"])
            fade = (trail + 1) / (action["trail"] + 2)
            radius = action["radius"] * (0.55 + 0.45 * fade)
            _draw_glow(
                pen,
                x,
                y,
                radius,
                action["color"],
                225 * gain * fade,
                offset,
            )


def _trace_progress(points, progress, closed):
    path, lengths = _path_lengths(points, closed)
    total = sum(lengths)
    remaining = total * progress
    drawn = [path[0]]
    tip = path[0]
    direction = None
    for start, end, length in zip(path, path[1:], lengths):
        if remaining >= length:
            drawn.append(end)
            tip = end
            direction = (end[0] - start[0], end[1] - start[1])
            remaining -= length
            continue
        if remaining > 0:
            ratio = remaining / length
            tip = (
                start[0] + (end[0] - start[0]) * ratio,
                start[1] + (end[1] - start[1]) * ratio,
            )
            drawn.append(tip)
            direction = (end[0] - start[0], end[1] - start[1])
        break
    return drawn, tip, direction


def _draw_trace(pen, action, cut, k, offset):
    progress = reveal(
        cut, k, lead=action["lead"], span=action["span"], delay=action["delay"]
    )
    if progress <= 0:
        return
    drawn, tip, direction = _trace_progress(
        action["points"], progress, action["closed"]
    )
    _draw_line(pen, drawn, action["color"], action["width"] * 2.2, 55, offset)
    _draw_line(pen, drawn, action["color"], action["width"], 235, offset)
    if not action["arrow"] or progress < 0.08 or direction is None:
        return
    length = max(1e-6, hypot(*direction))
    ux, uy = direction[0] / length, direction[1] / length
    size = max(action["width"] * 3.2, 12)
    ox, oy = offset
    left = (
        tip[0] - ox - ux * size * 0.72 - uy * size * 0.58,
        tip[1] - oy - uy * size * 0.72 + ux * size * 0.58,
    )
    right = (
        tip[0] - ox - ux * size * 0.72 + uy * size * 0.58,
        tip[1] - oy - uy * size * 0.72 - ux * size * 0.58,
    )
    pen.polygon(
        [(tip[0] - ox, tip[1] - oy), left, right],
        fill=(*action["color"], 235),
    )


def _draw_pulse(pen, action, cut, k, offset):
    for index, (x, y) in enumerate(action["points"]):
        delay = action["delay"] + index * action["stagger"]
        value = reveal(
            cut, k, lead=action["lead"], span=action["span"], delay=delay
        )
        if value <= 0:
            continue
        radius = action["radius"]
        strength = 1.0 if action["steady"] else 0.78
        _draw_glow(pen, x, y, radius, action["color"], 230 * value * strength, offset)
        start = accent_of(cut) - action["lead"] + delay
        for ring_index in range(action["rings"]):
            phase = (k - start - ring_index * 4) / max(8.0, action["span"])
            if 0 < phase < 1:
                ring_radius = radius * (1.5 + 1.25 * phase)
                ox, oy = offset
                pen.ellipse(
                    (
                        x - ring_radius - ox,
                        y - ring_radius - oy,
                        x + ring_radius - ox,
                        y + ring_radius - oy,
                    ),
                    outline=(*action["color"], round((1 - phase) * 170 * value)),
                    width=max(2, round(radius * 0.16)),
                )


def _draw_toggle(pen, action, cut, k, offset):
    progress = reveal(
        cut, k, lead=action["lead"], span=action["span"], delay=action["delay"]
    )
    ox, oy = offset
    start, end = action["from"], action["to"]
    if action["rail"]:
        _draw_line(
            pen,
            [start, end],
            action["base_color"],
            action["width"] * 2.2,
            54,
            offset,
        )
        _draw_line(
            pen, [start, end], action["base_color"], action["width"], 145, offset
        )
    x = start[0] + (end[0] - start[0]) * progress
    y = start[1] + (end[1] - start[1]) * progress
    _draw_glow(pen, x, y, action["radius"], action["color"], 225, offset)
    pen.ellipse(
        (
            x - action["radius"] * 0.62 - ox,
            y - action["radius"] * 0.62 - oy,
            x + action["radius"] * 0.62 - ox,
            y + action["radius"] * 0.62 - oy,
        ),
        fill=(*action["base_color"], 245),
        outline=(*action["color"], 245),
        width=max(2, round(action["width"] * 0.45)),
    )


def apply_local_motion(image, motion, cut, k):
    """Composite validated local teaching actions onto a clean base frame."""
    motion = normalize_local_motion(motion)
    if not motion.actions:
        return image
    left, top, right, bottom = motion.bounds
    width, height = max(1, right - left), max(1, bottom - top)
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    pen = ImageDraw.Draw(overlay)
    offset = (left, top)
    draw = {
        "flow": _draw_flow,
        "trace": _draw_trace,
        "pulse": _draw_pulse,
        "toggle": _draw_toggle,
    }
    for action in motion.actions:
        draw[action["type"]](pen, action, cut, k, offset)
    image.paste(overlay, (left, top), overlay)
    return image


def animation_sample_frames(cut):
    """Return clean-frame checkpoints spanning the shot and keyword event."""
    length = max(1, int(getattr(cut, "length", 1)))
    accent = accent_of(cut)
    # Keep a checkpoint immediately after the cut as well as the settled state.
    # That lets media ``insert`` hard cuts be checked as two frozen stages while
    # their local teaching motion is still proven inside the second stage.
    values = [0, accent - 3, accent + 1, accent + 7, accent + 21, length - 1]
    return tuple(sorted({min(length - 1, max(0, value)) for value in values}))


def _changed_pixels(first, second, threshold):
    delta = np.maximum(first, second) - np.minimum(first, second)
    return np.count_nonzero(np.max(delta, axis=2) >= threshold)


def validate_local_animation(
    frames,
    policy=DEFAULT_POLICY,
    *,
    label="镜头",
    cut=None,
    threshold=10,
    min_changed=600,
    max_changed_ratio=0.55,
    border_tolerance=64,
):
    """Reject static, whole-frame, or subtitle-only motion using clean pixels.

    Pillow frames must be RGB and match the fixed 1080x1920 stage.  The title
    band, action area and lower subtitle band are compared independently so a
    caption fade can never satisfy the teaching-animation requirement.
    """
    frames = [np.asarray(frame.convert("RGB") if isinstance(frame, Image.Image) else frame) for frame in frames]
    if len(frames) < 2:
        raise ValueError("局部动画验收至少需要 2 帧")
    expected = (policy.height, policy.width, 3)
    if any(frame.shape != expected for frame in frames):
        raise ValueError(f"{label} 的动画验收帧需要是 {policy.width}x{policy.height} RGB")

    samples = None
    stage_ids = None
    if cut is not None:
        samples = animation_sample_frames(cut)
        if len(samples) != len(frames):
            raise ValueError(
                f"{label} 的动画验收帧数量应与 animation_sample_frames() 一致"
            )
        shot = getattr(cut, "shot", {}) or {}
        if "insert" in shot:
            split = accent_of(cut)
            stage_ids = [0 if value < split else 1 for value in samples]
        else:
            stage_ids = [0] * len(samples)

    top = (0, policy.action_top)
    middle = (policy.action_top, policy.action_bottom)
    lower = (policy.action_bottom, policy.height)
    area = (middle[1] - middle[0]) * policy.width
    max_middle = 0
    max_ratio = 0.0
    max_top = 0
    max_lower = 0
    pair_counts = {}
    for first_index, second_index in (
        (a, b) for a in range(len(frames)) for b in range(a + 1, len(frames))
    ):
        if stage_ids is not None and stage_ids[first_index] != stage_ids[second_index]:
            # An explicit keyword-timed ``insert`` is a hard stage cut, not
            # whole-frame motion. Each side still has to stay frozen around
            # the action and prove its own local keyword change below.
            continue
        first, second = frames[first_index], frames[second_index]
        middle_count = _changed_pixels(
            first[middle[0] : middle[1]], second[middle[0] : middle[1]], threshold
        )
        top_count = _changed_pixels(first[top[0] : top[1]], second[top[0] : top[1]], threshold)
        lower_count = _changed_pixels(
            first[lower[0] : lower[1]], second[lower[0] : lower[1]], threshold
        )
        pair_counts[(first_index, second_index)] = middle_count
        max_middle = max(max_middle, int(middle_count))
        max_ratio = max(max_ratio, middle_count / area)
        max_top = max(max_top, int(top_count))
        max_lower = max(max_lower, int(lower_count))

    if max_top > border_tolerance:
        raise ValueError(
            f"固定舞台验收失败：{label} 的标题区发生整幅变化"
            f"（{max_top} 个像素，最多允许 {border_tolerance}）"
        )
    if max_lower > border_tolerance:
        raise ValueError(
            f"固定舞台验收失败：{label} 的字幕安全区或底部区域发生变化"
            f"（{max_lower} 个像素，最多允许 {border_tolerance}）"
        )
    if max_ratio > max_changed_ratio:
        raise ValueError(
            f"固定舞台验收失败：{label} 的主体区变化比例达到 {max_ratio:.1%}，"
            f"超过 {max_changed_ratio:.0%}，疑似整幅运动或全屏切换"
        )
    if max_middle < min_changed:
        raise ValueError(
            f"{label} 未检测到局部教学动画：主体区最多仅变化 {max_middle} 个像素，"
            f"至少需要 {min_changed}。Silk 镜头请添加 local_motion；静态 art.py "
            "也必须真实改变局部部件、路径、节点或状态，不能只靠字幕/题字淡入"
        )
    if samples is not None:
        accent = accent_of(cut)
        aligned = 0
        for (first_index, second_index), changed in pair_counts.items():
            first_k, second_k = samples[first_index], samples[second_index]
            # Accept a pre-keyword lead-in or a just-after-keyword start. In an
            # insert shot only the latter survives the stage filter above.
            if first_k <= accent + 4 and second_k > accent + 4 and second_k > accent:
                aligned = max(aligned, changed)
        if aligned < min_changed:
            raise ValueError(
                f"{label} 的局部变化没有发生在关键词附近：关键词前后主体区仅变化 "
                f"{aligned} 个像素，至少需要 {min_changed}。请让 local_motion 或 "
                "art.py 的状态变化对齐 cut.accent"
            )
    return {
        "changed_pixels": max_middle,
        "changed_ratio": max_ratio,
        "title_changed_pixels": max_top,
        "lower_changed_pixels": max_lower,
    }
