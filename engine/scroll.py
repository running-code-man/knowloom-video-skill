"""Fixed-stage illustrated reliefs with a hard cut between scenes."""

import math
from pathlib import Path

import numpy as np
from PIL import Image

from .design import SIZE
from .motion import resolve_motion
from .timeline import FPS

GLSL = Path(__file__).parent / "glsl"
# Legacy composition keys. The field name stays readable in old film.json files,
# but the fixed-stage renderer uses LOCKED_CAMERA for every world.
TRACKS = {
    "tree": [
        (0, 0, 0.044, 0.005),
        (-0.08, -0.022, 0.24, -0.022),
        (-0.13, 0.022, 0.39, -0.008),
        (0.027, 0.125, 0.41, 0.032),
        (0.07, 0.226, 0.54, 0.045),
    ],
    "fungi": [
        (-0.034, 0.137, 0.41, 0.038),
        (-0.05, 0.04, 0.238, 0.014),
        (0.005, -0.009, 0.082, -0.008),
        (0.083, -0.046, 0.274, -0.028),
        (0.103, -0.176, 0.421, -0.038),
    ],
    "cicada": [
        (-0.063, 0.155, 0.42, -0.04),
        (0.044, 0.022, 0.225, -0.02),
        (0.028, -0.016, 0.10, 0.01),
        (0.103, -0.061, 0.343, 0.031),
        (0.114, -0.14, 0.444, 0.048),
    ],
    "city": [
        (0.016, 0.144, 0.396, 0.042),
        (0.046, 0.058, 0.22, 0.008),
        (-0.015, -0.022, 0.086, -0.013),
        (-0.044, -0.085, 0.272, -0.028),
        (0.012, -0.174, 0.466, -0.023),
    ],
    "crown": [
        (-0.08, 0.131, 0.395, -0.013),
        (-0.112, 0.022, 0.337, -0.02),
        (-0.015, -0.053, 0.245, 0.01),
        (0.012, -0.042, 0.145, 0.002),
        (0.0, 0.0, 0.033, 0.0),
    ],
}
LOCKED_CAMERA = (0.0, 0.0, 0.044, 0.0)
ART = ["tree", "fungi", "cicada", "city"]
RELIEF_PRESETS = {"canopy": 0, "macro": 1, "close": 2, "panorama": 3}
MOTE_COLORS = {
    "gold": (1.0, 0.755, 0.32),
    "amber": (1.0, 0.68, 0.24),
    "cyan": (0.38, 0.90, 0.98),
    "white": (0.94, 0.97, 1.0),
}
DEFAULT_WORLDS = {
    "tree": {
        "art": "art/tree.png",
        "track": "tree",
        "relief": 0,
        "local_motion": [
            {"type": "pulse", "points": [[520, 790]], "radius": 18, "color": "gold"}
        ],
    },
    "roots": {
        "art": "art/tree.png",
        "track": "tree",
        "relief": 0,
        "group": "tree",
        "local_motion": [
            {
                "type": "trace",
                "points": [[280, 870], [520, 690], [790, 900]],
                "width": 5,
                "color": "gold",
            }
        ],
    },
    "fungi": {
        "art": "art/fungi.png",
        "track": "fungi",
        "relief": 1,
        "label": "朝菌",
        "label_side": "right",
        "local_motion": [
            {
                "type": "flow",
                "points": [[220, 900], [420, 720], [660, 680], [850, 900]],
                "radius": 7,
                "particles": 6,
                "color": "gold",
            }
        ],
    },
    "cicada": {
        "art": "art/cicada.png",
        "track": "cicada",
        "relief": 2,
        "label": "夏蝉",
        "label_side": "left",
        "weather": "rain",
        "local_motion": [
            {
                "type": "pulse",
                "points": [[330, 840], [730, 880]],
                "radius": 14,
                "stagger": 6,
                "color": "gold",
            }
        ],
    },
    "city": {
        "art": "art/city.png",
        "track": "city",
        "relief": 3,
        "label": "人间",
        "label_side": "left",
        "weather": "lanterns",
        "local_motion": [
            {
                "type": "flow",
                "points": [[170, 1000], [390, 900], [670, 920], [900, 1010]],
                "radius": 7,
                "particles": 7,
                "color": "gold",
            }
        ],
    },
    "crown": {
        "art": "art/tree.png",
        "track": "crown",
        "relief": 0,
        "label": "大椿",
        "label_side": "left",
        "local_motion": [
            {
                "type": "trace",
                "points": [[250, 930], [540, 690], [830, 930]],
                "width": 6,
                "color": "gold",
            }
        ],
    },
    "end": {
        "art": "art/tree.png",
        "track": "crown",
        "relief": 0,
        "group": "crown",
        "local_motion": [
            {
                "type": "pulse",
                "points": [[540, 930]],
                "radius": 20,
                "rings": 3,
                "color": "gold",
            }
        ],
    },
}


def resolve_worlds(project):
    """Build normalized world specs from film.json, falling back to the built-in spring defaults."""
    raw = (project or {}).get("worlds")
    if not raw:
        return {k: dict(v) for k, v in DEFAULT_WORLDS.items()}
    if not isinstance(raw, dict):
        raise ValueError("worlds 需要是一个对象")
    resolved = {}
    for idx, (name, spec) in enumerate(raw.items()):
        if not isinstance(spec, dict):
            raise ValueError(f"world '{name}' 需要是一个对象")
        track = spec.get("track", "tree")
        if isinstance(track, str):
            if track not in TRACKS:
                raise ValueError(f"world '{name}' 使用了未知构图预设 {track}")
        elif not (isinstance(track, list) and len(track) >= 2):
            raise ValueError(f"world '{name}' 的自定义 track 至少需要 2 个关键帧")
        relief = spec.get("relief", idx % 4)
        if isinstance(relief, str):
            if relief not in RELIEF_PRESETS:
                raise ValueError(f"world '{name}' 使用了未知浮雕预设 {relief}")
            relief = RELIEF_PRESETS[relief]
        elif not (isinstance(relief, int) and 0 <= relief <= 3):
            raise ValueError(f"world '{name}' 的 relief 需为 0-3 或 canopy/macro/close/panorama")
        weather = spec.get("weather", "none")
        if weather not in ("none", "rain", "lanterns"):
            raise ValueError(f"world '{name}' 的 weather 仅支持 none、rain 或 lanterns")
        side = spec.get("label_side", "left")
        if side not in ("left", "right"):
            raise ValueError(f"world '{name}' 的 label_side 仅支持 left 或 right")
        normalized = {
            "art": spec.get("art", f"art/{name}.png"),
            "track": track,
            "relief": relief,
            "label": spec.get("label", ""),
            "label_side": side,
            "weather": weather,
            "group": spec.get("group", name),
        }
        if "local_motion" in spec:
            normalized["local_motion"] = spec["local_motion"]
        resolved[name] = normalized
    return resolved


def camera(track, progress):
    keys = np.asarray(TRACKS[track] if isinstance(track, str) else track, dtype="f8")
    f = max(0.0, min(1.0, progress)) * (len(keys) - 1)
    i = min(len(keys) - 2, int(f))
    u = f - i
    a, b, c, d = keys[[max(0, i - 1), i, i + 1, min(i + 2, len(keys) - 1)]]
    return 0.5 * (
        2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u**2 + (3 * b - a - 3 * c + d) * u**3
    )


def program(ctx, name):
    return ctx.program(
        **{
            kind + "_shader": (GLSL / f"{name}.{ext}").read_text(encoding="utf-8")
            for kind, ext in [("vertex", "vert"), ("fragment", "frag")]
        }
    )


class Journey:
    def __init__(self, cuts, root, project=None):
        try:
            import moderngl as gl
        except ImportError as exc:
            raise RuntimeError("国风场景需要 moderngl，请安装 requirements.txt") from exc
        self.gl = gl
        self.project = project or {}
        self.motion = resolve_motion(self.project)
        self.worlds = resolve_worlds(self.project)
        self.leaves = bool(self.project.get("leaves", not bool(self.project.get("worlds"))))
        mote_key = self.project.get("motes", "gold")
        if isinstance(mote_key, str):
            if mote_key not in MOTE_COLORS:
                raise ValueError(f"未知粒子配色 {mote_key}，可选 {', '.join(MOTE_COLORS)}")
            self.mote_tint = MOTE_COLORS[mote_key]
        else:
            self.mote_tint = tuple(float(v) for v in mote_key)
            if len(self.mote_tint) != 3:
                raise ValueError("motes 自定义颜色需要 3 个 0-1 RGB 数值")
        self.count = None
        if any(c.shot.get("count") for c in cuts):
            self.count = (
                min(c.start for c in cuts if c.shot.get("count")),
                max(c.stop for c in cuts if c.shot.get("count")),
            )
        self.sections = []
        used_art = []
        for cut in cuts:
            raw_name = cut.shot.get("world")
            if raw_name not in self.worlds:
                raise ValueError(f"未定义镜头轨迹 {raw_name}")
            spec = self.worlds[raw_name]
            group = spec.get("group", raw_name)
            if group not in self.worlds:
                raise ValueError(f"world '{raw_name}' 指向了不存在的 group '{group}'")
            art_rel = self.worlds[group]["art"]
            if art_rel not in used_art:
                used_art.append(art_rel)
            if not self.sections or self.sections[-1][0] != group:
                self.sections.append([group, cut.start, cut.stop])
            else:
                self.sections[-1][2] = cut.stop
        try:
            ctx = gl.create_standalone_context()
        except Exception:  # noqa: BLE001 - glcontext native backends raise plain Exception
            ctx = gl.create_standalone_context(backend="egl")
        self.ctx = ctx
        self.p = program(ctx, "landscape")
        self.sky = program(ctx, "sky")
        self.air = program(ctx, "air")
        self.weather = program(ctx, "weather")
        self.images = {}
        for art_rel in used_art:
            art_path = root / art_rel
            if not art_path.is_file():
                raise ValueError(f"找不到场景插画 {art_rel}")
            with Image.open(art_path) as im:
                tex = ctx.texture(im.size, 3, im.convert("RGB").tobytes())
                tex.build_mipmaps()
                tex.repeat_x = tex.repeat_y = False
                self.images[art_rel] = tex
        u, v = np.meshgrid(np.linspace(0, 1, 151), np.linspace(0, 1, 251))
        grid = np.stack((u, v), -1).astype("f4")
        ix = np.arange(u.size, dtype="i4").reshape(u.shape)
        ids = ix[:-1, :-1, None] + np.array([0, 1, 151, 1, 152, 151], dtype="i4")
        self.terrain = ctx.simple_vertex_array(
            self.p, ctx.buffer(grid), "uv", index_buffer=ctx.buffer(ids)
        )
        quad = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype="f4")
        self.quad = ctx.simple_vertex_array(self.sky, ctx.buffer(quad), "uv")
        rng = np.random.default_rng(192)
        self.grain = ctx.texture((512, 512), 1, rng.integers(0, 256, (512, 512), dtype="u1"))
        self.motes = ctx.simple_vertex_array(
            self.air, ctx.buffer(rng.random((696, 3), dtype="f4")), "seed"
        )
        self.drops = ctx.simple_vertex_array(
            self.weather, ctx.buffer(rng.random((1740, 3), dtype="f4")), "seed"
        )
        self.views = []
        for _ in range(3):
            color = ctx.texture(SIZE, 4)
            color.repeat_x = color.repeat_y = False
            self.views.append(ctx.framebuffer([color]))
        self.sky["first"], self.sky["second"], self.sky["grain"] = 0, 1, 2
        self.grain.use(2)
        ctx.enable(gl.PROGRAM_POINT_SIZE)

    def landscape(self, slot, index):
        name, _, _ = self.sections[index]
        spec = self.worlds[name]
        x, y, z, roll = LOCKED_CAMERA
        tex = self.images[spec["art"]]
        self.views[slot].use()
        self.ctx.clear(0.014, 0.036, 0.04)
        tex.use(0)
        self.p["art"] = 0
        self.p["t"] = 0.0
        self.p["frozen"] = 1.0
        self.p["aspect"] = (SIZE[0] / SIZE[1]) / (tex.width / tex.height)
        self.p["eye"] = (x, y, z)
        self.p["scene"] = spec["relief"]
        self.terrain.render()
        return roll

    def frame(self, f):
        gl = self.gl
        i = next((j for j, section in enumerate(self.sections) if f < section[2]), len(self.sections) - 1)
        roll = self.landscape(0, i)
        self.views[2].use()
        self.views[0].color_attachments[0].use(0)
        self.sky["blend"] = 0.0
        self.sky["roll"] = roll
        self.sky["direction"] = 1.0
        self.sky["t"] = 0.0
        self.sky["frozen"] = 1.0
        self.quad.render(gl.TRIANGLE_STRIP)
        return Image.frombytes("RGB", SIZE, self.views[2].read(components=3))
