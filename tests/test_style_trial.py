"""Topic-specific, shared-WAV style trial checks."""

import hashlib
import json
import subprocess
import sys
import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw

from engine.timeline import RATE
from snapcut import load_art
from tools.style_trial import (
    ROOT,
    SCHEMA,
    STYLE_SPECS,
    TOPIC_SOURCE_SCHEMA,
    _selected_styles,
    prepare_sources,
    run_trial,
    select_trial,
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


CPU_ART = '''"""Synthetic topic-specific test scenes."""

from PIL import Image, ImageDraw


COLOR = {color!r}
SCENES = {scenes!r}


def frame(cut, k):
    name = cut.shot.get("scene")
    if name not in SCENES:
        raise ValueError(f"unknown test scene: {{name}}")
    img = Image.new("RGB", (1080, 1920), COLOR)
    pen = ImageDraw.Draw(img)
    pen.rectangle((120, 560, 960, 1100), outline=(45, 32, 24), width=8)
    x = 190 + (k % 180) * 3 if {animate!r} else 190
    pen.ellipse((x, 830, x + 72, 902), fill=(184, 48, 38))
    pen.text((100, 230), cut.shot.get("headline", "topic"), fill=(45, 32, 24))
    return img
'''

LANDSCAPE_ART = '''"""Animated native 16:9 test artwork."""

from PIL import Image, ImageDraw


def frame(cut, k):
    image = Image.new("RGB", (1920, 1080), (238, 228, 202))
    pen = ImageDraw.Draw(image)
    pen.rectangle((80, 250, 1840, 860), outline=(45, 32, 24), width=8)
    progress = max(0.0, min(1.0, (k - cut.accent + 2) / 10))
    width = round(420 * progress)
    if width:
        pen.rounded_rectangle(
            (700, 420, 700 + width, 560),
            radius=18,
            fill=(184, 48, 38),
        )
    return image
'''


class StyleTrial(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "voice").mkdir()
        samples = round(0.58 * RATE)
        tone = 8000 * np.cos(2 * np.pi * 300 * np.arange(samples) / RATE)
        for index in range(1, 5):
            with wave.open(str(self.root / "voice" / f"{index:02}.wav"), "wb") as audio:
                audio.setparams((1, 2, RATE, 0, "NONE", ""))
                audio.writeframes(tone.astype("<i2").tobytes())
        self.shots = [
            {"say": f"第{i}句旁白。", "text": f"第{i}句旁白", "key": "旁白"}
            for i in range(1, 5)
        ]
        self.film = self.root / "film.json"
        self._write_json(
            self.film,
            {
                "title": "测试选题",
                "cover_line": "同一份旁白",
                "description": "检查当前课题真实分镜",
                "bpm": 100,
                "shots": self.shots,
            },
        )

    @staticmethod
    def _write_json(path, payload):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    def _cpu_source(self, slug, color, style=None, animate=True):
        source = self.root / "sources" / slug
        scenes = [f"{slug.replace('-', '_')}_scene_{i}" for i in range(1, 5)]
        film = {
            "title": "测试选题",
            "bpm": 100,
            "shots": [
                {
                    "say": shot["say"],
                    "text": shot["text"],
                    "key": shot["key"],
                    "scene": scene,
                    "headline": f"{slug}-{index}",
                }
                for index, (shot, scene) in enumerate(zip(self.shots, scenes), 1)
            ],
        }
        if style:
            film["style"] = style
        self._write_json(source / "film.json", film)
        (source / "art.py").write_text(
            CPU_ART.format(color=color, scenes=tuple(scenes), animate=animate),
            encoding="utf-8",
        )
        return source

    def _silk_source(self, slug, colors):
        source = self.root / "sources" / slug
        art = source / "art"
        art.mkdir(parents=True)
        worlds = {}
        source_shots = []
        for index, (shot, color) in enumerate(zip(self.shots, colors), 1):
            name = f"scene_{index}"
            filename = f"{index:02}-{name}.jpg"
            image = Image.new("RGB", (270, 480), color)
            pen = ImageDraw.Draw(image)
            pen.rectangle((45, 130, 225, 310), outline=(245, 225, 170), width=5)
            pen.text((24, 48), f"{slug}-{index}", fill=(250, 240, 210))
            image.save(art / filename, quality=88)
            worlds[name] = {
                "art": f"art/{filename}",
                "relief": ("canopy", "macro", "close", "panorama")[index - 1],
                "local_motion": [
                    {
                        "type": "pulse",
                        "points": [[540, 900]],
                        "radius": 16,
                        "color": "gold",
                    }
                ],
            }
            source_shots.append(
                {
                    "say": shot["say"],
                    "text": shot["text"],
                    "key": shot["key"],
                    "world": name,
                }
            )
        self._write_json(
            source / "film.json",
            {
                "title": "测试选题",
                "bpm": 100,
                "style": "silk",
                "motes": "amber",
                "leaves": False,
                "worlds": worlds,
                "shots": source_shots,
            },
        )
        return source

    def _add_native_landscape(self, source, relative="landscape_draw.py", script=LANDSCAPE_ART):
        film_path = source / "film.json"
        film = json.loads(film_path.read_text(encoding="utf-8"))
        film["landscape"] = {"art": relative}
        self._write_json(film_path, film)
        target = source / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(script, encoding="utf-8")
        return target

    def test_default_catalogue_has_five_stable_styles(self):
        self.assertEqual(
            [item["id"] for item in STYLE_SPECS],
            ["guofeng", "cosmic-amber", "deep-sea", "papercut", "paper"],
        )
        self.assertEqual(
            [item["id"] for item in _selected_styles(None)],
            ["guofeng", "cosmic-amber", "deep-sea", "papercut", "paper"],
        )

    def test_prepare_writes_only_topic_art_contracts(self):
        source_root = prepare_sources(self.film, styles="paper,cosmic-amber")
        self.assertEqual(source_root, self.root / "trial-sources")
        self.assertFalse((self.root / ".style-trials").exists())
        for slug in ("paper", "cosmic-amber"):
            target = source_root / slug
            marker = json.loads(
                (target / ".trial-source.json").read_text(encoding="utf-8")
            )
            skeleton = json.loads(
                (target / "film.json").read_text(encoding="utf-8")
            )
            self.assertEqual(marker["schema"], TOPIC_SOURCE_SCHEMA)
            self.assertEqual(marker["style"], slug)
            self.assertEqual(marker["status"], "needs_topic_art")
            self.assertEqual(len(marker["shots"]), 4)
            self.assertEqual(marker["shots"][0]["text"], self.shots[0]["text"])
            self.assertEqual(len(skeleton["shots"]), 4)
            self.assertEqual(marker["motion"], {"stage": "locked", "focus": "local"})
            self.assertTrue(marker["local_motion_required"])
            self.assertEqual(marker["animation_gate"], "fixed-stage-local")
            if slug == "cosmic-amber":
                self.assertTrue(any("local_motion" in item for item in marker["required"]))
            else:
                self.assertTrue(any("cut.accent" in item for item in marker["required"]))
            self.assertNotIn("world", skeleton["shots"][0])
            self.assertNotIn("scene", skeleton["shots"][0])
            self.assertFalse((target / "art.py").exists())
            self.assertFalse((target / "art").exists())
            self.assertFalse((target / "preview").exists())
        prepared_again = prepare_sources(self.film, styles="paper")
        self.assertEqual(prepared_again, source_root)

    def test_missing_topic_sources_fail_without_creating_trials(self):
        with self.assertRaisesRegex(FileNotFoundError, "不会回退为占位模板"):
            run_trial(self.film, styles="paper")
        self.assertFalse((self.root / ".style-trials").exists())

    def test_real_cpu_trial_is_topic_specific_and_selectable(self):
        source = self._cpu_source("paper", (238, 228, 202), style="paper")
        before = {
            path.name: digest(path)
            for path in sorted((self.root / "voice").glob("*.wav"))
        }
        (self.root / "art.py").write_text("# original art\n", encoding="utf-8")
        (self.root / "art_landscape.py").write_text("# old landscape\n", encoding="utf-8")

        manifest = run_trial(
            self.film,
            styles="paper",
            sources=[f"paper={source}"],
            landscape=True,
            ppt=True,
        )
        self.assertEqual(manifest["schema"], SCHEMA)
        self.assertTrue(manifest["trial_art_is_final"])
        self.assertTrue(manifest["topic_specific"])
        entry = manifest["styles"][0]
        self.assertTrue(entry["animation_verified"])
        self.assertEqual(entry["animation_gate"], "fixed-stage-local")
        self.assertEqual(entry["id"], "paper")
        self.assertEqual(entry["visual_source"]["origin"], "explicit")
        self.assertEqual(entry["visual_bindings"][0]["scene"], "paper_scene_1")
        self.assertTrue(entry["trial_art_is_final"])
        candidate_dir = self.root / ".style-trials" / "paper"
        self.assertTrue((candidate_dir / "preview" / "sheet.jpg").is_file())
        self.assertTrue((candidate_dir / "preview" / "landscape.jpg").is_file())
        self.assertTrue((candidate_dir / "preview" / "ppt.jpg").is_file())
        self.assertTrue((self.root / ".style-trials" / "style-options.jpg").is_file())
        self.assertTrue(entry["landscape_preview"].endswith("preview/landscape.jpg"))
        self.assertTrue(entry["ppt_preview"].endswith("preview/ppt.jpg"))
        self.assertIn("paper_scene_1", (candidate_dir / "art.py").read_text(encoding="utf-8"))
        self.assertFalse((candidate_dir / "voice").exists())
        candidate = json.loads(
            (candidate_dir / "film.json").read_text(encoding="utf-8")
        )
        self.assertEqual(candidate["style"], "paper")
        self.assertEqual(candidate["motion"], {"stage": "locked", "focus": "local"})
        marker = json.loads(
            (candidate_dir / ".style-trial.json").read_text(encoding="utf-8")
        )
        self.assertTrue(marker["animation_verified"])
        self.assertEqual(marker["animation_gate"], "fixed-stage-local")
        self.assertTrue(marker["landscape_preview_rendered"])
        self.assertTrue(marker["ppt_preview_rendered"])
        self.assertEqual(candidate["shots"][0]["scene"], "paper_scene_1")
        self.assertFalse(Path(candidate["shots"][0]["audio"]).is_absolute())
        self.assertEqual(
            (candidate_dir / candidate["shots"][0]["audio"]).resolve(),
            self.root / "voice" / "01.wav",
        )

        frame = load_art(candidate_dir)
        cut = SimpleNamespace(shot=candidate["shots"][0], length=40, accent=10)
        early = np.asarray(frame(cut, 0))
        late = np.asarray(frame(cut, 30))
        self.assertEqual(early.shape, (1920, 1080, 3))
        self.assertTrue(np.array_equal(early[:550], late[:550]))
        self.assertFalse(np.array_equal(early[830:902, 190:800], late[830:902, 190:800]))

        select_trial(self.film, "paper")
        selected = json.loads(self.film.read_text(encoding="utf-8"))
        self.assertEqual(selected["style"], "paper")
        self.assertEqual(
            [shot["audio"] for shot in selected["shots"]],
            [f"voice/{i:02}.wav" for i in range(1, 5)],
        )
        self.assertEqual(
            (self.root / "art.py").read_text(encoding="utf-8"),
            (candidate_dir / "art.py").read_text(encoding="utf-8"),
        )
        self.assertTrue((self.root / "film.before-style.json").is_file())
        self.assertTrue((self.root / "art.before-style.py").is_file())
        self.assertEqual(
            (self.root / "art_landscape.before-style.py").read_text(encoding="utf-8"),
            "# old landscape\n",
        )
        self.assertFalse((self.root / "art_landscape.py").exists())
        selected_marker = json.loads(
            (self.root / ".style-trials" / "manifest.json").read_text(encoding="utf-8")
        )["selected"]
        self.assertEqual(selected_marker["landscape_art"], None)
        self.assertEqual(
            selected_marker["landscape_backup"], "art_landscape.before-style.py"
        )
        after = {
            path.name: digest(path)
            for path in sorted((self.root / "voice").glob("*.wav"))
        }
        self.assertEqual(before, after)

    def test_native_landscape_art_is_copied_and_old_backups_are_not_overwritten(self):
        source = self._cpu_source("paper", (238, 228, 202), style="paper")
        script = self._add_native_landscape(source)
        (self.root / "art_landscape.py").write_text(
            "# current old landscape\n", encoding="utf-8"
        )
        (self.root / "art_landscape.before-style.py").write_text(
            "# earlier backup\n", encoding="utf-8"
        )
        before = {
            path.name: digest(path)
            for path in sorted((self.root / "voice").glob("*.wav"))
        }
        manifest = run_trial(
            self.film,
            styles="paper",
            sources=[f"paper={source}"],
            landscape=True,
        )
        candidate_dir = self.root / ".style-trials" / "paper"
        marker = json.loads(
            (candidate_dir / ".style-trial.json").read_text(encoding="utf-8")
        )
        self.assertEqual(marker["landscape_art"], "landscape_draw.py")
        self.assertTrue((candidate_dir / "landscape_draw.py").is_file())
        self.assertTrue((candidate_dir / "preview" / "landscape.jpg").is_file())

        select_trial(self.film, "paper")
        selected = json.loads(self.film.read_text(encoding="utf-8"))
        self.assertEqual(selected["landscape"], {"art": "landscape_draw.py"})
        self.assertEqual(
            (self.root / "landscape_draw.py").read_text(encoding="utf-8"),
            script.read_text(encoding="utf-8"),
        )
        self.assertFalse((self.root / "art_landscape.py").exists())
        self.assertEqual(
            (self.root / "art_landscape.before-style.py").read_text(encoding="utf-8"),
            "# earlier backup\n",
        )
        saved = json.loads(
            (self.root / ".style-trials" / "manifest.json").read_text(encoding="utf-8")
        )
        backup_rel = saved["selected"]["landscape_backup"]
        self.assertNotEqual(backup_rel, "art_landscape.before-style.py")
        self.assertEqual(
            (self.root / backup_rel).read_text(encoding="utf-8"),
            "# current old landscape\n",
        )
        after = {
            path.name: digest(path)
            for path in sorted((self.root / "voice").glob("*.wav"))
        }
        self.assertEqual(before, after)

    def test_real_silk_trial_copies_art_and_selects_topic_worlds(self):
        source = self._silk_source(
            "cosmic-amber",
            [(15, 20, 35), (35, 25, 18), (22, 18, 42), (42, 30, 12)],
        )
        before = {
            path.name: digest(path)
            for path in sorted((self.root / "voice").glob("*.wav"))
        }
        manifest = run_trial(
            self.film,
            styles="cosmic-amber",
            sources=[f"cosmic-amber={source}"],
        )
        entry = manifest["styles"][0]
        self.assertEqual(entry["engine"], "silk")
        self.assertTrue(entry["animation_verified"])
        self.assertEqual(entry["animation_gate"], "fixed-stage-local")
        self.assertEqual(entry["visual_bindings"][0]["world"], "scene_1")
        candidate_dir = self.root / ".style-trials" / "cosmic-amber"
        candidate = json.loads(
            (candidate_dir / "film.json").read_text(encoding="utf-8")
        )
        self.assertEqual(candidate["style"], "silk")
        self.assertEqual(candidate["motion"], {"stage": "locked", "focus": "local"})
        self.assertEqual(len(list((candidate_dir / "art").glob("*.jpg"))), 4)
        self.assertEqual(candidate["shots"][0]["world"], "scene_1")
        self.assertFalse((candidate_dir / "voice").exists())

        select_trial(self.film, "cosmic-amber")
        selected = json.loads(self.film.read_text(encoding="utf-8"))
        self.assertEqual(selected["style"], "silk")
        for world in selected["worlds"].values():
            art = (self.root / world["art"]).resolve()
            self.assertTrue(art.is_file())
            self.assertEqual(art.parent.name, "topic-trial-cosmic-amber")
        saved = json.loads(
            (self.root / ".style-trials" / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(saved["selected"]["id"], "cosmic-amber")
        self.assertTrue(saved["selected"]["topic_specific"])
        after = {
            path.name: digest(path)
            for path in sorted((self.root / "voice").glob("*.wav"))
        }
        self.assertEqual(before, after)

    def test_static_cpu_candidate_is_rejected(self):
        source = self._cpu_source(
            "paper", (238, 228, 202), style="paper", animate=False
        )
        with self.assertRaisesRegex(ValueError, "局部变化|局部教学动画|局部动画"):
            run_trial(self.film, styles="paper", sources=[f"paper={source}"])
        self.assertFalse((self.root / ".style-trials" / "paper").exists())

    def test_static_silk_candidate_is_rejected(self):
        source = self._silk_source(
            "deep-sea", [(8, 25, 30), (12, 38, 48), (4, 20, 28), (18, 44, 55)]
        )
        source_film = source / "film.json"
        broken = json.loads(source_film.read_text(encoding="utf-8"))
        for world in broken["worlds"].values():
            world.pop("local_motion", None)
        self._write_json(source_film, broken)
        with self.assertRaisesRegex(ValueError, "局部变化|局部教学动画|local_motion"):
            run_trial(self.film, styles="deep-sea", sources=[f"deep-sea={source}"])
        self.assertFalse((self.root / ".style-trials" / "deep-sea").exists())

    def test_select_revalidates_candidate_animation(self):
        source = self._cpu_source("paper", (238, 228, 202), style="paper")
        manifest = run_trial(
            self.film,
            styles="paper",
            sources=[f"paper={source}"],
        )
        self.assertTrue(manifest["styles"][0]["animation_verified"])
        candidate_dir = self.root / ".style-trials" / "paper"
        scenes = tuple(f"paper_scene_{i}" for i in range(1, 5))
        (candidate_dir / "art.py").write_text(
            CPU_ART.format(color=(238, 228, 202), scenes=scenes, animate=False),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "固定舞台/局部动画复验"):
            select_trial(self.film, "paper")
        self.assertFalse((self.root / "film.before-style.json").exists())

    def test_topic_or_scene_mismatch_is_rejected(self):
        source = self._cpu_source("paper", (238, 228, 202), style="paper")
        source_film = source / "film.json"
        wrong = json.loads(source_film.read_text(encoding="utf-8"))
        wrong["shots"][0]["scene"] = "card"
        self._write_json(source_film, wrong)
        with self.assertRaisesRegex(ValueError, "真实 scene"):
            run_trial(self.film, styles="paper", sources=[f"paper={source}"])
        self.assertFalse((self.root / ".style-trials").exists())

        wrong["shots"][0]["scene"] = "paper_scene_1"
        wrong["shots"][0]["key"] = "别的词"
        self._write_json(source_film, wrong)
        with self.assertRaisesRegex(ValueError, "与母版不一致"):
            run_trial(self.film, styles="paper", sources=[f"paper={source}"])

        silk = self._silk_source(
            "deep-sea", [(8, 25, 30), (12, 38, 48), (4, 20, 28), (18, 44, 55)]
        )
        silk_film = silk / "film.json"
        broken = json.loads(silk_film.read_text(encoding="utf-8"))
        broken["shots"][0]["world"] = "missing"
        self._write_json(silk_film, broken)
        with self.assertRaisesRegex(ValueError, "已定义的课题 world"):
            run_trial(
                self.film,
                styles="deep-sea",
                sources=[f"deep-sea={silk}"],
            )

    def test_force_only_replaces_marked_trial_output(self):
        source = self._cpu_source("paper", (238, 228, 202), style="paper")
        unrelated = self.root / ".style-trials" / "paper"
        unrelated.mkdir(parents=True)
        (unrelated / "keep.txt").write_text("do not remove", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "拒绝覆盖"):
            run_trial(
                self.film,
                styles="paper",
                force=True,
                sources=[f"paper={source}"],
            )
        self.assertTrue((unrelated / "keep.txt").is_file())

    def test_partial_runs_merge_v2_manifest(self):
        paper = self._cpu_source("paper", (238, 228, 202), style="paper")
        papercut = self._cpu_source("papercut", (42, 62, 86))
        run_trial(self.film, styles="paper", sources=[f"paper={paper}"])
        manifest = run_trial(
            self.film,
            styles="papercut",
            sources=[f"papercut={papercut}"],
        )
        self.assertEqual(
            [item["id"] for item in manifest["styles"]],
            ["papercut", "paper"],
        )
        self.assertTrue(
            (self.root / ".style-trials" / "paper" / "preview" / "sheet.jpg").is_file()
        )
        self.assertTrue(
            (self.root / ".style-trials" / "papercut" / "preview" / "sheet.jpg").is_file()
        )

    def test_legacy_v1_manifest_cannot_be_promoted(self):
        output = self.root / ".style-trials"
        output.mkdir()
        self._write_json(
            output / "manifest.json",
            {
                "schema": "knowloom-video-skill/style-trial/v1",
                "trial_art_is_final": False,
                "styles": [
                    {
                        "id": "paper",
                        "name": "纸面工程手绘",
                        "kind": "paper",
                        "topic_specific": False,
                    }
                ],
            },
        )
        with self.assertRaisesRegex(ValueError, "内容中立占位|旧版 v1"):
            select_trial(self.film, "paper")

    def test_cli_help_exposes_real_topic_workflow(self):
        script = ROOT / "tools" / "style_trial.py"
        result = subprocess.run(
            [sys.executable, str(script), "--help"],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for option in (
            "--prepare",
            "--source",
            "--styles",
            "--select",
            "--landscape",
            "--ppt",
        ):
            self.assertIn(option, result.stdout)


if __name__ == "__main__":
    unittest.main()
