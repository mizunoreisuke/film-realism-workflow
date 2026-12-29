#!/usr/bin/env python3
"""Small, local production helpers. No external packages or network calls."""
import argparse
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = sorted(p.stem for p in (ROOT / "modules").glob("*.md") if p.name != "README.md")
TARGETS = {"plan": "文字方案与逐镜提示词", "pilot": "仅样片", "film": "完整成片", "source": "完整成片与可编辑工程"}
AUDIO = {"required": "需音轨", "optional": "音轨可选", "silent": "无音轨"}


def require(test, msg):
    if not test:
        raise ValueError(msg)


def read(path):
    return Path(path).read_text(encoding="utf-8-sig").strip()


def write(path, text):
    with Path(path).open("x", encoding="utf-8", newline="\n") as dest:
        dest.write(text.rstrip() + "\n")


def size(text):
    require(isinstance(text, str) and re.fullmatch(r"[1-9]\d{0,4}x[1-9]\d{0,4}", text), "size 示例 3840x2160")
    return tuple(map(int, text.split("x")))


def rate(value):
    require(type(value) in (int, str), "fps 使用整数或分数字符串")
    f = Fraction(value)
    require(0 < f <= 1000, "fps 需在 0–1000 内且大于零")
    return f


def filled(obj, field):
    return isinstance(obj.get(field), str) and bool(obj[field].strip())


def validate(p):
    require(isinstance(p, dict) and p.get("schema") == 1, "需要 schema 1 的项目 JSON")
    for field in ("title", "story"):
        require(filled(p, field), "缺少 " + field)
    require(isinstance(p.get("target"), str) and p["target"] in TARGETS, "target 错误")
    require(isinstance(p.get("audio"), str) and p["audio"] in AUDIO, "audio 错误")
    size(p.get("size"))
    rate(p.get("fps"))
    for k, minimum in (("first", 0), ("frames", 1)):
        require(type(p.get(k)) is int and p[k] >= minimum, f"{k} 必须是整数且 ≥ {minimum}")
    mods = p.get("modules")
    require(isinstance(mods, list) and all(m in MODULES for m in mods), "包含未知模块，见 modules/README.md")
    require(len(set(mods)) == len(mods), "重复的题材模块")
    shots = p.get("shots")
    require(isinstance(shots, list) and shots, "shots 不能为空")
    ids, cursor = set(), p["first"]
    for n, shot in enumerate(shots, 1):
        require(isinstance(shot, dict), f"第 {n} 镜需为对象")
        sid = shot.get("id")
        require(isinstance(sid, str) and re.fullmatch("[A-Za-z0-9_-]+", sid), f"第 {n} 镜 id 不合法")
        require(sid.casefold() not in ids, f"{sid} 镜号重复")
        ids.add(sid.casefold())
        require(type(shot.get("in")) is int and type(shot.get("out")) is int, f"{sid} 需要整数 in/out")
        require(shot["in"] == cursor, f'{sid} 有空缺或重叠，应从 {cursor} 开始，实际 {shot["in"]}')
        require(shot["out"] > cursor, f"{sid} 长度必须大于零")
        for field in ("action", "camera", "end", "test"):
            require(filled(shot, field), f"{sid} 缺少 {field}")
        cursor = shot["out"]
    require(cursor == p["first"] + p["frames"], "分镜总帧数与 frames 冲突")
    return p


def load(path):
    path = Path(path)
    return validate(json.loads(read(path / "project.json" if path.is_dir() else path)))


def summary(p):
    duration = p["frames"] / rate(p["fps"])
    return (f'{p["title"]} · {p["size"]} · {p["fps"]} fps · {p["frames"]} 帧 · '
            f'{float(duration):.4f} 秒 · [{p["first"]},{p["first"] + p["frames"]}) · '
            f'{len(p["shots"])} 镜 · {AUDIO[p["audio"]]}')


def initialize(a):
    f = rate(a.fps)
    exact = Fraction(a.seconds) * f
    frames = int(exact + Fraction(1, 2))
    require(exact > 0 and frames > 0, "时长太短，未达到一帧")
    p = validate(dict(schema=1, title=a.title, story=a.story, target=a.target, audio=a.audio,
                      size=a.size, fps=str(f), first=a.first, frames=frames, modules=a.module,
                      shots=[dict(id="S010", action=a.story, camera="按故事选择，开工时细化",
                                  end="交代故事结果并留存末帧状态", test="先验证最难动作和跨镜连续性",
                                  **{"in": a.first, "out": a.first + frames})]))
    dest = Path(a.folder)
    require(not dest.exists(), "目标已存在，请换一个新目录")
    dest.mkdir(parents=True)
    write(dest / "project.json", json.dumps(p, ensure_ascii=False, indent=2))
    for file in (ROOT / "templates").iterdir():
        if file.is_file() and file.suffix in {".md", ".csv"}:
            shutil.copyfile(file, dest / file.name)
    print(summary(p))
    if exact != frames:
        print(f"提示：目标时长对应 {exact} 帧，已就近取整到 {frames} 帧。")
    print("已建草案。开工前细化 project.json 的分镜和模板。")


def packet(p, notes):
    lines = ["# 本次委托", "", summary(p), "", p["story"], "", "交付范围　" + TARGETS[p["target"]],
             "", "## 本次镜头表（入帧含，出帧不含）", ""]
    for s in p["shots"]:
        lines.extend([f'### {s["id"]}　[{s["in"]},{s["out"]})', "", s["action"], "",
                      "- 机位　" + s["camera"], "- 结束　" + s["end"], "- 核查　" + s["test"], ""])
    for path in notes:
        require(Path(path).suffix.lower() in {".md", ".txt"}, "附记仅接受 .md 或 .txt")
        lines.extend(["## 随附项目资料", "", read(path), ""])
    start = read(ROOT / "AI_START.md")
    lines.extend(["---", "", start[:start.index("**给创作者**")].rstrip(), "", start[start.index("## 01　"):]])
    for module in p["modules"]:
        lines.extend(["", "---", "", read(ROOT / "modules" / (module + ".md"))])
    return "\n".join(lines)


def binary(name):
    exe = shutil.which(name)
    require(exe, f"找不到 {name}，请先安装并放入 PATH")
    return exe


def external(program, args):
    proc = subprocess.run([binary(program), *map(str, args)], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, encoding="utf-8", errors="replace")
    require(proc.returncode == 0 and not proc.stderr.strip(), program + " " + (proc.stderr.strip()[-1100:] or "失败"))
    return proc.stdout


def exr_header(src, length, expected_size):
    """Sanity-check single-part, non-deep scanline EXRs from the render helper."""
    src.seek(0)
    magic = src.read(8)
    require(length > 64 and magic[:4] == b"\x76\x2f\x31\x01", "EXR 文件头异常")
    flags = int.from_bytes(magic[4:], "little")
    require((flags & 0x1a00) == 0, "分块、深度或多部件 EXR 请用专用工具复核")
    def token():
        out = bytearray()
        for _ in range(256):
            ch = src.read(1)
            require(ch, "EXR 文件头截断")
            if ch == b"\0":
                return bytes(out)
            out.extend(ch)
        raise ValueError("EXR 属性名过长")
    info = {}
    for _ in range(4096):
        key = token()
        if not key:
            break
        token()
        raw = src.read(4)
        require(len(raw) == 4, "EXR 属性长度截断")
        n = int.from_bytes(raw, "little")
        require(0 < src.tell() + n <= length, "EXR 属性越界")
        if key in (b"dataWindow", b"compression"):
            require(n in (1, 16), "EXR 关键属性长度异常")
            info[key] = src.read(n)
        else:
            src.seek(n, 1)
    else:
        raise ValueError("EXR 属性过多")
    window = info.get(b"dataWindow",b"")
    require(len(window)==16, "EXR 缺 dataWindow")
    x0,y0,x1,y1 = struct.unpack("<4i",window)
    require((x1-x0+1,y1-y0+1) == expected_size, "EXR 数据区尺寸不符")
    if info.get(b"compression") == b"\x03":  # ZIP, up to 16 scanlines per block
        blocks=(expected_size[1]+15)//16
        offset=src.tell()+8*blocks
        raw=src.read(blocks*8)
        require(len(raw)==blocks*8, "EXR 偏移表截断")
        positions=struct.unpack(f"<{blocks}Q",raw)
        require(len(set(positions))==blocks and min(positions)>=offset and max(positions)+8<=length,
                "EXR 偏移表异常")
        src.seek(max(positions)+4)
        n=int.from_bytes(src.read(4),"little")
        require(n>0 and src.tell()+n<=length, "EXR 末块截断")


def frame_check(p, folder, ext):
    folder = Path(folder)
    require(folder.is_dir(), "帧目录不存在")
    issues, count, data_size = [], 0, 0
    expected_size = size(p["size"])
    begin, end = p["first"], p["first"] + p["frames"]
    for path in folder.iterdir():
        if path.suffix.lower() != "." + ext:
            continue
        m = re.fullmatch(r"frame_([0-9]{6,})\." + ext, path.name)
        if not m or not begin <= int(m[1]) < end or m[1] != f"{int(m[1]):06d}":
            if len(issues) < 10:
                issues.append("多余或命名错误 " + path.name)
            continue
        count += 1
        try:
            with path.open("rb") as src:
                b = src.read(32)
                length = path.stat().st_size
                data_size += length
                if ext == "png":
                    require(b.startswith(b"\x89PNG\r\n\x1a\n") and b[12:16] == b"IHDR" and length > 44,
                            "PNG 文件头异常")
                    require(struct.unpack(">II", b[16:24]) == expected_size, "PNG 尺寸不符")
                    src.seek(-12, 2)
                    require(src.read() == b"\x00\x00\x00\x00IEND\xaeB\x60\x82", "PNG 结尾异常")
                else:
                    exr_header(src, length, expected_size)
        except (OSError, ValueError) as exc:
            if len(issues) < 10:
                issues.append(path.name + " " + str(exc))
    if count < p["frames"]:
        missing = []
        for i in range(begin, end):
            if not (folder / f"frame_{i:06d}.{ext}").is_file():
                missing.append(str(i))
                if len(missing) == 8:
                    break
        issues.append(f'缺少 {p["frames"]-count} 帧，示例 ' + ", ".join(missing))
    require(not issues, "\n".join(issues))
    return f"{count} × {ext} · {data_size/1048576:.2f} MiB · 仅文件头、尺寸与命名初检，未逐像素解码"


def probe(p, file, decode=False, silent_review=False):
    file = Path(file).resolve()
    require(file.is_file() and file.suffix.lower() in {".mp4", ".mov", ".mkv", ".webm", ".m4v"},
            "请提供本地 MP4 / MOV / MKV / WebM / M4V 文件")
    args = ["-v", "error", "-protocol_whitelist", "file", "-count_frames", "-show_streams",
            "-of", "json", file]
    streams = json.loads(external("ffprobe", args))["streams"]
    video = [s for s in streams if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")]
    audio = [s for s in streams if s["codec_type"] == "audio"]
    require(len(video) == 1, "要求一路主视频流")
    v = video[0]
    require((v["width"], v["height"]) == size(p["size"]), "编码尺寸不符")
    f = rate(p["fps"])
    require(Fraction(v["avg_frame_rate"]) == f, f'平均帧率不符，实际 {v["avg_frame_rate"]}')
    require(int(v.get("nb_read_frames", 0)) == p["frames"], "解码帧数不符")
    spec = "silent" if silent_review else p["audio"]
    require(spec != "required" or audio, "缺少音轨")
    require(spec != "silent" or not audio, "应无音轨")
    warnings = []
    expected = p["frames"] / f
    if v.get("duration") is not None:
        require(abs(Fraction(v["duration"]) - expected) <= 1 / f, "视频流时长差超过一帧")
    else:
        warnings.append("缺视频流时长，单独复核")
    for stream in audio:
        if stream.get("duration") is not None:
            require(abs(Fraction(stream["duration"]) - expected) <= max(1 / f, Fraction(1, 20)),
                    "音轨与目标时长相差超过一帧或 50ms 中较大者")
        else:
            warnings.append("缺音轨时长，单独复核")
        if stream.get("start_time") is not None and v.get("start_time") is not None:
            if abs(Fraction(stream["start_time"]) - Fraction(v["start_time"])) > 1 / f:
                warnings.append("音视频流起点差超过一帧")
    if decode:
        external("ffmpeg", ["-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
                            "-i", file, "-map", "0:V", "-map", "0:a?", "-f", "null", "-"])
    fields = ["codec_name", "pix_fmt", "avg_frame_rate", "nb_read_frames", "color_range",
              "color_space", "color_transfer", "color_primaries"]
    return {"video": {key: v.get(key) for key in fields}, "audio_tracks": len(audio),
            "full_decode": decode, "silent_review": silent_review, "warnings": warnings,
            "scope": "仅核对媒体参数，恒定时间戳、内容和视听同步另查"}


def review(p, folder, output):
    output = Path(output).absolute()
    require(output.suffix.lower() == ".mp4" and not output.exists(), "请指定新的 .mp4 文件")
    require(all(n % 2 == 0 for n in size(p["size"])), "此审片编码需要偶数宽高")
    frame_check(p, folder, "png")
    pattern = str(Path(folder).resolve()).replace("%", "%%") + "/frame_%06d.png"
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp) / "review.mp4"
        external("ffmpeg", ["-nostdin", "-v", "error", "-xerror", "-n", "-framerate", p["fps"],
                            "-start_number", p["first"], "-i", pattern, "-frames:v", p["frames"],
                            "-an", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
                            "setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709",
                            "-c:v", "libx264",
                            "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
                            "-color_primaries", "bt709", "-color_trc", "iec61966-2-1",
                            "-crf", "17", "-movflags", "+faststart", work])
        report = probe(p, work, True, True)
        for key, expected in {"color_range":"tv", "color_primaries":"bt709", "color_space":"bt709",
                              "color_transfer":"iec61966-2-1"}.items():
            require(report["video"][key] == expected, f"审片文件色彩标签异常 {key}")
        with work.open("rb") as src, output.open("xb") as dest:
            shutil.copyfileobj(src, dest)
    return report


def parser():
    cli = argparse.ArgumentParser(description="影视写实制作工具 · 详见 docs/TOOLS.md")
    subs = cli.add_subparsers(dest="command", required=True)
    init = subs.add_parser("init", help="建立新私有项目")
    init.add_argument("folder")
    for field in ("title", "story", "seconds"):
        init.add_argument("--" + field, required=True)
    init.add_argument("--fps", default="60")
    init.add_argument("--size", default="3840x2160")
    init.add_argument("--first", type=int, default=1)
    init.add_argument("--target", choices=TARGETS, default="source")
    init.add_argument("--audio", choices=AUDIO, default="optional")
    init.add_argument("--module", action="append", choices=MODULES, default=[])
    check = subs.add_parser("check", help="帧表与预算检查")
    check.add_argument("--sec-per-frame", type=float)
    check.add_argument("--mib-per-frame", type=float)
    packet_cli = subs.add_parser("packet", help="生成单文件 AI 制作单")
    frames = subs.add_parser("frames", help="图像序列初检")
    video = subs.add_parser("probe", help="核查本地成片规格")
    encode = subs.add_parser("review", help="从 sRGB PNG 生成静音审片 MP4")
    for cmd in (check, packet_cli, frames, video, encode):
        cmd.add_argument("project", help="项目目录或 JSON 文件")
    packet_cli.add_argument("output")
    packet_cli.add_argument("--notes", action="append", default=[])
    for cmd in (frames, encode):
        cmd.add_argument("folder")
    frames.add_argument("--ext", choices=["png", "exr"], default="png")
    video.add_argument("file")
    video.add_argument("--decode", action="store_true")
    video.add_argument("--silent-review", action="store_true")
    encode.add_argument("output")
    return cli


def main():
    a = parser().parse_args()
    if a.command == "init":
        initialize(a)
        return
    p = load(a.project)
    print(summary(p))
    if a.command == "check":
        if a.sec_per_frame is not None:
            require(0 < a.sec_per_frame < float("inf"), "耗时应为正数")
            print(f'单队列纯渲染约 {p["frames"] * a.sec_per_frame / 3600:.3f} 小时')
        if a.mib_per_frame is not None:
            require(0 < a.mib_per_frame < float("inf"), "单帧大小应为正数")
            print(f'单套帧约 {p["frames"] * a.mib_per_frame / 1024:.2f} GiB')
    elif a.command == "packet":
        require(Path(a.output).suffix.lower() == ".md", "请提供新的 .md 文件")
        write(a.output, packet(p, a.notes))
    elif a.command == "frames":
        print(frame_check(p, a.folder, a.ext))
    elif a.command == "probe":
        print(json.dumps(probe(p, a.file, a.decode, a.silent_review), ensure_ascii=False, indent=2))
    elif a.command == "review":
        print(json.dumps(review(p, a.folder, a.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError) as exc:
        print(f"检查未通过　{exc}", file=sys.stderr)
        sys.exit(2)
