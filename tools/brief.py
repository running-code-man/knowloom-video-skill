"""Create a structured production brief from one natural-language request."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.brief import build_brief


def write_brief(request, out=None, title=None, force=False):
    brief = build_brief(request, title=title)
    if out is None:
        return brief
    target = Path(out).expanduser().resolve()
    if target.exists() and not force:
        raise FileExistsError(f"{target} 已存在；确认要重建简报时追加 --force")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(brief, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return target


def main():
    parser = argparse.ArgumentParser(
        description="把一句自然语言选题扩展成 Knowloom 制作简报骨架"
    )
    parser.add_argument("request", help="用户原话，例如：给小学三年级做一条电路科普")
    parser.add_argument("--title", help="可选片名；省略时尝试读取用户原话中的《片名》")
    parser.add_argument("--out", type=Path, help="写入 brief.json；省略时打印到终端")
    parser.add_argument("--force", action="store_true", help="覆盖已存在的简报文件")
    args = parser.parse_args()
    try:
        result = write_brief(args.request, args.out, args.title, args.force)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if isinstance(result, Path):
        print(result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
