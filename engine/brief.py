"""Expand a one-sentence video request into a structured production brief.

The helper resolves stable defaults and routing only. Topic-specific learning
goals, accuracy rules, misconceptions and examples are completed by the agent
after researching the subject.
"""

from copy import deepcopy
import re


SCHEMA = "knowloom-video-skill/production-brief/v1"

DEFAULT_FORMAT = {
    "aspect": "9:16",
    "width": 1080,
    "height": 1920,
    "fps": 30,
    "bpm": 100,
    "target_seconds": [75, 90],
    "shots": [14, 18],
}

SUBTITLE_RULES = {
    "max_chars": 18,
    "key_must_appear_in_text": True,
    "bottom_safe_area": True,
}

MOTION = {"stage": "locked", "focus": "local"}

STYLES = {
    "guofeng": {"name": "国风工笔", "engine": "silk"},
    "cosmic-amber": {"name": "宇宙暗金", "engine": "silk"},
    "deep-sea": {"name": "深海荧光", "engine": "silk"},
    "papercut": {"name": "复古剪纸", "engine": "cpu"},
    "paper": {"name": "手绘羊皮纸", "engine": "cpu"},
}

STYLE_ALIASES = (
    ("guofeng", ("国风工笔", "国风穿梭", "青绿山水", "国风画风", "style=silk")),
    ("cosmic-amber", ("宇宙暗金", "cosmic-amber")),
    ("deep-sea", ("深海荧光", "deep-sea")),
    ("papercut", ("复古剪纸", "剪纸风格", "papercut")),
    (
        "paper",
        (
            "手绘羊皮纸",
            "手绘羊皮纸风格",
            "羊皮纸",
            "纸面工程手绘",
            "纸面工程风格",
            "style=paper",
        ),
    ),
)

NEGATIONS = ("不要", "不用", "别用", "排除", "不选", "不指定")

_DIGITS = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6}
_GRADE_AGES = {
    1: "约6–7岁",
    2: "约7–8岁",
    3: "约8–9岁",
    4: "约9–10岁",
    5: "约10–11岁",
    6: "约11–12岁",
}
_GRADE_NAMES = {
    1: "小学一年级",
    2: "小学二年级",
    3: "小学三年级",
    4: "小学四年级",
    5: "小学五年级",
    6: "小学六年级",
}


def _normalize(text):
    return re.sub(r"\s+", "", text).casefold()


def infer_audience(request):
    """Infer a practical reading level, preferring an explicit school grade."""
    text = _normalize(request)
    grade = re.search(r"(?:小学)?([一二三四五六1-6])年级", text)
    if grade:
        raw = grade.group(1)
        number = int(raw) if raw.isdigit() else _DIGITS[raw]
        return {
            "label": _GRADE_NAMES[number],
            "age": _GRADE_AGES[number],
            "reading_level": (
                "口语短句、具体动作和生活比喻；不默认任何学科基础，不写公式；"
                "一次只讲清一个关系，新术语先用熟悉事物解释"
            ),
            "source": "explicit",
        }
    if re.search(r"幼儿园|学龄前|大班|中班|小班", text):
        return {
            "label": "学龄前儿童",
            "age": "约4–6岁",
            "reading_level": "口语短句、生活比喻和明显动作；不写公式，比喻不能牺牲准确性",
            "source": "explicit",
        }
    if re.search(r"初中|初一|初二|初三", text):
        return {
            "label": "初中生",
            "age": "约12–15岁",
            "reading_level": "可用基础学科术语，但先给直觉再给定义；公式按题目需要决定",
            "source": "explicit",
        }
    if re.search(r"高中|高一|高二|高三", text):
        return {
            "label": "高中生",
            "age": "约15–18岁",
            "reading_level": "可引入必要公式和定量关系，但仍以一镜一个知识点组织",
            "source": "explicit",
        }
    if re.search(r"成人|大人|家长|大众|普通人|全年龄|所有人", text):
        return {
            "label": "大众科普观众",
            "age": "全年龄",
            "reading_level": "口语化、具体、有信息密度；不默认专业基础，专业术语先解释后使用",
            "source": "explicit",
        }
    return {
        "label": "大众科普观众",
        "age": "全年龄",
        "reading_level": "口语化、具体、有信息密度；不默认专业基础，专业术语先解释后使用",
        "source": "default",
    }


def _negated(text, start):
    prefix = text[max(0, start - 8) : start]
    return any(word in prefix for word in NEGATIONS)


def infer_style(request):
    """Route explicit style names directly; otherwise request five style trials."""
    text = _normalize(request)
    for style_id, aliases in STYLE_ALIASES:
        for alias in aliases:
            index = text.find(_normalize(alias))
            if index >= 0 and not _negated(text, index):
                spec = STYLES[style_id]
                return {
                    "mode": "explicit",
                    "id": style_id,
                    "name": spec["name"],
                    "engine": spec["engine"],
                    "candidates": [],
                }
    return {
        "mode": "five-style-trial",
        "id": None,
        "name": None,
        "engine": None,
        "candidates": [
            {"id": key, "name": value["name"], "engine": value["engine"]}
            for key, value in STYLES.items()
        ],
    }


def _quoted_title(request):
    match = re.search(r"《([^》]+)》", request)
    return match.group(1).strip() if match else ""


def build_brief(request, title=None):
    """Return a fresh brief skeleton that the agent completes before scripting."""
    if not isinstance(request, str) or not request.strip():
        raise ValueError("一句话需求不能为空")
    request = request.strip()
    style = infer_style(request)
    trial = style["mode"] == "five-style-trial"
    chosen_title = title.strip() if isinstance(title, str) and title.strip() else _quoted_title(request)
    return {
        "schema": SCHEMA,
        "status": "needs_editorial_expansion",
        "request": request,
        "title": chosen_title,
        "topic": "",
        "audience": infer_audience(request),
        "editorial": {
            "opening_hook": "",
            "objective": "",
            "must_cover": [],
            "accuracy_rules": [],
            "misconceptions": [],
            "examples": [],
            "safety": [],
            "local_teaching_actions": [],
            "sources": [],
        },
        "format": deepcopy(DEFAULT_FORMAT),
        "subtitles": deepcopy(SUBTITLE_RULES),
        "motion": deepcopy(MOTION),
        "narration": {
            "language": "zh-CN",
            "shared_across_styles": True,
        },
        "style": style,
        "gates": (
            ["production-brief", "style-trials", "selected-style-sheet", "pilot-or-kit"]
            if trial
            else ["production-brief", "sheet", "pilot-or-kit"]
        ),
    }
