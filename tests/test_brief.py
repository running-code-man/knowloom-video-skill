"""One-sentence request expansion checks."""

import json
import tempfile
import unittest
from pathlib import Path

from engine.brief import (
    SCHEMA,
    build_brief,
    infer_audience,
    infer_delivery,
    infer_shot_plan,
    infer_style,
)
from tools.brief import write_brief


class BriefExpansion(unittest.TestCase):
    def test_one_sentence_infers_grade_and_five_style_trial(self):
        brief = build_brief(
            "用 $knowloom-video-skill 给小学三年级做一条电路科普，不指定风格。"
        )
        self.assertEqual(brief["schema"], SCHEMA)
        self.assertEqual(brief["status"], "needs_editorial_expansion")
        self.assertEqual(brief["audience"]["label"], "小学三年级")
        self.assertEqual(brief["audience"]["age"], "约8–9岁")
        self.assertEqual(brief["style"]["mode"], "five-style-trial")
        self.assertIsNone(brief["style"]["id"])
        self.assertEqual(
            [item["id"] for item in brief["style"]["candidates"]],
            ["guofeng", "cosmic-amber", "deep-sea", "papercut", "paper"],
        )
        self.assertEqual(brief["motion"], {"stage": "locked", "focus": "local"})
        self.assertEqual(brief["subtitles"]["max_chars"], 18)
        self.assertEqual(brief["format"]["width"], 1080)
        self.assertEqual(brief["format"]["height"], 1920)
        self.assertEqual(brief["format"]["fps"], 30)
        self.assertNotIn("shots", brief["format"])
        self.assertEqual(
            brief["shot_plan"],
            {"mode": "adaptive", "target": None, "source": "topic-complexity"},
        )
        self.assertTrue(brief["narration"]["shared_across_styles"])
        self.assertEqual(brief["gates"][1], "style-trials")
        self.assertEqual(brief["editorial"]["accuracy_rules"], [])

    def test_explicit_style_routes_directly(self):
        cases = {
            "用手绘羊皮纸给三年级讲电路": "paper",
            "做一条国风穿梭的节气短片": "guofeng",
            "风格使用【宇宙暗金】": "cosmic-amber",
            "使用 deep-sea 风格讲海沟": "deep-sea",
            "用复古剪纸讲车轮": "papercut",
        }
        for request, expected in cases.items():
            with self.subTest(request=request):
                brief = build_brief(request)
                self.assertEqual(brief["style"]["mode"], "explicit")
                self.assertEqual(brief["style"]["id"], expected)
                self.assertEqual(brief["style"]["candidates"], [])
                self.assertEqual(brief["gates"], ["production-brief", "sheet", "pilot-or-kit"])
        brief = build_brief("用手绘羊皮纸给三年级讲电路")
        self.assertEqual(brief["style"]["name"], "手绘羊皮纸")

    def test_negated_or_absent_style_uses_trials(self):
        self.assertEqual(infer_style("不要国风工笔，风格先不指定")["mode"], "five-style-trial")
        self.assertEqual(infer_style("给小学三年级讲宇宙中的恒星")["mode"], "five-style-trial")
        self.assertEqual(infer_style("不要宇宙暗金，改用纸面工程手绘")["id"], "paper")
        self.assertEqual(infer_style("不要复古剪纸，改用羊皮纸")["name"], "手绘羊皮纸")
        self.assertEqual(infer_style("不用国风工笔但是要做复古剪纸")["id"], "papercut")

    def test_delivery_defaults_to_vertical_and_requires_explicit_additions(self):
        self.assertEqual(
            infer_delivery("给三年级做一条电路科普"),
            {
                "default_vertical": True,
                "high_res_storyboard": True,
                "landscape_video": False,
                "lesson_ppt": False,
                "ppt_only": False,
            },
        )
        additions = infer_delivery("同时生成横屏视频和教学PPT")
        self.assertTrue(additions["landscape_video"])
        self.assertTrue(additions["lesson_ppt"])
        self.assertTrue(additions["default_vertical"])
        self.assertTrue(additions["high_res_storyboard"])
        self.assertFalse(additions["ppt_only"])

    def test_ppt_only_requests_skip_all_video_delivery(self):
        cases = {
            "只想生成宽屏版教学PPT，不渲染任何视频": True,
            "只生成PPT，不要视频": True,
            "只生成PPT不要视频": True,
            "生成16:9教学PPT，不要视频": True,
            "只生成横屏版教学PPT，不要视频": True,
            "单独生成一份教学PPT": True,
            "教学PPT即可，不要视频": True,
            "生成教学PPT和视频": False,
            "同时生成横屏视频和教学PPT": False,
            "只修改PPT备注，不要视频": False,
            "只要横屏和教学PPT": False,
        }
        for request, expected in cases.items():
            with self.subTest(request=request):
                result = infer_delivery(request)
                self.assertEqual(result["ppt_only"], expected)
                if expected:
                    self.assertTrue(result["lesson_ppt"])
                    self.assertFalse(result["landscape_video"])
                    self.assertFalse(result["default_vertical"])
                    self.assertFalse(result["high_res_storyboard"])

    def test_delivery_negation_does_not_leak_across_clauses(self):
        cases = {
            "默认只交付竖屏视频和高清分镜，不要横屏视频，也不需要教学PPT": (
                False,
                False,
            ),
            "横屏不用，PPT不要": (False, False),
            "横屏视频暂时不用": (False, False),
            "教学课件不用做，但请同时生成横屏视频": (True, False),
            "不要教学PPT，同时导出16:9横屏成片": (True, False),
            "请同时导出横屏视频，但不要字幕": (True, False),
            "横屏视频不交付，PPT要做": (False, True),
        }
        for request, (landscape, ppt) in cases.items():
            with self.subTest(request=request):
                result = infer_delivery(request)
                self.assertEqual(result["landscape_video"], landscape)
                self.assertEqual(result["lesson_ppt"], ppt)

    def test_audience_defaults_and_other_levels(self):
        self.assertEqual(infer_audience("做一条咖啡因科普")["label"], "大众科普观众")
        self.assertEqual(infer_audience("给幼儿园大班讲刷牙")["label"], "学龄前儿童")
        self.assertEqual(infer_audience("给初二学生讲浮力")["label"], "初中生")
        self.assertEqual(infer_audience("给成人讲睡眠")["label"], "大众科普观众")

    def test_shot_plan_is_adaptive_or_follows_an_explicit_total(self):
        cases = {
            "给三年级讲舵机和Arduino实验": (None, "adaptive"),
            "请分成20镜": (20, "explicit"),
            "把内容安排成二十四镜": (24, "explicit"),
            "不要16镜，改成28个镜头": (28, "explicit"),
            "不是16镜，还是18镜更合适": (18, "explicit"),
            "只调整第03镜的接线图": (None, "adaptive"),
            "把前3镜的接线图改清楚": (None, "adaptive"),
            "重做第03、05镜的接线图": (None, "adaptive"),
            "第3到5镜需要重新配音": (None, "adaptive"),
            "最后2镜压缩一下": (None, "adaptive"),
            "一共安排20个镜头": (20, "explicit"),
        }
        for request, (target, mode) in cases.items():
            with self.subTest(request=request):
                plan = infer_shot_plan(request)
                self.assertEqual(plan["mode"], mode)
                self.assertEqual(plan["target"], target)

    def test_title_is_taken_from_request_or_override(self):
        self.assertEqual(build_brief("给三年级讲《电路基础知识初探》")["title"], "电路基础知识初探")
        self.assertEqual(
            build_brief("给三年级讲电路", title="为什么灯会亮")["title"],
            "为什么灯会亮",
        )
        with self.assertRaises(ValueError):
            build_brief("   ")

    def test_cli_helper_writes_json_and_protects_existing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "nested" / "brief.json"
            result = write_brief("给小学三年级做电路科普", out=target)
            self.assertEqual(result, target.resolve())
            payload = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(payload["request"], "给小学三年级做电路科普")
            with self.assertRaises(FileExistsError):
                write_brief("另一条需求", out=target)
            write_brief("另一条需求", out=target, force=True)
            self.assertEqual(
                json.loads(target.read_text(encoding="utf-8"))["request"],
                "另一条需求",
            )


if __name__ == "__main__":
    unittest.main()
