"""Extract a video's last frame to a chapter/story frame asset."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def resolve_output(chapter: str, shot: str, output: str) -> Path:
    if output:
        return Path(output)

    shot_slug = shot.replace(".", "-").replace("_", "-")
    return Path("assets") / "frames" / f"{chapter}-{shot_slug}.png"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="从用户指定的已确认视频提取最后一帧"
    )
    parser.add_argument("video", help="视频完整路径")
    parser.add_argument("-chapter", default="", help="章节编号，如 ch01")
    parser.add_argument("-shot", default="", help="分镜版本，如 shot-01-v2")
    parser.add_argument("-o", "--output", default="", help="输出 PNG 完整或相对路径")
    args = parser.parse_args()

    if not shutil.which("ffmpeg"):
        parser.error("找不到 ffmpeg，请先安装并加入 PATH")

    video = Path(args.video)
    if not video.is_file():
        parser.error(f"视频文件不存在：{video}")

    output = resolve_output(args.chapter, args.shot, args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "ffmpeg",
        "-y",
        "-sseof",
        "-1",
        "-i",
        str(video),
        "-vf",
        "reverse",
        "-frames:v",
        "1",
        "-q:v",
        "2",
        str(output),
    ]

    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as exc:
        parser.error(f"尾帧提取失败：{exc}")

    if not output.is_file():
        parser.error(f"尾帧文件未生成：{output}")

    sys.stdout.write(str(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
