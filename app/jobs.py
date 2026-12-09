"""Hàng đợi xuất video."""
import os, subprocess, tempfile, threading, uuid
from pathlib import Path
from PySide6.QtCore import QObject, Signal
from . import core, render

WAIT, RUN, DONE, FAIL, CANCEL = "Chờ", "Đang chạy", "Xong", "Lỗi", "Đã hủy"

class Stopped(Exception):
    pass

class JobQueue(QObject):
    changed = Signal(str)      # id việc
    reloaded = Signal()
    log = Signal(str)
    finished = Signal(int, int)  # số xong, số lỗi
    _ended = Signal(str)

    def __init__(self, get_parallel, get_encoder):
        super().__init__()
        self.get_parallel, self.get_encoder = get_parallel, get_encoder
        self.jobs = core.load_json("jobs.json", [])
        for job in self.jobs:
            if job["status"] == RUN:
                job.update(status=WAIT, progress=0)
        self.active, self.procs, self.stop = set(), {}, set()
        self.running, self.batch = False, set()
        self._ended.connect(self._on_ended)

    def save(self):
        core.save_json("jobs.json", self.jobs)

    def get(self, job_id):
        return next((j for j in self.jobs if j["id"] == job_id), None)

    def add(self, clips, settings, output):
        self.jobs.append({"id": uuid.uuid4().hex, "name": Path(output).stem, "clips": clips,
                          "settings": settings, "output": output, "status": WAIT,
                          "progress": 0, "detail": f"{len(clips)} clip"})

    def pending_outputs(self):
        return [j["output"] for j in self.jobs if j["status"] != DONE]

    def start(self):
        self.running = True
        self.save()
        self.reloaded.emit()
        self._fill()

    def _fill(self):
        if not self.running:
            return
        for job in self.jobs:
            if len(self.active) >= self.get_parallel():
                break
            if job["status"] == WAIT and job["id"] not in self.active:
                job.update(status=RUN, progress=0, detail="Đang xử lý...")
                self.active.add(job["id"])
                self.batch.add(job["id"])
                self.stop.discard(job["id"])
                self.changed.emit(job["id"])
                threading.Thread(target=self._work, args=(job, self.get_encoder()), daemon=True).start()
        if not self.active:
            self.running = False
            done = sum(self.get(i) is not None and self.get(i)["status"] == DONE for i in self.batch)
            fail = sum(self.get(i) is not None and self.get(i)["status"] == FAIL for i in self.batch)
            self.batch.clear()
            if done or fail:
                self.finished.emit(done, fail)

    def _check(self, job):
        if job["id"] in self.stop:
            raise Stopped()

    def _work(self, job, choice):
        part = str(Path(job["output"]).with_suffix("")) + f".{job['id'][:6]}.part.mp4"
        try:
            self._export(job, choice, part)
            os.replace(part, job["output"])
            job.update(status=DONE, progress=100,
                       detail=f"Xong -> {Path(job['output']).name} ({len(job['clips'])} clip)")
        except Stopped:
            pass
        except Exception as error:
            if job["id"] not in self.stop:
                job.update(status=FAIL, detail=str(error))
                self.log.emit(f"{job['name']}: {error}")
        finally:
            try:
                os.remove(part)
            except OSError:
                pass
            self._ended.emit(job["id"])

    def _export(self, job, choice, part):
        settings = core.merged(job["settings"])
        clips = [core.probe(p) for p in job["clips"]]
        gains = []
        for clip in clips:
            self._check(job)
            use = settings["normalize"] and clip["audio"] and not settings["mute"]
            gains.append(core.loudness_gain(clip, settings) if use else 0.0)
        Path(job["output"]).parent.mkdir(parents=True, exist_ok=True)
        music = core.pick_music(settings) if settings["music_on"] else None
        encoder, note = core.resolve_encoder(choice)
        if note:
            self.log.emit(note)
        with tempfile.TemporaryDirectory(prefix="ghepvideo_") as work:
            W, H = core.output_size(settings, clips[0])
            total = sum(core.clip_length(c, settings) for c in clips) * 100 / settings["speed"]
            overlays = render.build_overlays(settings, W, H, total, work)
            inputs, graph, total = core.build_graph(clips, settings, gains, overlays, music)
            while True:
                command = core.build_command(inputs, graph, encoder, settings["quality"], part, work)
                code, error = self._ffmpeg(job, command, total, work)
                if code == 0:
                    return
                if encoder == "cpu":
                    raise RuntimeError(error[-400:] or "FFmpeg bị lỗi.")
                self.log.emit(f"{job['name']}: {encoder.upper()} lỗi, thử lại bằng CPU.")
                encoder = "cpu"

    def _ffmpeg(self, job, command, total, work):
        errors = Path(work) / "errors.txt"
        with open(errors, "wb") as err:
            self._check(job)
            proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=err, text=True,
                                    creationflags=core.NOWINDOW)
            self.procs[job["id"]] = proc
            if job["id"] in self.stop:
                proc.kill()
            last = -1
            for line in proc.stdout:
                if line.startswith("out_time_us="):
                    value = line.split("=")[1].strip()
                    if value.isdigit():
                        percent = min(99, int(int(value) / 1e4 / total))
                        if percent != last:
                            last = job["progress"] = percent
                            self.changed.emit(job["id"])
            proc.wait()
            self.procs.pop(job["id"], None)
        self._check(job)
        return proc.returncode, errors.read_text(encoding="utf-8", errors="replace").strip()

    def _on_ended(self, job_id):
        self.active.discard(job_id)
        job = self.get(job_id)
        if job and job["status"] == RUN:  # bị dừng giữa chừng
            job.update(status=WAIT, progress=0, detail="Tạm dừng, sẽ làm lại từ đầu")
        self.save()
        self.changed.emit(job_id)
        self._fill()

    def _kill(self):
        self.running = False
        self.stop.update(self.active)
        for proc in list(self.procs.values()):
            proc.kill()

    def pause(self):
        self._kill()

    def shutdown(self):
        """Dừng hẳn khi đóng app và dọn file dở."""
        procs = list(self.procs.values())
        self._kill()
        for proc in procs:
            proc.wait(timeout=5)
        for job in self.jobs:
            if job["id"] in self.active:
                out = Path(job["output"])
                for part in out.parent.glob(f"*.{job['id'][:6]}.part.mp4"):
                    part.unlink(missing_ok=True)

    def cancel_all(self):
        self._kill()
        self.batch.clear()
        for job in self.jobs:
            if job["status"] in (WAIT, RUN):
                job.update(status=CANCEL, progress=0, detail="Đã hủy")
        self.save()
        self.reloaded.emit()

    def retry_failed(self):
        for job in self.jobs:
            if job["status"] in (FAIL, CANCEL) and job["id"] not in self.active:
                job.update(status=WAIT, progress=0, detail="Chờ chạy lại")
        self.start()

    def clear_done(self):
        self.jobs = [j for j in self.jobs if j["status"] != DONE]
        self.save()
        self.reloaded.emit()
