"""Chẩn đoán máy, tích hợp Windows, cập nhật."""
import json, os, platform, subprocess, sys, tempfile, urllib.request
from pathlib import Path
from . import core
from .build_info import REPO, VERSION

KEY = "GhepVideo"
LABEL = "Mở bằng Ghép Video"

def powershell(script):
    return core.run(["powershell", "-NoProfile", "-Command", script], timeout=30).stdout.strip()

def diagnose():
    lines = [f"== Ghép Video {VERSION} - chẩn đoán máy ==", f"Hệ điều hành: {platform.platform()}"]
    if os.name == "nt":
        gpus = powershell("[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                          "Get-CimInstance Win32_VideoController | "
                          "ForEach-Object { $_.Name + ' (driver ' + $_.DriverVersion + ')' }")
        lines += [f"Card đồ họa: {g}" for g in gpus.splitlines()]
    lines.append(f"ffmpeg: {core.tool('ffmpeg')}")
    try:
        lines.append(core.run([core.tool("ffmpeg"), "-version"]).stdout.splitlines()[0])
        for encoder in ("nvenc", "qsv", "amf", "cpu"):
            ok, error = core.test_encoder(encoder)
            lines.append(f"   thử {encoder}: {'OK' if ok else 'không dùng được - ' + error}")
    except Exception as error:
        lines.append(f"Không chạy được ffmpeg: {error}")
    return "\n".join(lines)

def launch_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    return f'"{sys.executable}" "{core.app_dir() / "main.py"}"'

def _menu_keys():
    yield r"Software\Classes\Directory\shell" + "\\" + KEY
    for ext in sorted(core.VIDEO_EXT):
        yield rf"Software\Classes\SystemFileAssociations\{ext}\shell\{KEY}"

def add_context_menu():
    import winreg
    for key in _menu_keys():
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as handle:
            winreg.SetValueEx(handle, "", 0, winreg.REG_SZ, LABEL)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key + r"\command") as handle:
            winreg.SetValueEx(handle, "", 0, winreg.REG_SZ, launch_command() + ' "%1"')

def remove_context_menu():
    import winreg
    for key in _menu_keys():
        for sub in (key + r"\command", key):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
            except FileNotFoundError:
                pass

def desktop_shortcut():
    target = sys.executable.replace("'", "''")
    args = "" if getattr(sys, "frozen", False) else f'"{core.app_dir() / "main.py"}"'.replace("'", "''")
    powershell("$s=(New-Object -ComObject WScript.Shell).CreateShortcut("
               "[Environment]::GetFolderPath('Desktop')+'\\GhepVideo.lnk');"
               f"$s.TargetPath='{target}';$s.Arguments='{args}';$s.Save()")

def _version(text):
    return tuple(int(p) for p in text.lstrip("v").split(".") if p.isdigit())

def check_update():
    """Trả về (phiên bản, link cài đặt) nếu có bản mới, ngược lại None."""
    if not REPO:
        return None
    with urllib.request.urlopen(f"https://api.github.com/repos/{REPO}/releases/latest", timeout=10) as r:
        release = json.load(r)
    if _version(release["tag_name"]) <= _version(VERSION):
        return None
    for asset in release.get("assets", []):
        if asset["name"].endswith(".exe"):
            return release["tag_name"], asset["browser_download_url"]
    return None

def download_and_install(url):
    target = Path(tempfile.gettempdir()) / "GhepVideo-Setup.exe"
    urllib.request.urlretrieve(url, target)
    subprocess.Popen([str(target), "/SILENT"])
