"""Additive storyboard, landscape, PPT, and delivery audit checks."""

import hashlib
import json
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
        self.assertFalse(out.exists())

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

    def test_ppt_has_native_editable_text_notes_and_no_audio(self):
        from pptx import Presentation

        out = self.root / "out"
        before = self._wav_digests(self.root)
        export_storyboard_bundle(self.film, out, ppt=True)
        deck_path = out / "lesson.pptx"
        self.assertTrue(deck_path.is_file())
        presentation = Presentation(str(deck_path))
        self.assertEqual(len(presentation.slides), 3)
        self.assertAlmostEqual(
            presentation.slide_width / presentation.slide_height,
            16 / 9,
            places=2,
        )
        cover_text = "\n".join(
            shape.text
            for shape in presentation.slides[0].shapes
            if shape.has_text_frame
        )
        self.assertIn("测试科普", cover_text)
        project = json.loads(self.film.read_text(encoding="utf-8"))
        for slide_number, shot in enumerate(project["shots"], 1):
            slide = presentation.slides[slide_number]
            text_shapes = [
                shape for shape in slide.shapes if shape.has_text_frame
            ]
            visible = "\n".join(shape.text for shape in text_shapes)
            self.assertIn(shot["text"], visible)
            self.assertIn(f"关键词 · {shot['key']}", visible)
            bold_key = any(
                run.text == shot["key"] and run.font.bold
                for shape in text_shapes
                for paragraph in shape.text_frame.paragraphs
                for run in paragraph.runs
            )
            self.assertTrue(bold_key)
            notes = slide.notes_slide.notes_text_frame.text
            self.assertIn(shot["say"], notes)
            self.assertIn(f"第 {slide_number:02} 镜", notes)

        root = out / "storyboard"
        for index in range(0, 3):
            name = "00-cover.png" if index == 0 else f"{index:02}.png"
            with Image.open(root / "slides-16x9" / name) as image:
                self.assertEqual(image.size, (3840, 2160))
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["presentation"]["page_count"], 3)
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


if __name__ == "__main__":
    unittest.main()
