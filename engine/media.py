"""Turn a local B-roll file into a shot of exactly n silent RGB frames."""

import math
import subprocess
from collections.abc import Iterator
from pathlib import Path

from PIL import Image, ImageOps


def frames(
    path: Path, n: int, size: tuple[int, int], fps: int, offset: float = 0.0
) -> Iterator[Image.Image]:
    """Center-cover the canvas. Stills stay locked; short videos hold the last frame."""
    path = Path(path).resolve()
    w, h = size
    if n < 0 or min(w, h, fps) <= 0 or offset < 0 or not math.isfinite(offset):
        raise ValueError("Invalid shot duration, dimensions, frame rate or offset")
    if n == 0:
        return
    if not path.is_file():
        raise FileNotFoundError(path)
    ext = path.suffix.lower()
    if ext in {".png", ".jpg", ".jpeg", ".webp"}:
        with Image.open(path) as source:
            photo = ImageOps.exif_transpose(source).convert("RGB")
        x, y = photo.width / 2, photo.height / 2
        scale = min(photo.width / w, photo.height / h)
        dx, dy = w * scale / 2, h * scale / 2
        box = (max(0, x - dx), max(0, y - dy), min(2 * x, x + dx), min(2 * y, y + dy))
        still = photo.resize(size, Image.Resampling.LANCZOS, box, reducing_gap=2)
        for _ in range(n):
            yield still.copy()
        return
    if ext not in {".mp4", ".mov", ".webm"}:
        raise ValueError(f"Unsupported B-roll format: {ext}")

    # Use display aspect ratio so anamorphic footage also fills square pixels.
    filters = (
        f"setpts=PTS-STARTPTS,fps={fps}:round=up:eof_action=pass,"
        f"scale='ceil(max({w},{h}*dar))':'ceil(max({h},{w}/dar))',"
        f"setsar=1,crop={w}:{h}:exact=1"
    )
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-protocol_whitelist",
        "file",
        "-ss",
        str(offset),
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-an",
        "-sn",
        "-dn",
        "-vf",
        filters,
        "-frames:v",
        str(n),
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    # Keep stderr inherited so a full diagnostic pipe can never stall the decoder.
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as process:
        try:
            raw = b""
            emitted = 0
            while emitted < n:
                data = process.stdout.read(w * h * 3)
                if not data:
                    break
                if len(data) != w * h * 3:
                    raise RuntimeError(f"Incomplete frame in {path}")
                raw = data
                if emitted + 1 == n:
                    break  # Reap FFmpeg before handing out the final frame.
                emitted += 1
                yield Image.frombytes("RGB", size, raw)
            if process.wait():
                raise RuntimeError(f"FFmpeg could not decode {path}")
        finally:
            if process.poll() is None:
                process.kill()
    if not raw:
        raise ValueError(f"No video frame at {offset}s in {path}")
    # Reconstruct from bytes because the caller may paint captions on each frame.
    for _ in range(emitted, n):
        yield Image.frombytes("RGB", size, raw)
