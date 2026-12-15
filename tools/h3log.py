"""Append ComfyUI generation and video metadata to an approved-shot log."""

import argparse
import json
import math
import subprocess
import sys
from datetime import datetime
from pathlib import Path


PARAMETER_NAMES = (
    "seed",
    "steps",
    "lora",
    "width",
    "height",
    "ref_image_size",
    "sampler_name",
    "scheduler",
)


def extract_params(video: str) -> list[str]:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration:format_tags=prompt:stream=codec_type,width,height,duration",
            "-of",
            "json",
            video,
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    metadata = json.loads(result.stdout)
    if not isinstance(metadata, dict):
        raise ValueError("ffprobe 返回的视频元数据格式无效")
    format_data = metadata.get("format")
    tags = format_data.get("tags", {}) if isinstance(format_data, dict) else {}
    prompt = tags.get("prompt") if isinstance(tags, dict) else None
    if not isinstance(prompt, str) or not prompt:
        raise ValueError(
            "视频里没有 ComfyUI 的 prompt 元数据（是否被剪辑或转码过？）"
        )

    graph = json.loads(prompt)
    if not isinstance(graph, dict):
        raise ValueError("视频里的 ComfyUI prompt 元数据格式无效")

    params: list[str] = []
    for node_id, node in graph.items():
        if not isinstance(node, dict):
            raise ValueError(f"ComfyUI 节点 {node_id} 格式无效")
        class_type = node.get("class_type", "")
        inputs = node.get("inputs", {})
        if not isinstance(class_type, str) or not isinstance(inputs, dict):
            raise ValueError(f"ComfyUI 节点 {node_id} 格式无效")
        for name, value in inputs.items():
            if isinstance(value, list):
                continue
            if name == "mode" and class_type.startswith("MiniMaxH3Easy"):
                encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
                params.append(f"{class_type}#{node_id}.mode={encoded}")
                continue
            if any(parameter in name for parameter in PARAMETER_NAMES):
                encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
                params.append(f"{class_type}#{node_id}.{name}={encoded}")

    if not any(".mode=" in param for param in params):
        params.append("actual_mode=unknown")

    streams = metadata.get("streams")
    video_streams = (
        [stream for stream in streams if isinstance(stream, dict) and stream.get("codec_type") == "video"]
        if isinstance(streams, list)
        else []
    )
    video_stream = video_streams[0] if video_streams else {}
    width = video_stream.get("width")
    height = video_stream.get("height")
    has_dimensions = (
        isinstance(width, int)
        and not isinstance(width, bool)
        and width > 0
        and isinstance(height, int)
        and not isinstance(height, bool)
        and height > 0
    )
    if has_dimensions:
        params.append(f"output_resolution={width}x{height}")
    else:
        params.append("output_resolution=unknown")

    duration = _parse_duration(video_stream.get("duration"))
    if duration is None and isinstance(format_data, dict):
        duration = _parse_duration(format_data.get("duration"))
    params.append(f"duration={duration:.2f}s" if duration is not None else "duration=unknown")

    return sorted(params)


def _parse_duration(value: object) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        duration = float(value)
    except (TypeError, ValueError):
        return None
    return duration if math.isfinite(duration) and duration >= 0 else None


def append_record(shot: str, output: str, video: str, params: list[str]) -> str:
    line = (
        f"- {datetime.now().strftime('%Y-%m-%d')} | {shot} | "
        f"{Path(video).name} | {'; '.join(params)}\n"
    )
    with Path(output).open("a", encoding="utf-8") as file:
        file.write(line)
    return line


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "读取 ComfyUI 参数和视频模式、尺寸、时长，"
            "追加到 approved.md（需要 ffprobe）"
        )
    )
    parser.add_argument("-shot", default="", help="分镜号")
    parser.add_argument("-o", default="approved.md", help="记录文件")
    parser.add_argument("video", help="用户指定的视频文件路径")
    args = parser.parse_args()

    try:
        params = extract_params(args.video)
        line = append_record(args.shot, args.o, args.video, params)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, ValueError) as exc:
        detail = (
            exc.stderr.strip()
            if isinstance(exc, subprocess.CalledProcessError) and exc.stderr
            else str(exc)
        )
        parser.error(detail)

    sys.stdout.write(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
