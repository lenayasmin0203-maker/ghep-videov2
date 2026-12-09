"""Xử lý video bằng FFmpeg (không phụ thuộc giao diện)."""
import json, os, random, re, shutil, subprocess, sys, tempfile
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".flv", ".wmv", ".ts", ".3gp"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".wma"}
NOWINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

DEFAULTS = {
    "group_size": 3, "prefix": "Video_", "leftover": "keep",
    "resolution": "source", "fps": "source", "quality": "balanced",
    "trim_head": 0.0, "trim_tail": 0.0,
    "mute": False, "normalize": True, "lufs": -14, "volume": 100, "speed": 100,
    "music_on": False, "music_dir": "", "music_volume": 25, "music_duck": True, "music_loop": True,
    "logo_on": False, "logo_path": "", "logo_size": 18, "logo_opacity": 90,
    "logo_x": 0.80, "logo_y": 0.10,
    "texts": [],
    "conflict": "rename",
}

def new_text(index=0):
    return {"on": True, "text": "", "size": 6, "color": "#ffffff", "opacity": 100,
            "x": 0.5, "y": min(0.9, 0.2 + 0.12 * index), "start": 0.0, "duration": 3.0,
            "whole": False, "from_end": False}

def merged(settings):
    out = json.loads(json.dumps(DEFAULTS))
    settings = dict(settings or {})
    legacy = [settings.pop(k) for k in ("text1", "text2") if k in settings]
    if legacy and "texts" not in settings:  # preset cũ có 2 khung chữ
        settings["texts"] = legacy
    for key, value in settings.items():
        if key == "texts":
            out[key] = [{**new_text(i), **t} for i, t in enumerate(value)]
        elif isinstance(out.get(key), dict):
            out[key].update(value)
        elif key in out:
            out[key] = value
    return out

def app_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

def data_dir():
    base = os.environ.get("GHEPVIDEO_DATA")
    path = Path(base) if base else Path(os.environ.get("APPDATA", Path.home() / ".config")) / "GhepVideo"
    path.mkdir(parents=True, exist_ok=True)
    return path

def tool(name):
    exe = name + (".exe" if os.name == "nt" else "")
    local = app_dir() / "tools" / exe
    return str(local) if local.exists() else (shutil.which(name) or name)

def load_json(name, fallback):
    try:
        return json.loads((data_dir() / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fallback

def save_json(name, value):
    tmp = data_dir() / (name + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, data_dir() / name)

def run(args, timeout=None):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, creationflags=NOWINDOW)

def natural_key(path):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", str(path))]

def probe(path):
    r = run([tool("ffprobe"), "-v", "error", "-print_format", "json",
             "-show_format", "-show_streams", str(path)], timeout=60)
    if r.returncode:
        raise RuntimeError(f"Không đọc được video: {Path(path).name}")
    info = json.loads(r.stdout)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    if not video:
        raise RuntimeError(f"File không có hình: {Path(path).name}")
    w, h = int(video["width"]), int(video["height"])
    rotation = 0
    for side in video.get("side_data_list", []):
        rotation = int(side.get("rotation", rotation))
    if abs(rotation) % 180 == 90:
        w, h = h, w
    fps_text, fps = "30", 30.0
    for key in ("avg_frame_rate", "r_frame_rate"):
        try:
            a, b = video.get(key, "0/0").split("/")
            value = float(a) / float(b)
        except (ValueError, ZeroDivisionError):
            continue
        if 1 <= value <= 120:
            fps_text, fps = video[key], value
            break
    duration = float(video.get("duration") or info["format"].get("duration") or 0)
    return {"path": str(path), "w": w, "h": h, "fps": fps, "fps_text": fps_text,
            "duration": duration,
            "audio": any(s["codec_type"] == "audio" for s in info["streams"])}

def make_groups(items, size, leftover):
    size = max(1, int(size))
    groups = [items[i:i + size] for i in range(0, len(items), size)]
    if groups and len(groups[-1]) < size and leftover == "skip":
        groups.pop()
    return groups

def unique_path(folder, name, taken=()):
    taken = {os.path.normcase(os.path.abspath(p)) for p in taken}
    n = 1
    while True:
        path = Path(folder) / (f"{name}.mp4" if n == 1 else f"{name} ({n}).mp4")
        if not path.exists() and os.path.normcase(os.path.abspath(path)) not in taken:
            return str(path)
        n += 1

def output_size(settings, first):
    if settings["resolution"] == "source":
        width = min(1440, max(720, min(first["w"], first["h"])))
    else:
        width = int(settings["resolution"])
    width -= width % 2
    height = round(width * 16 / 9)
    return width, height + height % 2

def clip_length(clip, settings):
    length = clip["duration"] - settings["trim_head"] - settings["trim_tail"]
    if length < 0.2:
        raise RuntimeError(f"Clip quá ngắn sau khi cắt đầu/đuôi: {Path(clip['path']).name}")
    return length

def loudness_gain(clip, settings):
    """Đo độ to của clip rồi trả về số dB cần bù để đạt mức mục tiêu."""
    r = run([tool("ffmpeg"), "-hide_banner", "-nostats", "-ss", f"{settings['trim_head']:.3f}",
             "-t", f"{clip_length(clip, settings):.3f}", "-i", clip["path"], "-vn",
             "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    found = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    if not found:
        return 0.0
    measured = float(json.loads(found[-1])["input_i"])
    if not -60 < measured < 20:  # gần như im lặng thì giữ nguyên
        return 0.0
    return max(-30.0, min(30.0, settings["lufs"] - measured))

def pick_music(settings):
    folder = Path(settings["music_dir"])
    files = [p for p in folder.iterdir() if p.suffix.lower() in AUDIO_EXT] if folder.is_dir() else []
    if not files:
        raise RuntimeError("Thư mục nhạc nền không có file nhạc.")
    return str(random.choice(files))

def build_graph(clips, settings, gains, overlays, music):
    """overlays: [(png, bắt_đầu, kết_thúc)] đã đúng kích thước khung hình."""
    W, H = output_size(settings, clips[0])
    fps = clips[0]["fps_text"] if settings["fps"] == "source" else str(settings["fps"])
    speed = settings["speed"] / 100
    total = sum(clip_length(c, settings) for c in clips) / speed
    inputs, chains, pads = [], [], ""
    for i, clip in enumerate(clips):
        length = clip_length(clip, settings)
        inputs += ["-ss", f"{settings['trim_head']:.3f}", "-t", f"{length:.3f}", "-i", clip["path"]]
        if abs(clip["w"] / clip["h"] - W / H) < 0.01:
            fit = f"[{i}:v:0]setpts=PTS-STARTPTS,scale={W}:{H}:flags=lanczos"
        else:
            chains.append(f"[{i}:v:0]setpts=PTS-STARTPTS,split[a{i}][b{i}]")
            chains.append(f"[a{i}]scale={W//4}:{H//4}:force_original_aspect_ratio=increase,"
                          f"crop={W//4}:{H//4},gblur=sigma=8,scale={W}:{H}[bg{i}]")
            chains.append(f"[b{i}]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg{i}]")
            fit = f"[bg{i}][fg{i}]overlay=(W-w)/2:(H-h)/2"
        chains.append(f"{fit},setsar=1,fps={fps},format=yuv420p,"
                      f"tpad=stop_mode=clone:stop_duration=1,trim=0:{length:.3f}[v{i}]")
        if clip["audio"] and not settings["mute"]:
            chains.append(f"[{i}:a:0]asetpts=PTS-STARTPTS,aresample=48000,"
                          f"aformat=sample_fmts=fltp:channel_layouts=stereo,volume={gains[i]:.2f}dB,"
                          f"apad,atrim=0:{length:.3f}[s{i}]")
        else:
            chains.append(f"anullsrc=r=48000:cl=stereo,aformat=sample_fmts=fltp,atrim=0:{length:.3f}[s{i}]")
        pads += f"[v{i}][s{i}]"
    chains.append(f"{pads}concat=n={len(clips)}:v=1:a=1[cv][ca]")
    chains.append(f"[cv]setpts=PTS/{speed},fps={fps}[v_0]")
    voice = [f"atempo={speed}"] if speed != 1 else []
    voice.append(f"volume={settings['volume'] / 100:.2f}")
    chains.append(f"[ca]{','.join(voice)}[voice]")

    index, last = len(clips), "v_0"
    for n, (png, start, end) in enumerate(overlays, 1):
        inputs += ["-i", png]
        enable = "" if start is None else f":enable='between(t,{start:.3f},{end:.3f})'"
        chains.append(f"[{last}][{index}:v]overlay=0:0{enable}[v_{n}]")
        last, index = f"v_{n}", index + 1
    chains.append(f"[{last}]format=yuv420p[vout]")

    if music:
        inputs += (["-stream_loop", "-1"] if settings["music_loop"] else []) + ["-i", music]
        level = settings["music_volume"] / 100
        if settings["mute"]:  # không có tiếng nói thì nhạc to hơn cho đủ nghe
            level = min(1.0, level * 3)
        chains.append(f"[{index}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                      f"atrim=0:{total:.3f},volume={level:.2f}[music]")
        if settings["music_duck"] and not settings["mute"]:
            chains.append("[voice]asplit[voice1][key]")
            chains.append("[music][key]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400[bed]")
        else:
            chains.append("[voice]anull[voice1]")
            chains.append("[music]anull[bed]")
        chains.append("[voice1][bed]amix=inputs=2:duration=first:normalize=0[mix]")
    else:
        chains.append("[voice]anull[mix]")
    chains.append(f"[mix]alimiter=limit=0.89:level=false,atrim=0:{total:.3f}[aout]")
    return inputs, ";".join(chains), total

QUALITY = {"high": 19, "balanced": 23, "small": 27}

def encoder_args(encoder, quality):
    q = str(QUALITY.get(quality, 23))
    return {
        "nvenc": ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", q, "-b:v", "0"],
        "amf": ["-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", q, "-qp_p", q],
        "qsv": ["-c:v", "h264_qsv", "-preset", "medium", "-global_quality", q],
        "cpu": ["-c:v", "libx264", "-preset", "medium", "-crf", q],
    }[encoder]

def test_encoder(encoder):
    r = run([tool("ffmpeg"), "-v", "error", "-f", "lavfi", "-i", "color=s=720x1280:d=0.2",
             *encoder_args(encoder, "balanced"), "-pix_fmt", "yuv420p", "-f", "null", "-"], timeout=60)
    lines = r.stderr.strip().splitlines()
    return r.returncode == 0, (lines[0] if lines else "")

_detected = {}

def resolve_encoder(choice):
    """Trả về (bộ nén dùng được, ghi chú)."""
    if choice not in _detected:
        order = ["nvenc", "qsv", "amf"] if choice == "auto" else [choice]
        _detected[choice] = next((e for e in order if e == "cpu" or test_encoder(e)[0]), "cpu")
    found = _detected[choice]
    note = ""
    if choice not in ("auto", "cpu") and found != choice:
        note = f"Bộ nén {choice.upper()} không chạy được, chuyển sang CPU."
    return found, note

def ffmpeg_major():
    m = re.search(r"version n?(\d+)\.", run([tool("ffmpeg"), "-version"]).stdout)
    return int(m.group(1)) if m else 99

def build_command(inputs, graph, encoder, quality, target, workdir):
    args = [tool("ffmpeg"), "-hide_banner", "-y", "-v", "error", "-nostats", "-progress", "pipe:1", *inputs]
    if len(graph) < 12000:
        args += ["-filter_complex", graph]
    else:  # tránh giới hạn độ dài dòng lệnh của Windows
        script = Path(workdir) / "graph.txt"
        script.write_text(graph, encoding="utf-8")
        args += ["-/filter_complex" if ffmpeg_major() >= 7 else "-filter_complex_script", str(script)]
    return args + ["-map", "[vout]", "-map", "[aout]", *encoder_args(encoder, quality),
                   "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", target]
