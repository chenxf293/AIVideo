"""Concatenate the latest approved video version for each shot in approved.md."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


VERSION_PATTERN = re.compile(r"^shot-(\d+)-v(\d+)$")
SECTION_PATTERN = re.compile(r"(?m)(?=^#{1,6}\s)")
VERSION_LINE = re.compile(r"(?m)^\s*-\s*分镜版本：\s*`?(shot-\d+-v\d+)")
PASSED_LINE = re.compile(r"(?m)^\s*-\s*状态：视频已通过\s*$")
VIDEO_PATH_LINE = re.compile(r"(?m)^\s*-\s*视频路径：\s*(.+?)\s*$")
FILENAME_PATTERN = re.compile(r"文件名为\s*`([^`]+)`")
PTS_TIME_PATTERN = re.compile(r"\bpts_time:([+-]?(?:\d+(?:\.\d*)?|\.\d+))")
SEARCH_WINDOW_SECONDS = 1.5
ANALYSIS_WIDTH = 96
ANALYSIS_HEIGHT = 54
FRAME_BYTES = ANALYSIS_WIDTH * ANALYSIS_HEIGHT * 3


@dataclass(frozen=True)
class ApprovedVideo:
    shot_number: int
    version_number: int
    version_name: str
    path: str
    filename: str


@dataclass(frozen=True)
class VideoInfo:
    duration: float
    width: int
    height: int
    has_audio: bool


@dataclass(frozen=True)
class FrameSample:
    timestamp: float
    pixels: bytes


@dataclass(frozen=True)
class JoinPoint:
    left_timestamp: float
    left_end: float
    right_timestamp: float
    difference: float


def parse_approved_videos(markdown: str) -> list[ApprovedVideo]:
    records: list[ApprovedVideo] = []
    for section in SECTION_PATTERN.split(markdown):
        version_match = VERSION_LINE.search(section)
        if not version_match or not PASSED_LINE.search(section):
            continue

        version_name = version_match.group(1)
        version_parts = VERSION_PATTERN.fullmatch(version_name)
        if not version_parts:
            raise ValueError(f"无法解析分镜版本：{version_name}")

        path_match = VIDEO_PATH_LINE.search(section)
        path = ""
        filename = ""
        if path_match:
            raw_path = path_match.group(1).strip()
            if raw_path.startswith("未在"):
                filename_match = FILENAME_PATTERN.search(raw_path)
                if filename_match:
                    filename = filename_match.group(1)
            elif raw_path:
                path = raw_path.strip("`")
                filename = Path(path).name

        if not path and not filename:
            raise ValueError(f"{version_name} 的通过记录没有视频路径或文件名")

        records.append(
            ApprovedVideo(
                shot_number=int(version_parts.group(1)),
                version_number=int(version_parts.group(2)),
                version_name=version_name,
                path=path,
                filename=filename,
            )
        )

    latest_by_shot: dict[int, ApprovedVideo] = {}
    for record in records:
        current = latest_by_shot.get(record.shot_number)
        if current is None or record.version_number > current.version_number:
            latest_by_shot[record.shot_number] = record
        elif record.version_number == current.version_number:
            if record.path != current.path or record.filename != current.filename:
                raise ValueError(
                    f"{record.version_name} 在 approved.md 中有冲突的视频路径"
                )

    if not latest_by_shot:
        raise ValueError("approved.md 中没有可拼接的已通过视频记录")

    return [latest_by_shot[number] for number in sorted(latest_by_shot)]


def resolve_video_path(
    record: ApprovedVideo, repo_root: Path, topic: str
) -> Path:
    if record.path:
        candidate = Path(record.path)
        if not candidate.is_absolute():
            candidate = repo_root / candidate
    else:
        candidate = repo_root / "videos" / topic / record.filename

    candidate = candidate.resolve()
    if not candidate.is_file():
        raise FileNotFoundError(
            f"{record.version_name} 对应的视频不存在：{candidate}"
        )
    return candidate


def probe_video(path: Path, ffprobe: str) -> VideoInfo:
    result = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type,width,height",
            "-of",
            "json",
            str(path),
        ],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode:
        raise RuntimeError(
            result.stderr.strip() or f"无法读取视频信息：{path}"
        )

    metadata = json.loads(result.stdout)
    if not isinstance(metadata, dict):
        raise ValueError(f"视频元数据格式无效：{path}")
    streams = metadata.get("streams")
    if not isinstance(streams, list):
        raise ValueError(f"视频没有有效的流信息：{path}")

    video_streams = [
        stream
        for stream in streams
        if isinstance(stream, dict) and stream.get("codec_type") == "video"
    ]
    if not video_streams:
        raise ValueError(f"找不到视频流：{path}")
    stream = video_streams[0]
    format_data = metadata.get("format")
    raw_duration = (
        format_data.get("duration") if isinstance(format_data, dict) else None
    )
    try:
        duration = float(raw_duration)
        width = int(stream["width"])
        height = int(stream["height"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"视频时长或画面尺寸缺失：{path}") from exc
    if duration <= 0 or width <= 0 or height <= 0:
        raise ValueError(f"视频时长或画面尺寸无效：{path}")

    has_audio = any(
        isinstance(item, dict) and item.get("codec_type") == "audio"
        for item in streams
    )
    if not has_audio:
        raise ValueError(f"视频缺少音频流，无法与其他片段对齐：{path}")
    return VideoInfo(duration, width, height, has_audio)


def extract_window_frames(
    path: Path,
    start: float,
    end: float,
    ffmpeg: str,
) -> list[FrameSample]:
    if end <= start:
        raise ValueError(f"无效的帧搜索范围：{path} ({start:.3f}–{end:.3f}s)")

    filter_graph = (
        f"select='between(t,{start:.6f},{end:.6f})',"
        f"scale={ANALYSIS_WIDTH}:{ANALYSIS_HEIGHT}:flags=area,"
        "format=rgb24,showinfo"
    )
    result = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "info",
            "-nostdin",
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-an",
            "-vf",
            filter_graph,
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ],
        check=False,
        capture_output=True,
    )
    if result.returncode:
        error = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(error or f"读取搜索帧失败：{path}")
    if len(result.stdout) % FRAME_BYTES:
        raise RuntimeError(f"解码帧数据长度无效：{path}")

    timestamps = [
        float(match)
        for match in PTS_TIME_PATTERN.findall(
            result.stderr.decode("utf-8", errors="replace")
        )
    ]
    frame_count = len(result.stdout) // FRAME_BYTES
    if frame_count == 0 or len(timestamps) != frame_count:
        raise RuntimeError(
            f"无法为搜索帧匹配时间戳：{path} "
            f"(frames={frame_count}, timestamps={len(timestamps)})"
        )

    return [
        FrameSample(
            timestamp=timestamps[index],
            pixels=result.stdout[index * FRAME_BYTES : (index + 1) * FRAME_BYTES],
        )
        for index in range(frame_count)
    ]


def mean_absolute_difference(left: bytes, right: bytes) -> float:
    if len(left) != len(right):
        raise ValueError("待比较帧的像素尺寸不同")
    return sum(abs(a - b) for a, b in zip(left, right)) / len(left)


def find_join_point(
    left_path: Path,
    left_info: VideoInfo,
    left_start: float,
    left_end: float,
    right_path: Path,
    right_info: VideoInfo,
    right_start: float,
    right_end: float,
    ffmpeg: str,
) -> JoinPoint:
    left_window_start = max(
        left_start, left_end - SEARCH_WINDOW_SECONDS
    )
    right_window_end = min(
        right_end, right_start + SEARCH_WINDOW_SECONDS
    )
    left_frames = extract_window_frames(
        left_path, left_window_start, left_end, ffmpeg
    )
    right_frames = extract_window_frames(
        right_path, right_start, right_window_end, ffmpeg
    )

    best: tuple[float, float, int, FrameSample] | None = None
    for left_index, left_frame in enumerate(left_frames):
        for right_frame in right_frames:
            difference = mean_absolute_difference(
                left_frame.pixels, right_frame.pixels
            )
            total_trim = (
                left_end - left_frame.timestamp
                + right_frame.timestamp - right_start
            )
            candidate = (
                difference,
                total_trim,
                left_index,
                right_frame,
            )
            if best is None or candidate[:2] < best[:2]:
                best = candidate

    if best is None:
        raise RuntimeError(
            f"找不到可比较的衔接帧：{left_path.name} -> {right_path.name}"
        )

    difference, _, left_index, right_frame = best
    left_frame = left_frames[left_index]
    if left_index + 1 < len(left_frames):
        trim_end = left_frames[left_index + 1].timestamp
    else:
        trim_end = left_end
    if trim_end <= left_frame.timestamp:
        raise RuntimeError(
            f"无法确定匹配尾帧的结束时间：{left_path.name}"
        )

    return JoinPoint(
        left_timestamp=left_frame.timestamp,
        left_end=min(trim_end, left_info.duration),
        right_timestamp=right_frame.timestamp,
        difference=difference,
    )


def find_join_points(
    videos: list[Path], infos: list[VideoInfo], ffmpeg: str
) -> tuple[list[float], list[float], list[JoinPoint]]:
    first_size = (infos[0].width, infos[0].height)
    if any((info.width, info.height) != first_size for info in infos[1:]):
        raise ValueError("各视频分辨率不一致，无法在保留原始帧的模式下拼接")

    starts = [0.0] * len(videos)
    ends = [info.duration for info in infos]
    joins: list[JoinPoint] = []
    for index in range(len(videos) - 1):
        join = find_join_point(
            videos[index],
            infos[index],
            starts[index],
            ends[index],
            videos[index + 1],
            infos[index + 1],
            starts[index + 1],
            ends[index + 1],
            ffmpeg,
        )
        starts[index + 1] = join.right_timestamp
        ends[index] = join.left_end
        if starts[index] >= ends[index]:
            raise ValueError(
                f"{index + 1}号镜头的保留时段为空，无法拼接"
            )
        joins.append(join)
    if starts[-1] >= ends[-1]:
        raise ValueError("最后一个镜头的保留时段为空，无法拼接")
    return starts, ends, joins


def concatenate(
    videos: list[Path],
    starts: list[float],
    ends: list[float],
    output: Path,
    ffmpeg: str,
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(
            f"输出文件已存在，不会覆盖：{output}"
        )

    temporary_output = None
    try:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{output.stem}.",
            suffix=".mp4",
            dir=output.parent,
        )
        os.close(descriptor)
        temporary_output = Path(temporary_name)
        temporary_output.unlink()

        filter_parts: list[str] = []
        concat_inputs: list[str] = []
        for index, (start, end) in enumerate(zip(starts, ends)):
            if end <= start:
                raise ValueError(
                    f"镜头 {index + 1} 的保留区间无效：{start:.3f}–{end:.3f}s"
                )
            filter_parts.append(
                f"[{index}:v:0]trim=start={start:.6f}:end={end:.6f},"
                f"setpts=PTS-STARTPTS,format=yuv420p[v{index}]"
            )
            filter_parts.append(
                f"[{index}:a:0]atrim=start={start:.6f}:end={end:.6f},"
                f"asetpts=PTS-STARTPTS,aresample=48000,"
                f"aformat=sample_rates=48000:channel_layouts=stereo[a{index}]"
            )
            concat_inputs.extend((f"[v{index}]", f"[a{index}]"))
        filter_parts.append(
            "".join(concat_inputs)
            + f"concat=n={len(videos)}:v=1:a=1[vout][aout]"
        )

        command = [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
        ]
        for video in videos:
            command.extend(["-i", str(video)])
        command.extend(
            [
                "-filter_complex",
                ";".join(filter_parts),
                "-map",
                "[vout]",
                "-map",
                "[aout]",
                "-fps_mode",
                "passthrough",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                "-avoid_negative_ts",
                "make_zero",
                "-movflags",
                "+faststart",
                "-n",
                str(temporary_output),
            ]
        )
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode:
            raise RuntimeError(
                result.stderr.strip() or "ffmpeg 视频拼接失败"
            )
        if not temporary_output.is_file() or temporary_output.stat().st_size == 0:
            raise RuntimeError("ffmpeg 未生成有效的输出文件")
        temporary_output.rename(output)
        temporary_output = None
    finally:
        if temporary_output is not None:
            temporary_output.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="按 shot 编号拼接 approved.md 中每镜头最新的已通过视频"
    )
    parser.add_argument(
        "approved_md",
        type=Path,
        help="项目资料目录下的 approved.md 路径",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="另存输出路径；相对路径按仓库根目录解析，默认 final-videos/<主题>/<主题>-final.mp4",
    )
    args = parser.parse_args()

    approved_path = args.approved_md.resolve()
    if not approved_path.is_file():
        parser.error(f"approved.md 不存在：{approved_path}")
    if not approved_path.parent.name.lower().startswith("ch"):
        parser.error("approved.md 应位于 topics/<主题>/chXX/ 目录中")

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        parser.error("找不到 ffmpeg，请先安装并加入 PATH")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        parser.error("找不到 ffprobe，无法分析相邻镜头的帧相似度")

    repo_root = Path(__file__).resolve().parents[1]
    topic = approved_path.parent.parent.name
    try:
        records = parse_approved_videos(
            approved_path.read_text(encoding="utf-8")
        )
        videos = [
            resolve_video_path(record, repo_root, topic)
            for record in records
        ]
        infos = [probe_video(video, ffprobe) for video in videos]
        starts, ends, joins = find_join_points(videos, infos, ffmpeg)
        output = args.output or (
            repo_root / "final-videos" / topic / f"{topic}-final.mp4"
        )
        if not output.is_absolute():
            output = repo_root / output
        output = output.resolve()
        concatenate(videos, starts, ends, output, ffmpeg)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))

    sys.stdout.write("拼接顺序：\n")
    for record, video in zip(records, videos):
        sys.stdout.write(f"- {record.version_name}: {video}\n")
    for index, join in enumerate(joins):
        left_record = records[index]
        right_record = records[index + 1]
        sys.stdout.write(
            f"衔接 {left_record.version_name} -> {right_record.version_name}: "
            f"尾帧 {join.left_timestamp:.3f}s，"
            f"首帧 {join.right_timestamp:.3f}s，"
            f"RGB平均绝对差 {join.difference:.2f}/255；"
            f"保留前段至 {join.left_end:.3f}s，后段从 "
            f"{join.right_timestamp:.3f}s 开始\n"
        )
    for index, (start, end, info) in enumerate(zip(starts, ends, infos)):
        sys.stdout.write(
            f"保留 {records[index].version_name}: "
            f"{start:.3f}–{end:.3f}s / {info.duration:.3f}s\n"
        )
    sys.stdout.write(f"输出文件：{output}\n")
    sys.stdout.write(f"文件大小：{output.stat().st_size} bytes\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
