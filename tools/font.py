"""Optional open fonts for recreating the published frames."""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

FONTS = {
    "serif.ttf": (
        "main/ofl/notoserifsc/NotoSerifSC%5Bwght%5D.ttf",
        "050080d9255a86808f2945bffac582b31ef32bc36411ce29563b4961670c66f9",
    ),
    "NotoSansSC.ttf": (
        "2894aab31764f10f29c421bdfd2340d3b382d384/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf",
        "a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da",
    ),
}

if __name__ == "__main__":
    for filename, (path, digest) in FONTS.items():
        target = Path(__file__).resolve().parents[1] / ".cache" / filename
        if not target.exists() or sha256(target.read_bytes()).hexdigest() != digest:
            with urlopen(
                "https://raw.githubusercontent.com/google/fonts/" + path, timeout=60
            ) as response:
                data = response.read()
            if sha256(data).hexdigest() != digest:
                raise SystemExit(f"{filename} 校验不通过，请使用本地中文字体")
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(data)
        print(target)
