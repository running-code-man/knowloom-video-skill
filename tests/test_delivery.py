"""Additive storyboard, landscape, PPT, and delivery audit checks."""

import hashlib
import json
import os
import subprocess
import sys
import unittest
import wave
import zipfile
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from PIL import Image

from engine.timeline import FPS, RATE
from snapcut import export_storyboard_bundle, render
from tools import check as checker

ROOT = Path(__file__).resolve().parents[1]

NATIVE_LANDSCAPE_ART = '''"""Animated native landscape test plate."""

from PIL import Image, ImageDraw


def frame(cut, k):
    image = Image.new("RGB", (1920, 1080), (238, 228, 202))
    pen = ImageDraw.Draw(image)
    pen.rectangle((90, 230, 1830, 860), outline=(45, 32, 24), width=8)
    progress = max(0.0, min(1.0, (k - cut.accent + 2) / 10))
    width = round(480 * progress)
    if width:
        pen.rounded_rectangle(
            (700, 410, 700 + width, 570),
            radius=18,
            fill=(184, 48, 38),
        )
    return image
'''

STATIC_LANDSCAPE_ART = '''"""Static native plate rejected by the local-motion gate."""

from PIL import Image, ImageDraw


def frame(cut, k):
    image = Image.new("RGB", (1920, 1080), (238, 228, 202))
    ImageDraw.Draw(image).rectangle(
        (90, 230, 1830, 860), outline=(45, 32, 24), width=8
    )
    return image
'''


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class AdditiveDelivery(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "voice").mkdir()
        samples = round(0.58 * RATE)
        tone = 8000 * np.cos(2 * np.pi * 300 * np.arange(samples) / RATE)
        for index in range(1, 3):
            with wave.open(str(self.root / "voice" / f"{index:02}.wav"), "wb") as audio:
                audio.setparams((1, 2, RATE, 0, "NONE", ""))
                audio.writeframes(tone.astype("<i2").tobytes())
        self.film = self.root / "film.json"
        self._write_json(
            self.film,
            {
                "title": "测试科普",
                "cover_line": "同一套旁白",
                "description": "横屏与课件共用时间轴",
                "bpm": 100,
                "motion": {"stage": "locked", "focus": "local"},
                "shots": [
                    {
                        "say": f"第{index}句。",
                        "text": f"第{index}句",
                        "key": f"第{index}",
                        "scene": "card",
                        "headline": f"第{index}句",
                        "local_motion": {
                            "type": "pulse",
                            "points": [[540, 900]],
                            "radius": 28,
                            "rings": 2,
                            "color": "gold",
                        },
                    }
                    for index in range(1, 3)
                ],
            },
        )

    def _write_json(self, path, payload):
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def _wav_digests(root):
        return {
            path.name: digest(path)
            for path in sorted((root / "voice").glob("*.wav"))
        }

    @staticmethod
    def _fake_encoder(calls):
        @contextmanager
        def encoder(movie, _audio, size=(1080, 1920)):
            calls.append(size)

            class Stream:
                def write(self, _payload):
                    return None

            yield Stream()
            Path(movie).write_bytes(b"fake-movie")

        return encoder

    @staticmethod
    def _fake_mux(movie, _audio, target):
        Path(target).write_bytes(b"fake-no-music")

    def _add_landscape(self, script):
        project = json.loads(self.film.read_text(encoding="utf-8"))
        project["landscape"] = {"art": "art_landscape.py"}
        self._write_json(self.film, project)
        (self.root / "art_landscape.py").write_text(script, encoding="utf-8")

    def test_render_addons_require_kit_and_ppt_rejects_preview_modes(self):
        out = self.root / "out"
        with self.assertRaisesRegex(ValueError, "--kit"):
            render(self.film, out, landscape=True)
        with self.assertRaisesRegex(ValueError, "--kit"):
            render(self.film, out, ppt=True)
        with self.assertRaisesRegex(ValueError, "--sheet"):
            render(self.film, out, sheet_only=True, kit=True, ppt=True)
        with self.assertRaisesRegex(ValueError, "--sheet"):
            render(self.film, out, pilot=1, kit=True, ppt=True)
        for flags in (
            {"sheet_only": True},
            {"pilot": 1},
            {"kit": True},
            {"landscape": True},
            {"ppt": True},
            {"kit": True, "ppt": True},
        ):
            with self.subTest(flags=flags):
                with self.assertRaisesRegex(ValueError, "--ppt-only"):
                    render(self.film, out, ppt_only=True, **flags)
        self.assertFalse(out.exists())

    @staticmethod
    def _forbid_video_paths():
        def fail(*_args, **_kwargs):
            raise AssertionError("PPT-only must not enter the video pipeline")

        return (
            patch("snapcut.soundtrack", fail),
            patch("snapcut.encoder", fail),
            patch("snapcut._encode_movie", fail),
            patch("snapcut._mux_no_music", fail),
            patch("engine.timeline.subprocess.check_output", fail),
        )

    def test_ppt_only_exports_deck_without_any_video_or_preview_artifacts(self):
        from pptx import Presentation

        out = self.root / "ppt-only"
        before = self._wav_digests(self.root)
        patches = self._forbid_video_paths()
        for active in patches:
            active.start()
            self.addCleanup(active.stop)
        deck_path = render(self.film, out, ppt_only=True)

        self.assertEqual(deck_path, out / "lesson.pptx")
        self.assertTrue((out / "lesson.pptx").is_file())
        for index in (1, 2):
            with Image.open(
                out / "storyboard" / "slides-9x16" / f"{index:02}.png"
            ) as image:
                self.assertEqual(image.size, (2160, 3840))
        self.assertTrue(
            (out / "storyboard" / "slides-contact-sheet.jpg").is_file()
        )
        manifest = json.loads(
            (out / "storyboard" / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertNotIn("portrait", manifest)
        self.assertNotIn("landscape", manifest)
        presentation = manifest["presentation"]
        self.assertEqual(presentation["source_kind"], "portrait")
        self.assertEqual(presentation["page_ratio"], "9:16")
        self.assertEqual(presentation["page_count"], 2)
        self.assertTrue(presentation["image_only"])
        self.assertFalse(presentation["subtitles_included"])

        deck = Presentation(str(out / "lesson.pptx"))
        self.assertEqual(len(deck.slides), 2)
        self.assertAlmostEqual(
            deck.slide_width / deck.slide_height, 9 / 16, places=3
        )
        for forbidden in (
            "film.mp4",
            "no-music.mp4",
            "cover-9x16.jpg",
            "cover-3x4.jpg",
            "captions.srt",
            "cuts.json",
            "publish.txt",
            "sheet.jpg",
            "landscape",
            "storyboard/9x16",
            "storyboard/slides-16x9",
            "storyboard/contact-sheet.jpg",
        ):
            self.assertFalse((out / forbidden).exists(), forbidden)
        self.assertEqual(before, self._wav_digests(self.root))

    def test_ppt_only_with_native_landscape_art_is_16x9_without_video(self):
        out = self.root / "ppt-only-native"
        before = self._wav_digests(self.root)
        self._add_landscape(NATIVE_LANDSCAPE_ART)
        patches = self._forbid_video_paths()
        for active in patches:
            active.start()
            self.addCleanup(active.stop)
        render(self.film, out, ppt_only=True)

        manifest = json.loads(
            (out / "storyboard" / "manifest.json").read_text(encoding="utf-8")
        )
        presentation = manifest["presentation"]
        self.assertEqual(presentation["source_kind"], "native")
        self.assertEqual(presentation["page_ratio"], "16:9")
        self.assertEqual(presentation["output_size"], [3840, 2160])
        for index in (1, 2):
            with Image.open(
                out / "storyboard" / "slides-16x9" / f"{index:02}.png"
            ) as image:
                self.assertEqual(image.size, (3840, 2160))
        for forbidden in (
            "film.mp4",
            "no-music.mp4",
            "captions.srt",
            "cuts.json",
            "cover-9x16.jpg",
            "sheet.jpg",
            "landscape",
            "storyboard/9x16",
            "storyboard/slides-9x16",
            "storyboard/contact-sheet.jpg",
        ):
            self.assertFalse((out / forbidden).exists(), forbidden)
        self.assertEqual(before, self._wav_digests(self.root))

    def test_ppt_only_cli_runs_without_ffmpeg_on_path(self):
        out = self.root / "ppt-only-cli"
        empty_bin = self.root / "empty-bin"
        empty_bin.mkdir()
        env = os.environ.copy()
        env["PATH"] = str(empty_bin)
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "snapcut.py"),
                str(self.film),
                "--ppt-only",
                "--out",
                str(out),
            ],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((out / "lesson.pptx").is_file())
        self.assertTrue((out / "storyboard" / "slides-9x16" / "01.png").is_file())
        self.assertFalse((out / "film.mp4").exists())
        self.assertFalse((out / "cuts.json").exists())

    def test_default_kit_writes_4k_portrait_storyboard_without_addons(self):
        out = self.root / "out"
        calls = []
        with patch("snapcut.soundtrack", lambda *_args, **_kwargs: None), patch(
            "snapcut.encoder", self._fake_encoder(calls)
        ), patch("snapcut._mux_no_music", self._fake_mux):
            render(self.film, out, kit=True)

        self.assertEqual(calls, [(1080, 1920)])
        for index in (1, 2):
            with Image.open(
                out / "storyboard" / "9x16" / f"{index:02}.png"
            ) as image:
                self.assertEqual(image.size, (2160, 3840))
        self.assertTrue((out / "storyboard" / "contact-sheet.jpg").is_file())
        manifest_path = out / "storyboard" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        portrait = manifest["portrait"]
        self.assertEqual(portrait["source_size"], [1080, 1920])
        self.assertEqual(portrait["output_size"], [2160, 3840])
        self.assertEqual(portrait["scale"], 2)
        self.assertTrue(portrait["upscaled"])
        self.assertEqual(len(portrait["images"]), 2)
        first = portrait["images"][0]
        self.assertEqual(first["source_size"], [1080, 1920])
        self.assertEqual(first["output_size"], [2160, 3840])
        self.assertEqual(
            first["sha256"],
            digest(out / "storyboard" / "9x16" / "01.png"),
        )
        self.assertTrue((out / "no-music.mp4").is_file())
        self.assertFalse((out / "landscape").exists())
        self.assertFalse((out / "lesson.pptx").exists())
        self.assertFalse((out / "storyboard" / "slides-16x9").exists())

    def test_landscape_kit_uses_stage_fallback_and_preserves_wav(self):
        out = self.root / "out"
        before = self._wav_digests(self.root)
        calls = []
        with patch("snapcut.soundtrack", lambda *_args, **_kwargs: None), patch(
            "snapcut.encoder", self._fake_encoder(calls)
        ), patch("snapcut._mux_no_music", self._fake_mux):
            render(self.film, out, kit=True, landscape=True)

        self.assertEqual(calls, [(1080, 1920), (1920, 1080)])
        landscape = out / "landscape"
        for name in (
            "film.mp4",
            "no-music.mp4",
            "cover-16x9.jpg",
            "captions.srt",
            "cuts.json",
            "sheet.jpg",
            "publish.txt",
            "storyboard/contact-sheet.jpg",
            "storyboard/manifest.json",
        ):
            self.assertTrue((landscape / name).is_file(), name)
        for index in (1, 2):
            with Image.open(
                landscape / "storyboard" / "16x9" / f"{index:02}.png"
            ) as image:
                self.assertEqual(image.size, (3840, 2160))
        manifest = json.loads(
            (landscape / "storyboard" / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["landscape"]["mode"], "stage")
        self.assertNotIn("fallback_reason", manifest["landscape"])
        cuts = json.loads((landscape / "cuts.json").read_text(encoding="utf-8"))
        self.assertTrue(all(item["landscape_mode"] == "stage" for item in cuts))
        self.assertTrue(all("fallback_reason" not in item for item in cuts))
        self.assertEqual(before, self._wav_digests(self.root))

    def test_invalid_native_landscape_falls_back_as_one_set(self):
        self._add_landscape(STATIC_LANDSCAPE_ART)
        out = self.root / "out"
        with patch("snapcut.soundtrack", lambda *_args, **_kwargs: None), patch(
            "snapcut.encoder", self._fake_encoder([])
        ), patch("snapcut._mux_no_music", self._fake_mux):
            render(self.film, out, kit=True, landscape=True)
        landscape = out / "landscape"
        manifest = json.loads(
            (landscape / "storyboard" / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["landscape"]["mode"], "stage")
        self.assertIn("未通过固定舞台/局部动画验收", manifest["landscape"]["fallback_reason"])
        cuts = json.loads((landscape / "cuts.json").read_text(encoding="utf-8"))
        self.assertTrue(all(item["landscape_mode"] == "stage" for item in cuts))
        self.assertTrue(
            all("未通过固定舞台/局部动画验收" in item["fallback_reason"] for item in cuts)
        )

    def test_valid_native_landscape_exports_4k_and_missing_declaration_fails(self):
        self._add_landscape(NATIVE_LANDSCAPE_ART)
        out = self.root / "out"
        export_storyboard_bundle(self.film, out, landscape=True)
        manifest = json.loads(
            (out / "landscape" / "storyboard" / "manifest.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(manifest["landscape"]["mode"], "native")
        for index in (1, 2):
            with Image.open(
                out / "landscape" / "storyboard" / "16x9" / f"{index:02}.png"
            ) as image:
                self.assertEqual(image.size, (3840, 2160))

        project = json.loads(self.film.read_text(encoding="utf-8"))
        project["landscape"] = {"art": "missing-landscape.py"}
        self._write_json(self.film, project)
        with self.assertRaisesRegex(FileNotFoundError, "找不到横屏画稿"):
            export_storyboard_bundle(self.film, self.root / "missing-out", landscape=True)

    def test_portrait_ppt_is_image_only_full_frame_with_notes_and_no_audio(self):
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE

        out = self.root / "out"
        before = self._wav_digests(self.root)
        self._write_json(
            self.root / "brief.json",
            {
                "editorial": {
                    "objective": "理解闭合回路、电流与能量转化。",
                    "must_cover": [
                        "第1句说明：闭合回路中才有持续电流。",
                        "第2句说明：电源提供电压和电能，不是制造电子。",
                    ],
                    "accuracy_rules": [
                        "第1句：电流不是被用光，而是电能转化为其他形式。",
                        "第2句：电源不是制造电子，而是推动电荷定向移动。",
                    ],
                    "misconceptions": [
                        "误区：第1句里电流会被用光。纠正：消耗的是电能，不是电流本身。",
                        "误区：第2句里电源制造电子。纠正：电源提供电压和电能。",
                    ],
                    "examples": [
                        "第1句生活联系：手电筒使用干电池供电。",
                        "第2句生活联系：充电宝为手机提供电能。",
                    ],
                    "safety": [
                        "第1句安全：实验只用 1.5V 干电池，不接触市电。",
                        "第2句安全：不要拆开充电宝或接触裸露电路。",
                    ],
                    "local_teaching_actions": [
                        "第1句画面讲解：闭合路径的箭头开始流动。",
                        "第2句画面讲解：电池释放能量，小灯亮起。",
                    ],
                    "sources": [
                        "第1句来源示例：义务教育物理教材电路章节。",
                        "第2句来源示例：基础电学教学资料。",
                    ],
                }
            },
        )
        export_storyboard_bundle(self.film, out, ppt=True)
        deck_path = out / "lesson.pptx"
        self.assertTrue(deck_path.is_file())
        presentation = Presentation(str(deck_path))
        self.assertEqual(len(presentation.slides), 2)
        self.assertAlmostEqual(
            presentation.slide_width / presentation.slide_height,
            9 / 16,
            places=3,
        )
        project = json.loads(self.film.read_text(encoding="utf-8"))
        for slide_number, shot in enumerate(project["shots"], 1):
            slide = presentation.slides[slide_number - 1]
            self.assertEqual(len(slide.shapes), 1)
            picture = slide.shapes[0]
            self.assertEqual(picture.shape_type, MSO_SHAPE_TYPE.PICTURE)
            self.assertEqual(picture.image.size, (2160, 3840))
            self.assertEqual(picture.left, 0)
            self.assertEqual(picture.top, 0)
            self.assertEqual(picture.width, presentation.slide_width)
            self.assertEqual(picture.height, presentation.slide_height)
            self.assertFalse(
                any(shape.has_text_frame for shape in slide.shapes)
            )
            notes = slide.notes_slide.notes_text_frame.text
            self.assertIn(shot["say"], notes)
            self.assertIn(f"第 {slide_number:02} 镜", notes)
            self.assertIn(f"关键词：{shot['key']}", notes)
            self.assertIn("本页相关拓展知识", notes)
            self.assertIn(f"第{slide_number}句说明", notes)
            self.assertIn("准确表述提醒", notes)
            self.assertIn(f"第{slide_number}句：", notes)
            self.assertTrue(
                "生活联系" in notes
                or "课堂安全" in notes
                or "易错点与纠正" in notes
            )

        root = out / "storyboard"
        self.assertFalse((root / "slides-16x9").exists())
        for index in (1, 2):
            with Image.open(root / "slides-9x16" / f"{index:02}.png") as image:
                self.assertEqual(image.size, (2160, 3840))
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["presentation"]["page_count"], 2)
        self.assertEqual(manifest["presentation"]["source_kind"], "portrait")
        self.assertEqual(
            manifest["presentation"]["source_mode"],
            "clean-portrait-full-frame",
        )
        self.assertEqual(manifest["presentation"]["output_size"], [2160, 3840])
        self.assertEqual(manifest["presentation"]["page_ratio"], "9:16")
        self.assertTrue(manifest["presentation"]["full_bleed"])
        self.assertTrue(manifest["presentation"]["image_only"])
        self.assertEqual(manifest["presentation"]["overlay_elements"], [])
        self.assertFalse(manifest["presentation"]["subtitles_included"])
        self.assertTrue(manifest["presentation"]["upscaled"])
        self.assertIn("不横裁、不拉伸", manifest["presentation"]["note"])
        self.assertIn("不把插值放大描述成原生 4K", manifest["presentation"]["note"])
        for entry in manifest["presentation"]["images"]:
            self.assertEqual(
                entry["method"], "full-bleed-clean-portrait"
            )
            self.assertEqual(entry["source_size"], [1080, 1920])
            self.assertEqual(entry["output_size"], [2160, 3840])
            self.assertTrue(entry["clean_frame"])
            self.assertFalse(entry["subtitles_included"])
            self.assertNotIn("crop", entry)
            self.assertNotIn("editable_text", entry)
        self.assertTrue((root / "slides-contact-sheet.jpg").is_file())
        with zipfile.ZipFile(deck_path) as archive:
            names = archive.namelist()
            self.assertFalse(
                any(
                    name.startswith("ppt/media/")
                    and Path(name).suffix.lower()
                    in {".wav", ".mp3", ".m4a", ".aac", ".ogg"}
                    for name in names
                )
            )
            self.assertFalse(any("audio" in name.lower() for name in names))
            for name in names:
                if name.endswith(".xml"):
                    payload = archive.read(name).decode("utf-8", errors="ignore")
                    self.assertNotIn("<p:audio", payload)
                    self.assertNotIn("<a:audioFile", payload)
        self.assertEqual(before, self._wav_digests(self.root))

    def test_native_landscape_ppt_is_image_only_16x9_without_cover_page(self):
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE

        self._add_landscape(NATIVE_LANDSCAPE_ART)
        out = self.root / "out"
        export_storyboard_bundle(self.film, out, ppt=True)
        manifest = json.loads(
            (out / "storyboard" / "manifest.json").read_text(encoding="utf-8")
        )
        presentation = manifest["presentation"]
        self.assertEqual(presentation["source_kind"], "native")
        self.assertEqual(presentation["source_mode"], "native-landscape")
        self.assertEqual(presentation["source_size"], [1920, 1080])
        self.assertEqual(presentation["output_size"], [3840, 2160])
        self.assertEqual(presentation["page_ratio"], "16:9")
        self.assertEqual(presentation["page_count"], 2)
        self.assertTrue(presentation["full_bleed"])
        self.assertTrue(presentation["image_only"])
        self.assertEqual(presentation["overlay_elements"], [])
        for entry in presentation["images"]:
            self.assertEqual(entry["method"], "full-bleed-native-landscape")
            self.assertEqual(entry["source_size"], [1920, 1080])
            self.assertEqual(entry["output_size"], [3840, 2160])
            self.assertNotIn("crop", entry)

        deck = Presentation(str(out / "lesson.pptx"))
        self.assertEqual(len(deck.slides), 2)
        self.assertAlmostEqual(
            deck.slide_width / deck.slide_height,
            16 / 9,
            places=3,
        )
        for slide in deck.slides:
            self.assertEqual(len(slide.shapes), 1)
            picture = slide.shapes[0]
            self.assertEqual(picture.shape_type, MSO_SHAPE_TYPE.PICTURE)
            self.assertEqual(picture.image.size, (3840, 2160))
            self.assertEqual(picture.width, deck.slide_width)
            self.assertEqual(picture.height, deck.slide_height)
            self.assertFalse(
                any(shape.has_text_frame for shape in slide.shapes)
            )
        self.assertFalse((out / "storyboard" / "slides-16x9" / "00-cover.png").exists())
        self.assertTrue((out / "storyboard" / "slides-16x9" / "01.png").is_file())
        self.assertTrue((out / "storyboard" / "slides-16x9" / "02.png").is_file())

    def test_teacher_notes_skip_course_wide_boilerplate(self):
        from types import SimpleNamespace

        from tools import deck

        project = {
            "title": "认识光敏电阻",
            "topic": "用 Arduino 和万用表理解分压测量。",
        }
        brief = {
            "title": "认识光敏电阻",
            "editorial": {
                "objective": "理解光敏电阻为什么需要分压电阻，并会用万用表测量。",
                "must_cover": [
                    "万用表测电阻前先断电，最好取下电阻或让一端脱离电路。",
                    "Arduino 模拟输入口读取的是电压，不能直接读电阻。",
                ],
                "accuracy_rules": [
                    "万用表电阻挡必须在断电、无残余电压的电路中测量。",
                ],
                "misconceptions": [
                    "误区：Arduino 模拟口能直接测电阻。纠正：模拟口测的是电压。",
                ],
                "examples": [
                    "万用表测一颗固定电阻：断电并隔离后，表笔夹两端读出阻值。",
                ],
                "safety": [
                    "在路测量可能受到其他元件影响，最好取下电阻或让一端悬空；拆接电路时先断电。",
                    "使用传感器模块前查清供电电压和输出引脚，不要盲目改接。",
                ],
                "local_teaching_actions": [
                    "万用表两支表笔在断电后接触电阻两端，显示屏出现阻值读数。",
                    "Arduino 模拟口只接收电压信号，读数停止响应。",
                ],
                "sources": [
                    "Arduino, analogRead() Language Reference: https://docs.arduino.cc/language-reference/en/functions/analog-io/analogRead/",
                ],
            },
        }
        cut = SimpleNamespace(
            shot={
                "text": "先断电，或让电阻一端悬空",
                "key": "一端悬空",
                "say": "用万用表测量前先断电，把电阻取下，或让一端脱离电路。",
                "scene": "meter_ready",
            },
            start=0,
            stop=150,
            length=150,
        )
        notes = deck._shot_teacher_notes(cut, 13, 19, project, brief)
        self.assertIn("万用表测电阻前先断电", notes)
        self.assertIn("在路测量可能受到其他元件影响", notes)
        self.assertIn("万用表两支表笔在断电后接触电阻两端", notes)
        self.assertNotIn("Arduino 模拟输入口读取的是电压", notes)
        self.assertNotIn("误区：Arduino 模拟口能直接测电阻", notes)
        self.assertNotIn("使用传感器模块前查清供电电压", notes)
        self.assertNotIn("Arduino 模拟口只接收电压信号", notes)
        self.assertNotIn("analogRead()", notes)

    def test_check_tool_accepts_both_frame_sizes(self):
        self.assertEqual(
            checker.FRAME_SIZES,
            {(1080, 1920): (54, 96), (1920, 1080): (96, 54)},
        )
        wav = self.root / "one-second.wav"
        samples = RATE
        tone = 5000 * np.cos(2 * np.pi * 300 * np.arange(samples) / RATE)
        with wave.open(str(wav), "wb") as audio:
            audio.setparams((1, 2, RATE, 0, "NONE", ""))
            audio.writeframes(tone.astype("<i2").tobytes())
        for size in ((1080, 1920), (1920, 1080)):
            with self.subTest(size=size):
                movie = self.root / f"check-{size[0]}.mp4"
                subprocess.run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-y",
                        "-f",
                        "lavfi",
                        "-i",
                        f"color=c=0x24343a:s={size[0]}x{size[1]}:r={FPS}:d=1",
                        "-i",
                        str(wav),
                        "-shortest",
                        "-c:v",
                        "libx264",
                        "-pix_fmt",
                        "yuv420p",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "128k",
                        "-movflags",
                        "+faststart",
                        str(movie),
                    ],
                    check=True,
                )
                checker.check(movie, FPS)

    def test_cli_help_exposes_landscape_and_ppt(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "snapcut.py"), "--help"],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--landscape", result.stdout)
        self.assertIn("--ppt", result.stdout)
        self.assertIn("--ppt-only", result.stdout)


if __name__ == "__main__":
    unittest.main()
