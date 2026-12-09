import os, sys, tempfile, time
from pathlib import Path

def selftest():
    """Ghép thử video mẫu. Dùng để kiểm tra bản đóng gói."""
    work = Path(tempfile.mkdtemp())
    os.environ["GHEPVIDEO_DATA"] = str(work / "data")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QImage
    from PySide6.QtWidgets import QApplication
    from app import core, jobs
    app = QApplication(sys.argv[:1])
    clips = []
    for i, (size, tone) in enumerate((("720x1280", True), ("1280x720", True), ("720x1280", False))):
        path = str(work / f"clip {i}.mp4")
        args = [core.tool("ffmpeg"), "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={size}:r=24:d=3"]
        if tone:
            args += ["-f", "lavfi", "-i", f"sine=f={300 + 200 * i}:d=3", "-af", f"volume={0.2 + i}"]
        assert core.run(args + ["-pix_fmt", "yuv420p", path]).returncode == 0
        clips.append(path)
    logo = QImage(200, 100, QImage.Format_RGB32)
    logo.fill(QColor("red"))
    logo.save(str(work / "logo.jpg"))
    (work / "music").mkdir()
    core.run([core.tool("ffmpeg"), "-v", "error", "-f", "lavfi", "-i", "sine=f=150:d=2",
              str(work / "music" / "a.wav")])
    settings = core.merged({"trim_head": 0.2, "trim_tail": 0.2, "speed": 125, "logo_on": True,
                            "logo_path": str(work / "logo.jpg"), "music_on": True,
                            "music_dir": str(work / "music"),
                            "texts": [{"text": "Giá sốc hôm nay!"}, {"text": "Bấm giỏ hàng để mua", "from_end": True},
                                      {"text": "Suốt video", "whole": True, "opacity": 60}]})
    queue = jobs.JobQueue(lambda: 2, lambda: "cpu")
    out = str(work / "out" / "Video_01.mp4")
    queue.add(clips, settings, out)
    queue.start()
    end = time.time() + 300
    while queue.active and time.time() < end:
        app.processEvents()
        time.sleep(0.05)
    job = queue.jobs[0]
    info = core.probe(out) if job["status"] == jobs.DONE else None
    print(job["status"], job["detail"], info)
    ok = info and (info["w"], info["h"]) == (720, 1280) and info["audio"] and abs(info["duration"] - 6.24) < 0.3
    return 0 if ok else 1

def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    from PySide6.QtGui import QIcon
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    from PySide6.QtWidgets import QApplication
    from app import core
    from app.ui import MainWindow, build_style, light_palette, check_icon
    app = QApplication(sys.argv)
    paths = [os.path.abspath(a) for a in sys.argv[1:] if os.path.exists(a)]
    name = "GhepVideo-" + os.environ.get("USERNAME", "user")
    socket = QLocalSocket()
    socket.connectToServer(name)
    if socket.waitForConnected(500):  # app đang mở: gửi file sang
        socket.write("\n".join(paths).encode())
        socket.waitForBytesWritten(1000)
        return
    QLocalServer.removeServer(name)
    server = QLocalServer()
    server.listen(name)
    icon = Path(getattr(sys, "_MEIPASS", core.app_dir())) / "icon.ico"
    app.setWindowIcon(QIcon(str(icon)))
    app.setStyle("Fusion")
    app.setPalette(light_palette())
    app.setStyleSheet(build_style(check_icon()))
    window = MainWindow()

    def incoming():
        client = server.nextPendingConnection()
        buffer = bytearray()
        client.readyRead.connect(lambda: buffer.extend(bytes(client.readAll())))

        def done():
            buffer.extend(bytes(client.readAll()))
            window.add_paths([p for p in buffer.decode().split("\n") if p])
            window.showNormal()
            window.activateWindow()

        client.disconnected.connect(done)

    server.newConnection.connect(incoming)
    window.show()
    window.add_paths(paths)
    window.after_show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
