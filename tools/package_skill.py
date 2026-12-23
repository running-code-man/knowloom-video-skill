"""Build a clean, redistributable zip of this skill without local caches."""

import argparse
import hashlib
import json
import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {
    ".cache",
    ".git",
    ".pytest_cache",
    ".ruff_cache",
    ".style-trials",
    "__pycache__",
    "audition",
    "build",
    "dist",
    "pilot",
    "preview",
    "trial-sources",
    "work",
}
EXCLUDED_DIR_PREFIXES = (".venv",)
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".tmp"}
REQUIRED = (
    "SKILL.md",
    "README.md",
    "requirements.txt",
    "snapcut.py",
    "config/voice.json",
    "engine/brief.py",
    "engine/landscape.py",
    "engine/motion.py",
    "docs/brief-expansion.md",
    "docs/landscape-ppt.md",
    "docs/motion-principles.md",
    "docs/style-trial.md",
    "styles/paper.py",
    "tools/brief.py",
    "tools/check.py",
    "tools/deck.py",
    "tools/speak.py",
    "tools/style_trial.py",
    "tools/package_skill.py",
)


def _excluded_dir(name):
    return name in EXCLUDED_DIRS or name.startswith(EXCLUDED_DIR_PREFIXES)


def _files(root=ROOT):
    root = Path(root)
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(name for name in dirs if not _excluded_dir(name))
        for name in sorted(files):
            path = Path(folder) / name
            if name == ".DS_Store" or path.suffix.lower() in EXCLUDED_SUFFIXES:
                continue
            yield path.relative_to(root)


def package(out=None, force=False):
    root = Path(ROOT).resolve()
    missing = [name for name in REQUIRED if not (root / name).is_file()]
    if missing:
        raise ValueError("Skill 缺少必要文件：" + ", ".join(missing))
    target = (
        Path(out).expanduser().resolve()
        if out is not None
        else (root.parent / f"{root.name}.zip").resolve()
    )
    if target.suffix.lower() != ".zip":
        raise ValueError("--out 需要以 .zip 结尾")
    if target.exists() and not force:
        raise FileExistsError(f"{target} 已存在；追加 --force 可覆盖")
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    files = list(_files(root))
    try:
        with zipfile.ZipFile(
            temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
        ) as archive:
            for relative in files:
                archive.write(root / relative, (Path(root.name) / relative).as_posix())
        os.replace(temporary, target)
    finally:
        if temporary.exists():
            temporary.unlink()
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    return {
        "archive": str(target),
        "files": len(files),
        "bytes": target.stat().st_size,
        "sha256": digest,
    }


def main():
    parser = argparse.ArgumentParser(
        description="把 knowloom-video-skill 打包成可分发的干净 Skill"
    )
    parser.add_argument("--out", type=Path, help="输出 zip 路径，默认放在 Skill 同级目录")
    parser.add_argument("--force", action="store_true", help="覆盖已有 zip")
    args = parser.parse_args()
    try:
        result = package(args.out, args.force)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
