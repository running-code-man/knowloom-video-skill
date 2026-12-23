"""Scaffold a ready-to-edit Knowloom Video Skill project folder."""

import argparse
import json
import shutil
from pathlib import Path

SILK_TEMPLATE = {
    "title": "{title}",
    "cover_line": "一句话抛出反差悬念",
    "description": "一句话介绍本片讲清的核心问题，以及留给评论区的互动问题。",
    "bpm": 90,
    "style": "silk",
    "motion": {"stage": "locked", "focus": "local"},
    "motes": "gold",
    "leaves": False,
    "worlds": {
        "open": {
            "art": "art/01.jpg",
            "track": "tree",
            "relief": "canopy",
            "local_motion": [
                {
                    "type": "pulse",
                    "points": [[540, 860]],
                    "radius": 22,
                    "color": "gold",
                }
            ],
        },
        "detail": {
            "art": "art/02.jpg",
            "track": "fungi",
            "relief": "macro",
            "label": "拆解",
            "label_side": "right",
            "local_motion": [
                {
                    "type": "trace",
                    "points": [[260, 1030], [520, 760], [820, 980]],
                    "width": 6,
                    "color": "gold",
                }
            ],
        },
        "climax": {
            "art": "art/03.jpg",
            "track": "city",
            "relief": "panorama",
            "label": "真相",
            "label_side": "left",
            "local_motion": [
                {
                    "type": "flow",
                    "points": [[190, 1020], [410, 820], [680, 810], [890, 1010]],
                    "radius": 8,
                    "particles": 7,
                    "color": "gold",
                }
            ],
        },
        "end": {
            "art": "art/01.jpg",
            "track": "crown",
            "relief": "canopy",
            "local_motion": [
                {
                    "type": "pulse",
                    "points": [[540, 900]],
                    "radius": 24,
                    "rings": 3,
                    "color": "gold",
                }
            ],
        },
    },
    "counter": {"dots": 100, "early": "第一步", "final": "关键尺度", "final_key": "尺度"},
    "finale": {"world": "end", "line": "{finale}", "source": "《 {title} 》"},
    "shots": [
        {
            "say": "这里写第一句开场反差。",
            "text": "这里写第一句开场反差",
            "key": "反差",
            "world": "open",
            "fx": "rev",
        },
        {
            "say": "这里写第二句放大细节。",
            "text": "这里写第二句放大细节",
            "key": "细节",
            "world": "detail",
            "fx": "whoosh",
        },
        {
            "say": "这里写第三句揭示尺度。",
            "text": "这里写第三句揭示尺度",
            "key": "尺度",
            "world": "climax",
            "count": True,
            "fx": "click",
        },
        {
            "say": "这里写最后一句收束余韵。",
            "text": "这里写最后一句收束余韵",
            "key": "余韵",
            "world": "end",
            "fx": "hit",
        },
    ],
}

DRIVE_TEMPLATE = {
    "title": "{title}",
    "cover_line": "一句话抛出反差悬念",
    "description": "用本地照片、视频或大字卡配合旁白重音切镜，导出 9:16 竖屏短片。",
    "bpm": 120,
    "style": "drive",
    "motion": {"stage": "locked", "focus": "local"},
    "shots": [
        {
            "say": "第一句先抛出反直觉的问题。",
            "text": "第一句先抛出反直觉的问题",
            "key": "反直觉",
            "scene": "card",
            "headline": "{title}",
            "fx": "hit",
            "local_motion": [
                {
                    "type": "pulse",
                    "points": [[540, 930]],
                    "radius": 22,
                    "rings": 2,
                    "color": "amber",
                }
            ],
        },
        {
            "say": "第二句在关键词响起时切换画面。",
            "text": "第二句在关键词响起时切镜",
            "key": "关键词",
            "scene": "card",
            "headline": "替换 media",
            "fx": "click",
            "local_motion": [
                {
                    "type": "trace",
                    "points": [[250, 1040], [540, 780], [830, 1040]],
                    "width": 7,
                    "color": "amber",
                }
            ],
        },
    ],
}

PAPER_TEMPLATE = {
    "title": "{title}",
    "cover_line": "把知识画成看得见的动作",
    "description": "手绘羊皮纸上的原创知识插画：固定机位，只让关键部件和路径发生局部变化。",
    "bpm": 100,
    "style": "paper",
    "motion": {"stage": "locked", "focus": "local"},
    "shots": [
        {
            "say": "先看这个反常的现象。",
            "text": "先看这个反常的现象",
            "key": "反常",
            "scene": "opening",
            "headline": "{title}",
        },
        {
            "say": "再把关键过程拆成一小步。",
            "text": "把关键过程拆成一小步",
            "key": "过程",
            "scene": "explain",
            "headline": "把过程拆开看",
        },
    ],
}


def scaffold(target: Path, title: str, style: str, force: bool):
    film = target / "film.json"
    if film.exists() and not force:
        raise FileExistsError(f"{film} 已存在，追加 --force 可覆盖")
    target.mkdir(parents=True, exist_ok=True)
    (target / "voice").mkdir(exist_ok=True)
    if style == "silk":
        (target / "art").mkdir(exist_ok=True)
        raw = json.dumps(SILK_TEMPLATE, ensure_ascii=False)
        finale = title[:6] if len(title) >= 2 else "收尾题字"
        data = json.loads(raw.replace("{title}", title).replace("{finale}", finale))
    elif style == "paper":
        raw = json.dumps(PAPER_TEMPLATE, ensure_ascii=False)
        data = json.loads(raw.replace("{title}", title))
        art = target / "art.py"
        if force or not art.exists():
            template = Path(__file__).resolve().parents[1] / "templates/paper_art.py"
            shutil.copyfile(template, art)
    else:
        raw = json.dumps(DRIVE_TEMPLATE, ensure_ascii=False)
        data = json.loads(raw.replace("{title}", title))

    film.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sources = target / "sources.md"
    if force or not sources.exists():
        sources.write_text(
            f"# {title} · 事实核对与素材来源\n\n- 核心数据与一手出处：\n- 插画 / 实拍素材来源：\n- 旁白音色与语速：\n",
            encoding="utf-8",
        )
    return film


def main():
    parser = argparse.ArgumentParser(
        description="创建可运行的 Knowloom Video Skill 新项目目录"
    )
    parser.add_argument("directory", type=Path, help="项目目录，例如 work/moon")
    parser.add_argument("--title", default="我的新短片", help="短片标题")
    parser.add_argument(
        "--style",
        choices=("silk", "drive", "paper"),
        default="silk",
        help="silk 为固定舞台多场景插画风，drive 为 CPU 大字卡/实拍卡点风，paper 为手绘羊皮纸",
    )
    parser.add_argument("--force", action="store_true", help="覆盖已有 film.json")
    args = parser.parse_args()
    try:
        film = scaffold(args.directory, args.title, args.style, args.force)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"已创建项目：{film}")
    if args.style == "silk":
        print(
            f"下一步：把 9:16 插画放入 {args.directory / 'art'}，配音放入 {args.directory / 'voice'}；"
            "画面保持固定舞台，只设计局部知识动画"
        )
    elif args.style == "paper":
        print(
            f"下一步：编辑 {args.directory / 'art.py'} 的原创场景，"
            f"配音放入 {args.directory / 'voice'}；风格约束见 docs/paper-style.md"
        )
    else:
        print(f"下一步：把配音放入 {args.directory / 'voice'}，或在 film.json 中填写 media / insert")
    print(f"预览命令：python snapcut.py {film} --sheet")


if __name__ == "__main__":
    main()
