"""Audit a Snapcut export with ffprobe and full audio/video decodes."""

import argparse
import json
import math
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np

FPS = 30
FRAME_SIZES = {
    (1080, 1920): (54, 96),
    (1920, 1080): (96, 54),
}


def plan(path, bpm):
    cuts = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(cuts, list) or not cuts:
        raise ValueError("cuts.json 需要至少一个分镜")
    stop, drift = 0, 0.0
    for i, cut in enumerate(cuts, 1):
        start, end = cut["start_frame"], cut["end_frame_exclusive"]
        if type(start) is not int or type(end) is not int or start != stop or end <= start:
            raise ValueError(f"第 {i} 镜帧区间无效或不连续")
        # speech_s is rounded to the nearest millisecond when exported.
        if not 0 < cut["speech_s"] <= (end - start) / FPS + 0.0005:
            raise ValueError(f"第 {i} 镜的 speech_s 无效或超过镜头时长")
        # The final tail is deliberately off the grid. Only compare internal cuts.
        if i > 1:
            drift = max(drift, abs(math.remainder(start / FPS, 30 / bpm)))
        stop = end
    print(f"分镜表  {len(cuts)} 镜均容纳对应旁白，计划总长 {stop / FPS:.3f} s")
    if len(cuts) > 1:
        print(f"计划切点  {bpm:g} BPM 半拍网格，最大偏差 {1000 * drift:.2f} ms")
    if drift > 0.5 / FPS + 1e-9:
        raise ValueError("计划切点偏差超过半帧，请核对 BPM 和 cuts.json")
    return stop


def check(path, expected):
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
        )
    )["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    if not video or not audio or video["codec_name"] != "h264" or audio["codec_name"] != "aac":
        raise ValueError("成片需要 H.264 视频轨和 AAC 音轨")
    size = (int(video["width"]), int(video["height"]))
    if size not in FRAME_SIZES:
        raise ValueError(f"成片应为 1080×1920 或 1920×1080，实际为 {size[0]}×{size[1]}")
    if Fraction(video["avg_frame_rate"]) != FPS:
        raise ValueError(f"成片应为 30 fps，实际为 {video['avg_frame_rate']}")
    probe_w, probe_h = FRAME_SIZES[size]
    block = probe_w * probe_h
    for stream in (video, audio):
        duration = float(stream["duration"])
        if not abs(duration - expected / FPS) <= 1 / FPS + 1e-6:
            raise ValueError(f"{stream['codec_type']} 轨时长 {duration:.3f} s 与计划相差超过一帧")

    cmd = ["ffmpeg", "-v", "error", "-xerror", "-nostdin", "-i", str(path)]
    raw = subprocess.check_output(cmd + ["-map", "0:a:0", "-f", "f32le", "-"])
    peak = float(np.max(np.abs(np.frombuffer(raw, dtype="<f4")), initial=0))
    if not 0 < peak < math.inf:
        raise ValueError("音轨为空、全静音或含无效采样")
    print(f"音轨  AAC {audio['duration']} s，解码采样峰值 {20 * math.log10(peak):.1f} dBFS")

    # Inspect every frame at low resolution, retaining only two frames at once.
    cmd += [
        "-map",
        "0:v:0",
        "-vf",
        f"scale={probe_w}:{probe_h}:flags=area,format=gray",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    previous = None
    count = still = longest = black = 0
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while data := proc.stdout.read(block):
            if len(data) != block:
                raise ValueError("未能解码完整帧")
            frame = np.frombuffer(data, dtype=np.uint8).astype(np.int16)
            if np.mean(frame <= 12) >= 0.99:
                if not black:
                    first_black = count
                black += 1
            frozen = previous is not None and np.mean(np.abs(frame - previous)) < 0.15
            still = still + 1 if frozen else 1
            longest = max(still, longest)
            previous = frame
            count += 1
        if proc.wait():
            raise ValueError("视频解码失败")
    print(
        f"画面  H.264 {size[0]}×{size[1]} {FPS} fps，"
        f"{count} 帧，{video['duration']} s，黑帧 {black}"
    )
    if longest >= FPS:
        print(f"提示  最长近似静止画面 {longest / FPS:.2f} s，请确认是否有意定格")
    if count != expected:
        raise ValueError(f"解码帧数与计划的 {expected} 帧不符")
    if black:
        raise ValueError(f"首个黑帧位于 {first_black / FPS:.3f} s")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="核对分镜表与成片，切点误差只按计划帧计算")
    cli.add_argument("directory", type=Path, help="含 cuts.json 和 film.mp4 的目录")
    cli.add_argument("--bpm", type=float, default=120, help="项目配乐速度，默认 120")
    args = cli.parse_args()
    if not 60 <= args.bpm <= 200:
        cli.error("BPM 需在 60 到 200 之间")
    try:
        frames = plan(args.directory / "cuts.json", args.bpm)
        check((args.directory / "film.mp4").resolve(), frames)
    except (
        OSError,
        KeyError,
        TypeError,
        ValueError,
        ArithmeticError,
        subprocess.SubprocessError,
    ) as exc:
        cli.exit(1, f"检查失败  {exc}\n")
