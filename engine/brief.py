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

NEGATIONS = (
    "不要",
    "不用",
    "别用",
    "别做",
    "别生成",
    "别输出",
    "别加",
    "不做",
    "不生成",
    "不输出",
    "不交付",
    "不加",
    "不附带",
    "不能",
    "不可",
    "不需要",
    "无需",
    "不需",
    "不必",
    "排除",
    "不选",
    "不指定",
    "去掉",
    "取消",
)

_CLAUSE_SPLIT = re.compile(
    r"[，,。；;！!？?\n]+|"
    r"但是|不过|然而|而是|改用|改为|换成|换为|改成|转而|同时|并且|而且|但|而"
)
_POST_NEGATION = re.compile(
    r"^(?:就|也|先|都|则|暂时|暂)?"
    r"(?:不用做?|不要做?|不需要做?|无需做?|不必做?|不做|"
    r"不生成|不输出|不交付|不加|不附带|不能做|不可做|"
    r"取消|去掉|排除|免了?|别做?|别生成|别输出|暂不)"
    r"(?:了|吧|的)?$"
)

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


def _clause_bounds(text, start, end):
    """Return the clause containing ``text[start:end]``.

    Contrast and change-of-mind markers end the previous clause, so a
    negation before "改用/而是/但" cannot leak into the newly chosen target.
    """
    left, right = 0, len(text)
    for marker in _CLAUSE_SPLIT.finditer(text):
        if marker.end() <= start:
            left = marker.end()
            continue
        right = marker.start()
        break
    return left, right


def _negated(text, start, end=None):
    """Apply negation only inside the target's own clause.

    Both ``不要横屏`` and ``横屏不用`` are recognized.  A trailing negative
    phrase followed by an unrelated object (``横屏视频不要字幕``) is not
    treated as cancelling the target itself.
    """
    end = start if end is None else end
    left, right = _clause_bounds(text, start, end)
    if any(word in text[left:start] for word in NEGATIONS):
        return True
    suffix = text[end:right].strip(" ：:为")
    return bool(_POST_NEGATION.match(suffix))


LANDSCAPE_TARGET = re.compile(
    r"(?:横屏|横版)(?:视频|版|成片)?|16[:：]9(?:横屏|横版)?(?:视频|成片|版)?"
)
PPT_TARGET = re.compile(
    r"(?:教学)?(?:pptx?|课件|演示文稿|幻灯片)|slides?"
)
DELIVERY_ACTIONS = re.compile(
    r"同时|一并|追加|额外|另外|附带|加做|再加|另做|另出|再生成|"
    r"生成|产出|输出|交付|导出|制作|做成|做一个|做一份|需要|只要|"
    r"要做|还要|也要|都要|一起|加一|加上|配一|配套|横竖屏|给我|来一份"
)


def _delivery_requested(text, targets):
    for match in targets.finditer(text):
        if _negated(text, match.start(), match.end()):
            continue
        left, right = _clause_bounds(text, match.start(), match.end())
        if DELIVERY_ACTIONS.search(text[left:right]):
            return True
    return False


def infer_delivery(request):
    """Infer additive deliverables; landscape and PPT require explicit intent."""
    text = _normalize(request)
    return {
        "default_vertical": True,
        "high_res_storyboard": True,
        "landscape_video": _delivery_requested(text, LANDSCAPE_TARGET),
        "lesson_ppt": _delivery_requested(text, PPT_TARGET),
    }


def infer_style(request):
    """Route explicit style names directly; otherwise request five style trials."""
    text = _normalize(request)
    matches = []
    for style_id, aliases in STYLE_ALIASES:
        for alias in aliases:
            needle = _normalize(alias)
            start = 0
            while True:
                index = text.find(needle, start)
                if index < 0:
                    break
                if not _negated(text, index, index + len(needle)):
                    matches.append((index, style_id))
                start = index + max(1, len(needle))
    if matches:
        style_id = min(matches)[1]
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
        "delivery": infer_delivery(request),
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
