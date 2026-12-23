"""Distribution package checks."""

import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.package_skill import ROOT, _files, package


class SkillPackage(unittest.TestCase):
    def test_file_scan_prunes_local_caches_and_venvs(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "keep.txt").write_text("keep", encoding="utf-8")
            for name in (".venv312", "trial-sources", ".pytest_cache", "__pycache__"):
                folder = root / name
                folder.mkdir()
                (folder / "ignored.txt").write_text("ignored", encoding="utf-8")
            self.assertEqual([path.as_posix() for path in _files(root)], ["keep.txt"])

    def test_archive_is_clean_and_self_contained(self):
        with TemporaryDirectory() as temp:
            target = Path(temp) / "knowloom-video-skill.zip"
            result = package(target)
            self.assertEqual(result["archive"], str(target.resolve()))
            self.assertGreater(result["bytes"], 100_000)
            self.assertEqual(ROOT.name, "knowloom-video-skill")
            with zipfile.ZipFile(target) as archive:
                names = archive.namelist()
            self.assertIn("knowloom-video-skill/SKILL.md", names)
            self.assertIn("knowloom-video-skill/engine/brief.py", names)
            self.assertIn("knowloom-video-skill/engine/landscape.py", names)
            self.assertIn("knowloom-video-skill/engine/motion.py", names)
            self.assertIn("knowloom-video-skill/docs/brief-expansion.md", names)
            self.assertIn("knowloom-video-skill/docs/landscape-ppt.md", names)
            self.assertIn("knowloom-video-skill/docs/motion-principles.md", names)
            self.assertIn("knowloom-video-skill/tools/brief.py", names)
            self.assertIn("knowloom-video-skill/tools/check.py", names)
            self.assertIn("knowloom-video-skill/tools/deck.py", names)
            self.assertIn("knowloom-video-skill/tools/style_trial.py", names)
            self.assertIn("knowloom-video-skill/tools/package_skill.py", names)
            self.assertIn("knowloom-video-skill/config/voice.json", names)
            self.assertIn("knowloom-video-skill/docs/style-trial.md", names)
            self.assertFalse(
                any(
                    name.startswith("knowloom-video-skill/templates/style_trial_")
                    for name in names
                )
            )
            self.assertFalse(any("/.cache/" in name for name in names))
            self.assertFalse(any("__pycache__" in name for name in names))
            self.assertFalse(any(name.endswith((".pyc", ".tmp")) for name in names))
            with self.assertRaises(FileExistsError):
                package(target)


if __name__ == "__main__":
    unittest.main()
