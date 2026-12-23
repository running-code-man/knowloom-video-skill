"""Local pipeline checks with generated audio and pictures. Requires FFmpeg."""

import itertools
import json
import math
import unittest
import wave
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image

from engine import design, media, scroll
from engine.motion import (
    MotionPolicy,
    animation_sample_frames,
    normalize_local_motion,
    resolve_motion,
    reveal,
    validate_local_animation,
)
from engine.scroll import resolve_worlds
from engine.timeline import FPS, RATE, SAMPLES, soundtrack, subtitles, timeline
from snapcut import load_art, pictures, render
from tools.align import keyword_time
from tools.new import scaffold


class Pipeline(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "voice").mkdir()
        self.samples = round(0.58 * RATE)
        tone = 8000 * np.cos(2 * np.pi * 300 * np.arange(self.samples) / RATE)
        for name in ("01.wav", "02.wav"):
            with wave.open(str(self.root / "voice" / name), "wb") as audio:
                audio.setparams((1, 2, RATE, 0, "NONE", ""))
                audio.writeframes(tone.astype("<i2").tobytes())
        self.shots = [{"text": "看车轮", "key": "车轮"}, {"text": "它停了"}]

    def test_absolute_half_beat_grid(self):
        shots = [dict(self.shots[0], audio="voice/01.wav") for _ in range(6)]
        cuts = timeline({"bpm": 137, "shots": shots}, self.root)
        self.assertEqual(len(cuts), len(shots))
        self.assertEqual(cuts[0].start, 0)
        for cut, following in itertools.pairwise(cuts):
            self.assertEqual(cut.stop, following.start)
            self.assertGreaterEqual(cut.length * SAMPLES, len(cut.voice))
            self.assertLessEqual(abs(math.remainder(cut.stop, FPS * 30 / 137)), 0.500001)

    def test_pilot_keeps_whole_line_and_skips_unneeded_audio(self):
        self.shots.append({"text": "没录第三句"})
        cuts = timeline({"shots": self.shots}, self.root, pilot=1)
        self.assertEqual(len(cuts), 2)
        self.assertLess(cuts[1].start, FPS)
        self.assertEqual(len(cuts[1].voice), self.samples)
        self.assertGreaterEqual(cuts[1].length * SAMPLES, self.samples)

    def test_missing_audio_and_invalid_keyword_time(self):
        with self.assertRaisesRegex(ValueError, "missing.wav"):
            timeline({"shots": [dict(self.shots[0], audio="missing.wav")]}, self.root)
        for at in (-0.01, 0.58):
            with self.subTest(at=at), self.assertRaisesRegex(ValueError, "key_at"):
                timeline({"shots": [dict(self.shots[0], key_at=at)]}, self.root)

    def test_srt_uses_shared_boundary_and_includes_tail(self):
        cuts = timeline({"shots": self.shots}, self.root)
        self.assertEqual(
            subtitles(cuts),
            "1\n00:00:00,000 --> 00:00:00,733\n看车轮\n\n"
            "2\n00:00:00,733 --> 00:00:01,967\n它停了\n\n",
        )

    @patch("snapcut.design.SIZE", (36, 64))
    def test_insert_replaces_picture_on_keyword_frame(self):
        red, blue = (255, 0, 0), (0, 0, 255)
        Image.new("RGB", (64, 36), red).save(self.root / "a.png")
        Image.new("RGB", (36, 64), blue).save(self.root / "b.png")
        shot = dict(self.shots[0], media="a.png", insert="b.png", key_at=0.3)
        (cut,) = timeline({"shots": [shot]}, self.root)
        pixels = [img.getpixel((18, 32)) for img in pictures(cut, self.root, clean=True)]
        self.assertEqual(pixels, [red] * 9 + [blue] * (cut.length - 9))
        preview = next(pictures(cut, self.root, sample=True, clean=True))
        self.assertEqual(preview.getpixel((18, 32)), blue)

    def test_render_stream_actually_applies_local_motion(self):
        film_path = self.root / "film.json"
        film_path.write_text(
            json.dumps(
                {
                    "title": "固定舞台",
                    "bpm": 120,
                    "shots": [
                        {
                            "text": "看车轮",
                            "key": "车轮",
                            "scene": "card",
                            "headline": "固定舞台",
                            "local_motion": {
                                "type": "pulse",
                                "points": [[540, 900]],
                                "radius": 28,
                                "rings": 2,
                                "color": "gold",
                            },
                        }
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        captured = []

        @contextmanager
        def fake_encoder(movie, _audio):
            class Stream:
                def write(self, payload):
                    captured.append(payload)

            yield Stream()
            Path(movie).write_bytes(b"fake")

        with patch("snapcut.soundtrack", lambda *_args, **_kwargs: None), patch(
            "snapcut.encoder", fake_encoder
        ):
            render(film_path, self.root / "out")

        self.assertGreaterEqual(len(captured), 2)
        first = np.frombuffer(captured[0], dtype=np.uint8).reshape(1920, 1080, 3)
        last = np.frombuffer(captured[-1], dtype=np.uint8).reshape(1920, 1080, 3)
        delta = np.max(
            np.abs(first[360:1390].astype(np.int16) - last[360:1390].astype(np.int16)),
            axis=2,
        )
        self.assertGreaterEqual(np.count_nonzero(delta >= 10), 180)

    def test_mix_duration_with_and_without_music(self):
        cuts = timeline({"shots": self.shots}, self.root)
        target = self.root / "mix.wav"
        for music in (True, False):
            soundtrack(cuts, 120, target, music=music)
            with wave.open(str(target), "rb") as audio:
                self.assertEqual(audio.getnframes(), cuts[-1].stop * SAMPLES)
                pcm = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2")
                self.assertTrue(pcm[: self.samples].any())
                tail = pcm[cuts[-1].start * SAMPLES + self.samples :]
                self.assertEqual(bool(tail.any()), music)

    def test_alignment_uses_first_match_across_tokens(self):
        result = SimpleNamespace(
            tokens=["看", "这车", "轮", "车轮"], timestamps=[0, 0.1342, 0.24, 0.46]
        )
        self.assertEqual(keyword_time(result, "车轮", 0.58), 0.134)
        self.assertIsNone(keyword_time(result, "车轮", 0.1))
        self.assertIsNone(keyword_time(result, "速度", 0.58))
        result.timestamps.pop()
        self.assertIsNone(keyword_time(result, "车轮", 0.58))

    def test_custom_worlds_resolve_and_validate(self):
        worlds = resolve_worlds(
            {
                "worlds": {
                    "core": {"art": "art/core.jpg", "track": "tree", "relief": "canopy"},
                    "space": {
                        "art": "art/space.jpg",
                        "track": "city",
                        "relief": "panorama",
                        "label": "深空",
                        "label_side": "right",
                        "weather": "rain",
                    },
                }
            }
        )
        self.assertEqual(worlds["core"]["relief"], 0)
        self.assertEqual(worlds["space"]["relief"], 3)
        self.assertEqual(worlds["space"]["label_side"], "right")
        self.assertEqual(worlds["space"]["weather"], "rain")
        with self.assertRaisesRegex(ValueError, "未知构图预设"):
            resolve_worlds({"worlds": {"bad": {"track": "missing"}}})
        with self.assertRaisesRegex(ValueError, "weather"):
            resolve_worlds({"worlds": {"bad": {"weather": "snow"}}})

    def test_motion_contract_defaults_and_rejects_full_stage_motion(self):
        policy = resolve_motion({})
        self.assertEqual(policy.stage, "locked")
        self.assertEqual(policy.focus, "local")
        self.assertEqual(policy.action_bottom, 1390)
        self.assertEqual(policy.subtitle_top, 1450)
        self.assertEqual(resolve_motion(None), policy)
        self.assertEqual(
            resolve_motion({"motion": {"stage": "locked", "focus": "local"}}),
            policy,
        )
        for motion, message in (
            ({"stage": "moving"}, "motion.stage"),
            ({"focus": "global"}, "motion.focus"),
            ({"zoom": "slow"}, "未知字段"),
        ):
            with self.subTest(motion=motion), self.assertRaisesRegex(ValueError, message):
                resolve_motion({"motion": motion})
        with self.assertRaisesRegex(ValueError, "对象"):
            resolve_motion({"motion": "locked"})
        with self.assertRaisesRegex(ValueError, "顶层"):
            resolve_motion(["not", "a", "project"])

    def test_reveal_triggers_at_keyword_and_holds(self):
        cut = SimpleNamespace(accent=20, length=60)
        self.assertEqual(reveal(cut, 10, lead=2, span=18), 0.0)
        self.assertAlmostEqual(reveal(cut, 38, lead=2, span=18), 1.0)
        self.assertEqual(reveal(cut, 17, lead=2, span=18), 0.0)
        self.assertGreater(reveal(cut, 20, lead=2, span=18), 0.0)
        self.assertLess(reveal(cut, 20, lead=2, span=18), 0.5)
        fallback = SimpleNamespace(length=30)
        self.assertGreater(reveal(fallback, 30), 0.99)

    def test_local_animation_gate_rejects_static_and_border_motion(self):
        base = np.zeros((1920, 1080, 3), dtype=np.uint8)
        first = base.copy()
        local = base.copy()
        local[800:830, 500:530] = 255
        report = validate_local_animation([first, local], label="测试")
        self.assertGreaterEqual(report["changed_pixels"], 900)
        self.assertEqual(report["title_changed_pixels"], 0)
        self.assertEqual(report["lower_changed_pixels"], 0)

        with self.assertRaisesRegex(ValueError, "未检测到局部教学动画"):
            validate_local_animation([first, base.copy()], label="静态")

        title = base.copy()
        title[100:110, 100:110] = 255
        with self.assertRaisesRegex(ValueError, "标题区"):
            validate_local_animation([first, title], label="标题")

        lower = base.copy()
        lower[1500:1510, 100:110] = 255
        with self.assertRaisesRegex(ValueError, "底部区域"):
            validate_local_animation([first, lower], label="字幕区")

    def test_insert_hard_cut_still_requires_local_keyword_motion(self):
        policy = MotionPolicy(
            width=120,
            height=200,
            action_top=40,
            action_bottom=140,
            subtitle_top=160,
        )
        cut = SimpleNamespace(
            accent=10,
            length=40,
            shot={"insert": "after.png"},
        )
        samples = animation_sample_frames(cut)
        self.assertEqual(len(samples), 6)
        frames = []
        for sample in samples:
            frame = np.zeros((200, 120, 3), dtype=np.uint8)
            frame[40:140, :, 0] = 210 if sample < cut.accent else 25
            if sample >= cut.accent + 7:
                frame[70:100, 45:75] = 255
            frames.append(frame)
        validate_local_animation(
            frames,
            policy,
            label="硬切",
            cut=cut,
        )

        # A clean insert without a local knowledge action is still rejected.
        static = []
        for sample in samples:
            frame = np.zeros((200, 120, 3), dtype=np.uint8)
            frame[40:140, :, 0] = 210 if sample < cut.accent else 25
            static.append(frame)
        with self.assertRaisesRegex(ValueError, "未检测到局部教学动画"):
            validate_local_animation(
                static,
                policy,
                label="静态硬切",
                cut=cut,
            )

    def test_local_motion_must_stay_above_subtitle_safe_area(self):
        action = {
            "type": "pulse",
            "points": [[540, 1385]],
            "radius": 20,
        }
        with self.assertRaisesRegex(ValueError, "主体动作区"):
            normalize_local_motion(action)

    def test_static_picture_frames_are_pixel_locked(self):
        source = Image.new("RGB", (128, 72))
        pixels = source.load()
        for y in range(source.height):
            for x in range(source.width):
                pixels[x, y] = ((x * 7) % 256, (y * 11) % 256, ((x + y) * 5) % 256)
        path = self.root / "asymmetric.png"
        source.save(path)
        frames = list(media.frames(path, 4, (36, 64), FPS))
        self.assertEqual(len(frames), 4)
        first = np.asarray(frames[0])
        for frame in frames[1:]:
            self.assertTrue(np.array_equal(first, np.asarray(frame)))

    def test_card_background_does_not_move_with_progress(self):
        shot = {"headline": "固定舞台", "text": "固定舞台"}
        early = design.card(shot, 0.1)
        late = design.card(shot, 0.95)
        self.assertTrue(
            np.array_equal(np.asarray(early)[:600], np.asarray(late)[:600])
        )

    def test_silk_shaders_support_locked_stage(self):
        self.assertEqual(scroll.LOCKED_CAMERA, (0.0, 0.0, 0.044, 0.0))
        for name in ("landscape", "sky"):
            source = (scroll.GLSL / f"{name}.frag").read_text(encoding="utf-8")
            self.assertIn("uniform float frozen;", source)
            self.assertIn("(1.-clamp(frozen,0.,1.))", source.replace(" ", ""))

    def test_scaffold_and_dynamic_art_loader(self):
        dest = self.root / "new_silk"
        film = scaffold(dest, "测试选题", "silk", force=False)
        self.assertTrue(film.is_file())
        self.assertTrue((dest / "art").is_dir())
        self.assertTrue((dest / "voice").is_dir())
        silk = json.loads(film.read_text(encoding="utf-8"))
        self.assertEqual(silk["motion"], {"stage": "locked", "focus": "local"})
        self.assertTrue(all(world["local_motion"] for world in silk["worlds"].values()))
        with self.assertRaises(FileExistsError):
            scaffold(dest, "重复", "silk", force=False)

        drive_film = scaffold(self.root / "new_drive", "卡点选题", "drive", force=False)
        drive = json.loads(drive_film.read_text(encoding="utf-8"))
        self.assertEqual(drive["motion"], {"stage": "locked", "focus": "local"})
        self.assertTrue(all(shot["local_motion"] for shot in drive["shots"]))

        custom = self.root / "custom_drive"
        custom.mkdir()
        (custom / "art.py").write_text(
            "def frame(cut, k):\n    return (cut, k)\n", encoding="utf-8"
        )
        fn = load_art(custom)
        self.assertEqual(fn("ok", 3), ("ok", 3))

    def test_scaffold_paper_style_creates_renderable_project(self):
        dest = self.root / "new_paper"
        film = scaffold(dest, "影子去哪了", "paper", force=False)
        data = json.loads(film.read_text(encoding="utf-8"))
        self.assertEqual(data["style"], "paper")
        self.assertEqual(data["motion"], {"stage": "locked", "focus": "local"})
        self.assertEqual([shot["scene"] for shot in data["shots"]], ["opening", "explain"])
        self.assertTrue((dest / "art.py").is_file())
        self.assertTrue((dest / "voice").is_dir())

        frame = load_art(dest)
        cut = SimpleNamespace(
            shot={"scene": "opening", "headline": "影子去哪了"},
            length=30,
        )
        img = frame(cut, 14)
        self.assertEqual(img.size, (1080, 1920))
        self.assertEqual(img.mode, "RGB")

    def test_paper_scaffold_passes_local_animation_gate(self):
        dest = self.root / "animated_paper"
        film = scaffold(dest, "影子去哪了", "paper", force=False)
        data = json.loads(film.read_text(encoding="utf-8"))
        frame = load_art(dest)
        for index, shot in enumerate(data["shots"], 1):
            cut = SimpleNamespace(
                shot=shot,
                length=36,
                accent=10,
                start=0,
                stop=36,
            )
            frames = [frame(cut, k) for k in animation_sample_frames(cut)]
            report = validate_local_animation(
                frames,
                label=f"第 {index:02} 镜（手绘羊皮纸脚手架）",
                cut=cut,
            )
            self.assertGreaterEqual(report["changed_pixels"], 600)
            self.assertEqual(report["title_changed_pixels"], 0)
            self.assertEqual(report["lower_changed_pixels"], 0)
