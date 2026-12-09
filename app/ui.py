"""Giao diện chính."""
import copy, os, subprocess, sys, threading, time
from pathlib import Path
from PySide6.QtCore import QObject, QPointF, QRectF, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QImage, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import *
from . import core, jobs, render, system
from .build_info import VERSION

ACCENT = "#2563eb"

def build_style(check):
    return """
* { font-family: 'Segoe UI'; font-size: 13px; color: #111111; }
QMainWindow, QDialog, QStackedWidget, QScrollArea, QScrollArea > QWidget > QWidget { background: #ffffff; }
QToolTip { background: #ffffff; color: #111111; border: 1px solid #c9ced6; }
#side { background: #f6f7f9; border-right: 1px solid #e3e6eb; }
#brand { font-size: 20px; font-weight: bold; color: #111111; padding: 16px 10px; }
#title { font-size: 24px; font-weight: bold; color: #111111; }
#hint { color: #5b6270; }
#side QPushButton { text-align: left; padding: 11px 14px; border: none; border-radius: 0; background: transparent; }
#side QPushButton:hover { background: #eceef2; }
#side QPushButton:checked { background: #e3ecff; color: #1d4ed8; font-weight: bold; border-left: 3px solid ACCENT; }
QPushButton { background: #ffffff; border: 1px solid #c9ced6; border-radius: 6px; padding: 7px 14px; }
QPushButton:hover { background: #f1f4f9; border-color: ACCENT; }
QPushButton:disabled { color: #9aa1ad; background: #f6f7f9; }
QPushButton#primary { background: ACCENT; border-color: ACCENT; color: #ffffff; font-weight: bold; padding: 10px 26px; }
QPushButton#primary:hover { background: #1d4ed8; }
QPushButton#danger { color: #b91c1c; }
QGroupBox { background: #ffffff; border: 1px solid #dfe3e9; border-radius: 8px; margin-top: 16px; padding: 14px 10px 10px 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; top: 0px; font-weight: bold; padding: 0 4px; background: #ffffff; }
QLineEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {
  background: #ffffff; border: 1px solid #c9ced6; border-radius: 6px; padding: 4px 6px; min-height: 22px; }
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus { border-color: ACCENT; }
QComboBox QAbstractItemView { background: #ffffff; selection-background-color: #dbe7ff; selection-color: #111111; }
QTableWidget { background: #ffffff; border: 1px solid #dfe3e9; border-radius: 6px; alternate-background-color: #f8f9fb;
  selection-background-color: #e3ecff; selection-color: #111111; gridline-color: #eef0f3; outline: 0; }
QTableWidget::item { padding: 2px 6px; }
QHeaderView::section { background: #f6f7f9; border: none; border-bottom: 1px solid #dfe3e9; padding: 8px 6px; font-weight: bold; color: #374151; }
QProgressBar { background: #e8ebf0; border: none; border-radius: 4px; text-align: center; min-height: 16px; max-height: 16px; color: #111111; }
QProgressBar::chunk { background: #93b4f8; border-radius: 4px; }
QSlider::groove:horizontal { height: 4px; background: #d5dae2; border-radius: 2px; }
QSlider::sub-page:horizontal { background: ACCENT; border-radius: 2px; }
QSlider::handle:horizontal { background: #ffffff; border: 2px solid ACCENT; width: 12px; height: 12px; margin: -6px 0; border-radius: 8px; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator, QTableWidget::indicator { width: 16px; height: 16px; border: 1px solid #9aa1ad; border-radius: 4px; background: #ffffff; }
QCheckBox::indicator:checked, QTableWidget::indicator:checked { background: ACCENT; border-color: ACCENT; image: url(CHECK); }
QTabBar::tab { background: #f6f7f9; padding: 9px 20px; border: 1px solid #dfe3e9; border-bottom: none; border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 2px; }
QTabBar::tab:selected { background: #ffffff; color: #1d4ed8; font-weight: bold; }
QTabWidget::pane { border: none; border-top: 1px solid #dfe3e9; }
QScrollBar:vertical { width: 10px; background: transparent; }
QScrollBar::handle:vertical { background: #c9ced6; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QSplitter::handle { background: #eef0f3; }
""".replace("ACCENT", ACCENT).replace("CHECK", check)

def check_icon():
    path = core.data_dir() / "check.png"
    image = QImage(32, 32, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor("white"), 4.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.drawPolyline([QPointF(8, 17), QPointF(14, 23), QPointF(24, 10)])
    painter.end()
    image.save(str(path))
    return path.as_posix()

def light_palette():
    palette = QPalette()
    for role, color in ((QPalette.Window, "#ffffff"), (QPalette.Base, "#ffffff"),
                        (QPalette.AlternateBase, "#f8f9fb"), (QPalette.Button, "#ffffff"),
                        (QPalette.Text, "#111111"), (QPalette.WindowText, "#111111"),
                        (QPalette.ButtonText, "#111111"), (QPalette.Highlight, "#dbe7ff"),
                        (QPalette.HighlightedText, "#111111"), (QPalette.ToolTipBase, "#ffffff"),
                        (QPalette.ToolTipText, "#111111"), (QPalette.PlaceholderText, "#8a919d")):
        palette.setColor(role, QColor(color))
    return palette

def button(text, slot, primary=False):
    widget = QPushButton(text)
    if primary:
        widget.setObjectName("primary")
    widget.clicked.connect(lambda *_: slot())
    return widget

def row(*widgets):
    layout = QHBoxLayout()
    for w in widgets:
        if w is None:
            layout.addStretch()
        else:
            layout.addWidget(w)
    return layout

def open_folder(path):
    if path and Path(path).is_dir():
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

class Slider(QWidget):
    changed = Signal()

    def __init__(self, low, high, suffix="%", scale=1):
        super().__init__()
        self.slider, self.label, self.suffix = QSlider(Qt.Horizontal), QLabel(), suffix
        self.slider.setRange(low, high)
        self.label.setMinimumWidth(70)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.slider)
        layout.addWidget(self.label)
        self.slider.valueChanged.connect(self._update)
        self._update()

    def _update(self):
        self.label.setText(f"{self.slider.value()}{self.suffix}")
        self.changed.emit()

    def value(self):
        return self.slider.value()

    def setValue(self, value):
        self.slider.setValue(int(value))
        self._update()

class Combo(QComboBox):
    def __init__(self, items):
        super().__init__()
        for value, label in items:
            self.addItem(label, value)

    def value(self):
        return self.currentData()

    def setValue(self, value):
        self.setCurrentIndex(max(0, self.findData(value)))

def spin(low, high, step=0.1, suffix=" giây"):
    widget = QDoubleSpinBox()
    widget.setRange(low, high)
    widget.setSingleStep(step)
    widget.setSuffix(suffix)
    return widget

class PathPicker(QWidget):
    changed = Signal()

    def __init__(self, mode, caption):
        super().__init__()
        self.mode, self.caption, self.edit = mode, caption, QLineEdit()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.edit)
        layout.addWidget(button("Chọn...", self.pick))
        self.edit.textChanged.connect(lambda *_: self.changed.emit())

    def pick(self):
        if self.mode == "dir":
            path = QFileDialog.getExistingDirectory(self, self.caption, self.value())
        else:
            path = QFileDialog.getOpenFileName(
                self, self.caption, self.value(),
                "Ảnh (*.png *.jpg *.jpeg *.webp *.bmp *.gif *.tif *.tiff *.ico *.svg);;Tất cả (*)")[0]
        if path:
            self.edit.setText(os.path.normpath(path))

    def value(self):
        return self.edit.text().strip()

    def setValue(self, value):
        self.edit.setText(value)

class TextCard(QGroupBox):
    changed = Signal()
    removed = Signal(object)

    def __init__(self, data):
        super().__init__()
        self.x, self.y = data["x"], data["y"]
        self.on = QCheckBox("Bật")
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText("Nhập chữ hiển thị (xuống dòng được)...")
        self.text.setFixedHeight(60)
        self.size, self.opacity = Slider(3, 15), Slider(10, 100)
        self.color, self.color_button = "#ffffff", QPushButton()
        self.color_button.setFixedSize(64, 26)
        self.color_button.clicked.connect(self.pick_color)
        self.start, self.duration = spin(0, 3600), spin(0.2, 3600)
        self.whole = QCheckBox("Hiện suốt video (từ đầu đến cuối)")
        self.from_end = QCheckBox("Hiện ở cuối video")
        form = QFormLayout(self)
        form.setLabelAlignment(Qt.AlignLeft)
        head = QHBoxLayout()
        head.addWidget(self.on)
        head.addStretch()
        head.addWidget(button("Xóa chữ này", lambda: self.removed.emit(self)))
        form.addRow(head)
        form.addRow("Nội dung", self.text)
        form.addRow("Cỡ chữ", self.size)
        form.addRow("Độ đậm", self.opacity)
        form.addRow("Màu chữ", self.color_button)
        form.addRow("", self.whole)
        form.addRow("", self.from_end)
        form.addRow("Hiện từ giây", self.start)
        form.addRow("Hiện trong", self.duration)
        hint = QLabel("Vị trí: sang tab “Xem trước” rồi kéo chữ đến chỗ muốn đặt.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        form.addRow(hint)
        self.whole.toggled.connect(self.sync)
        self.from_end.toggled.connect(self.sync)
        for signal in (self.on.toggled, self.text.textChanged, self.size.changed, self.opacity.changed,
                       self.whole.toggled, self.from_end.toggled, self.start.valueChanged,
                       self.duration.valueChanged):
            signal.connect(lambda *_: self.changed.emit())
        self.setValue(data)

    def sync(self):
        self.from_end.setEnabled(not self.whole.isChecked())
        self.start.setEnabled(not (self.whole.isChecked() or self.from_end.isChecked()))
        self.duration.setEnabled(not self.whole.isChecked())

    def pick_color(self):
        color = QColorDialog.getColor(QColor(self.color), self, "Màu chữ")
        if color.isValid():
            self.set_color(color.name())
            self.changed.emit()

    def set_color(self, value):
        self.color = value
        self.color_button.setStyleSheet(f"background:{value}; border:1px solid #9aa1ad;")

    def value(self):
        return {"on": self.on.isChecked(), "text": self.text.toPlainText(), "size": self.size.value(),
                "color": self.color, "opacity": self.opacity.value(), "x": self.x, "y": self.y,
                "start": self.start.value(), "duration": self.duration.value(),
                "whole": self.whole.isChecked(), "from_end": self.from_end.isChecked()}

    def setValue(self, v):
        self.x, self.y = v["x"], v["y"]
        self.on.setChecked(v["on"])
        self.text.setPlainText(v["text"])
        self.size.setValue(v["size"])
        self.opacity.setValue(v["opacity"])
        self.set_color(v["color"])
        self.start.setValue(v["start"])
        self.duration.setValue(v["duration"])
        self.whole.setChecked(v["whole"])
        self.from_end.setChecked(v["from_end"])
        self.sync()

class TextList(QWidget):
    """Danh sách chữ: mỗi nội dung một thẻ riêng, bấm + để thêm."""
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.cards = []
        self.holder = QVBoxLayout()
        self.holder.setContentsMargins(0, 0, 0, 0)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self.holder)
        layout.addWidget(button("+  Thêm nội dung chữ", lambda: self.add(core.new_text(len(self.cards)))))

    def add(self, data):
        card = TextCard(data)
        card.changed.connect(self.changed)
        card.removed.connect(self.remove)
        self.cards.append(card)
        self.holder.addWidget(card)
        self.renumber()
        self.changed.emit()

    def remove(self, card):
        self.cards.remove(card)
        card.setParent(None)
        card.deleteLater()
        self.renumber()
        self.changed.emit()

    def renumber(self):
        for n, card in enumerate(self.cards, 1):
            card.setTitle(f"Chữ {n}")

    def value(self):
        return [c.value() for c in self.cards]

    def setValue(self, items):
        for card in self.cards:
            card.setParent(None)
            card.deleteLater()
        self.cards = []
        for n, item in enumerate(items):
            self.add({**core.new_text(n), **item})

class Preview(QWidget):
    """Khung 9:16: kéo thả logo và chữ để đặt vị trí."""
    moved = Signal(str, float, float)

    def __init__(self, get_settings):
        super().__init__()
        self.get_settings, self.frame, self.rects, self.drag = get_settings, None, {}, None
        self.logo_cache = (None, None)
        self.setMinimumSize(270, 480)

    def area(self):
        h = min(self.height(), self.width() * 16 / 9)
        w = h * 9 / 16
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def paintEvent(self, _):
        settings, a = self.get_settings(), self.area()
        painter = QPainter(self)
        painter.fillRect(a, QColor("#1a1c22"))
        painter.translate(a.topLeft())
        W, H = a.width(), a.height()
        if self.frame:
            size = self.frame.size().scaled(int(W), int(H), Qt.KeepAspectRatio)
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.drawImage(QRectF((W - size.width()) / 2, (H - size.height()) / 2,
                                     size.width(), size.height()), self.frame)
        self.rects = {}
        if settings["logo_on"] and settings["logo_path"]:
            if self.logo_cache[0] != settings["logo_path"]:
                try:
                    self.logo_cache = (settings["logo_path"], render.load_image(settings["logo_path"]))
                except RuntimeError:
                    self.logo_cache = (settings["logo_path"], None)
            if self.logo_cache[1]:
                self.rects["logo"] = render.draw_logo(painter, settings, W, H, self.logo_cache[1])
        for n, item in enumerate(settings["texts"]):
            if item["on"] and item["text"].strip():
                self.rects[f"text{n}"] = render.draw_text(painter, item, W, H)
        # vùng dễ bị nút TikTok/Reels che
        shade = QColor(255, 60, 60, 38)
        painter.fillRect(QRectF(0, 0, W, H * 0.08), shade)
        painter.fillRect(QRectF(0, H * 0.78, W, H * 0.22), shade)
        painter.fillRect(QRectF(W * 0.85, H * 0.40, W * 0.15, H * 0.38), shade)
        painter.setPen(QPen(QColor("#e2bd68"), 1, Qt.DashLine))
        for rect in self.rects.values():
            painter.drawRect(rect)

    def mousePressEvent(self, event):
        point = event.position() - self.area().topLeft()
        for key, rect in reversed(list(self.rects.items())):
            if rect.contains(point):
                self.drag = (key, point - rect.center())
                return

    def mouseMoveEvent(self, event):
        if self.drag:
            a = self.area()
            p = event.position() - a.topLeft() - self.drag[1]
            self.moved.emit(self.drag[0], min(1, max(0, p.x() / a.width())),
                            min(1, max(0, p.y() / a.height())))

    def mouseReleaseEvent(self, _):
        self.drag = None

class Bridge(QObject):
    probed = Signal(object, object, object)  # đường dẫn, thông tin, ảnh nhỏ
    report = Signal(str)
    update = Signal(object)
    failed = Signal(str)

def thumbnail(path, height):
    r = subprocess.run([core.tool("ffmpeg"), "-v", "error", "-i", path, "-frames:v", "1", "-vf",
                        f"scale=-2:{height}", "-f", "image2pipe", "-vcodec", "png", "-"],
                       capture_output=True, timeout=60, creationflags=core.NOWINDOW)
    return QImage.fromData(r.stdout)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Ghép Video {VERSION}")
        self.resize(1360, 820)
        self.setAcceptDrops(True)
        self.state = core.load_json("state.json", {})
        self.presets = core.load_json("presets.json", {})
        self.clips, self.known, self.loading = [], set(), False
        self.bridge = Bridge()
        self.bridge.probed.connect(self.on_probed)
        self.queue = jobs.JobQueue(lambda: self.parallel.value(), lambda: self.encoder.value())

        side = QWidget(objectName="side")
        side.setFixedWidth(180)
        menu = QVBoxLayout(side)
        menu.addWidget(QLabel("Ghép Video", objectName="brand"))
        self.pages = QStackedWidget()
        self.nav = QButtonGroup(self)
        for i, (name, page) in enumerate((("Ghép video", self.merge_page()),
                                           ("Hàng đợi", self.queue_page()),
                                           ("Cài đặt", self.settings_page()))):
            self.pages.addWidget(page)
            item = button(name, lambda i=i: self.show_page(i))
            item.setCheckable(True)
            self.nav.addButton(item, i)
            menu.addWidget(item)
        menu.addStretch()
        menu.addWidget(QLabel(f"Phiên bản {VERSION}"))
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(side)
        layout.addWidget(self.pages)
        self.setCentralWidget(central)

        self.tray = QSystemTrayIcon(self.windowIcon() if not self.windowIcon().isNull()
                                    else QApplication.windowIcon(), self)
        self.queue.changed.connect(self.update_job)
        self.queue.reloaded.connect(self.reload_jobs)
        self.queue.log.connect(self.add_log)
        self.queue.finished.connect(self.on_finished)

        self.apply(self.state.get("settings"))
        self.refresh_presets(self.state.get("preset", ""))
        self.reload_jobs()
        self.show_page(0)

    # ---------- trang ghép video ----------
    def merge_page(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        self.preset_box = QComboBox()
        self.preset_box.setMinimumWidth(240)
        self.preset_box.activated.connect(self.load_preset)
        outer.addLayout(row(QLabel("Ghép video", objectName="title"), None, QLabel("Preset"),
                            self.preset_box, button("Lưu preset", self.save_preset),
                            button("Xóa preset", self.delete_preset)))
        split = QSplitter()
        outer.addWidget(split, 1)

        left = QWidget()
        column = QVBoxLayout(left)
        column.setContentsMargins(0, 0, 0, 0)
        column.addLayout(row(button("Thêm thư mục", self.pick_folder), button("Thêm video", self.pick_files),
                             None, button("Chọn / bỏ chọn hết", self.toggle_all),
                             button("▲", lambda: self.move_clip(-1)), button("▼", lambda: self.move_clip(1)),
                             button("Xóa khỏi danh sách", self.remove_clips)))
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Video", "Thông tin", "Nhóm / kết quả"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setColumnWidth(1, 250)
        self.table.setColumnWidth(2, 190)
        self.table.setIconSize(QSize(32, 52))
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setColumnWidth(0, 200)
        self.table.verticalHeader().setDefaultSectionSize(56)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.itemChanged.connect(self.on_check)
        self.table.itemSelectionChanged.connect(self.update_frame)
        column.addWidget(self.table, 1)
        self.output = PathPicker("dir", "Thư mục xuất")
        self.output.setValue(self.state.get("output", ""))
        out_row = row(QLabel("Thư mục xuất"), self.output,
                      button("Mở", lambda: open_folder(self.output.value())))
        column.addLayout(out_row)
        self.parallel = QSpinBox()
        self.parallel.setRange(1, 8)
        self.parallel.setValue(self.state.get("parallel", 4))
        self.summary = QLabel()
        column.addLayout(row(QLabel("Chạy song song"), self.parallel, None, self.summary,
                             button("Ghép && xuất", self.export, primary=True)))
        split.addWidget(left)

        tabs = QTabWidget()
        tabs.addTab(self.options_panel(), "Tùy chỉnh")
        self.preview = Preview(self.collect)
        self.preview.moved.connect(self.move_overlay)
        holder = QWidget()
        box = QVBoxLayout(holder)
        hint = QLabel("Kéo logo / chữ để đặt vị trí. Vùng đỏ nhạt dễ bị nút TikTok/Reels che. "
                      "Bấm vào một video bên trái để đổi ảnh nền.")
        hint.setWordWrap(True)
        box.addWidget(hint)
        box.addWidget(self.preview, 1)
        tabs.addTab(holder, "Xem trước")
        split.addWidget(tabs)
        split.setSizes([700, 460])
        return page

    def options_panel(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        column = QVBoxLayout(body)

        def group(title):
            box = QGroupBox(title)
            form = QFormLayout(box)
            column.addWidget(box)
            return form

        w = self.w = {}
        form = group("Chia nhóm")
        w["group_size"] = QSpinBox(minimum=1, maximum=100, suffix=" clip / video")
        w["prefix"] = QLineEdit()
        w["leftover"] = Combo([("keep", "Vẫn ghép thành 1 video"), ("skip", "Bỏ qua")])
        form.addRow("Mỗi video dài", w["group_size"])
        form.addRow("Tên file", w["prefix"])
        form.addRow("Clip còn dư", w["leftover"])
        w["trim_head"], w["trim_tail"] = spin(0, 30), spin(0, 30)
        form.addRow("Cắt đầu mỗi clip", w["trim_head"])
        form.addRow("Cắt đuôi mỗi clip", w["trim_tail"])

        form = group("Xuất file (khung 9:16)")
        w["resolution"] = Combo([("source", "Theo nguồn"), ("720", "720p (720×1280)"),
                                 ("1080", "1080p (1080×1920)"), ("1440", "2K (1440×2560)")])
        w["fps"] = Combo([("source", "Theo nguồn"), ("24", "24"), ("30", "30"), ("60", "60")])
        w["conflict"] = Combo([("rename", "Tự thêm số cho khỏi trùng"), ("ask", "Cảnh báo trước khi xuất")])
        form.addRow("Độ phân giải", w["resolution"])
        form.addRow("Khung hình/giây", w["fps"])
        form.addRow("Trùng tên file", w["conflict"])

        form = group("Âm thanh và tốc độ")
        w["mute"] = QCheckBox("Tắt tiếng gốc của video")
        w["normalize"] = QCheckBox("Đưa các clip về cùng độ to")
        w["lufs"] = Slider(-23, -9, " LUFS")
        w["volume"] = Slider(0, 200)
        w["speed"] = Slider(80, 200)
        form.addRow(w["mute"])
        form.addRow(w["normalize"])
        form.addRow("Mức mục tiêu", w["lufs"])
        form.addRow("Âm lượng", w["volume"])
        form.addRow("Tốc độ", w["speed"])
        form.addRow("", button("Âm thanh mặc định cho TikTok", self.tiktok_audio))

        form = group("Nhạc nền")
        w["music_on"] = QCheckBox("Bật (mỗi video lấy ngẫu nhiên 1 bài)")
        w["music_dir"] = PathPicker("dir", "Thư mục nhạc")
        w["music_volume"] = Slider(0, 100)
        w["music_loop"] = QCheckBox("Lặp lại nếu nhạc ngắn hơn video")
        w["music_duck"] = QCheckBox("Tự nhỏ lại khi có tiếng nói")
        form.addRow(w["music_on"])
        form.addRow("Thư mục nhạc", w["music_dir"])
        form.addRow("Âm lượng nhạc", w["music_volume"])
        form.addRow(w["music_loop"])
        form.addRow(w["music_duck"])
        form.addRow(QLabel("Gợi ý: 25% là vừa nghe, không lấn át tiếng nói."))

        form = group("Logo / watermark")
        w["logo_on"] = QCheckBox("Bật")
        w["logo_path"] = PathPicker("file", "Chọn ảnh logo")
        w["logo_size"] = Slider(5, 100)
        w["logo_opacity"] = Slider(10, 100)
        self.logo_pos = (0.8, 0.1)
        form.addRow(w["logo_on"])
        form.addRow("Ảnh logo", w["logo_path"])
        form.addRow("Cỡ logo", w["logo_size"])
        form.addRow("Độ đậm", w["logo_opacity"])
        form.addRow(QLabel("Vị trí: kéo logo trong tab “Xem trước”."))

        form = group("Chữ trên video")
        w["texts"] = TextList()
        form.addRow(w["texts"])
        column.addStretch()
        scroll.setWidget(body)

        for key, widget in w.items():
            for name in ("changed", "valueChanged", "toggled", "textChanged", "currentIndexChanged"):
                if hasattr(widget, name):
                    getattr(widget, name).connect(lambda *_: self.on_option())
                    break
            # tránh cuộn chuột làm đổi số ngoài ý muốn
            if isinstance(widget, (QSpinBox, QDoubleSpinBox, QComboBox)):
                widget.setFocusPolicy(Qt.StrongFocus)
                widget.wheelEvent = lambda event: event.ignore()
        return scroll

    def tiktok_audio(self):
        for key in ("mute", "normalize", "lufs", "volume"):
            self.set_widget(key, core.DEFAULTS[key])

    def set_widget(self, key, value):
        widget = self.w[key]
        if isinstance(widget, QCheckBox):
            widget.setChecked(value)
        elif isinstance(widget, QLineEdit):
            widget.setText(value)
        else:
            widget.setValue(value)

    def collect(self):
        values = {}
        for key, widget in self.w.items():
            if isinstance(widget, QCheckBox):
                values[key] = widget.isChecked()
            elif isinstance(widget, QLineEdit):
                values[key] = widget.text()
            else:
                values[key] = widget.value()
        values["logo_x"], values["logo_y"] = self.logo_pos
        return core.merged(values)

    def apply(self, settings):
        settings = core.merged(settings)
        self.loading = True
        self.logo_pos = (settings["logo_x"], settings["logo_y"])
        for key in self.w:
            self.set_widget(key, settings[key])
        self.loading = False
        self.on_option()

    def on_option(self):
        if not self.loading and hasattr(self, "preview"):
            self.regroup()
            self.preview.update()

    def move_overlay(self, key, x, y):
        if key == "logo":
            self.logo_pos = (x, y)
        else:
            card = self.w["texts"].cards[int(key[4:])]
            card.x, card.y = x, y
        self.preview.update()

    # ---------- preset ----------
    def refresh_presets(self, current=""):
        self.preset_box.clear()
        self.preset_box.addItem("(chưa chọn preset)")
        self.preset_box.addItems(sorted(self.presets))
        self.preset_box.setCurrentIndex(max(0, self.preset_box.findText(current)))

    def load_preset(self, index):
        if index > 0:
            self.apply(self.presets[self.preset_box.currentText()])
            self.add_log(f"Đã áp dụng preset: {self.preset_box.currentText()}")

    def save_preset(self):
        current = self.preset_box.currentText() if self.preset_box.currentIndex() > 0 else ""
        name, ok = QInputDialog.getText(self, "Lưu preset", "Tên preset:", text=current)
        name = name.strip()
        if not ok or not name:
            return
        if name in self.presets and name != current and QMessageBox.question(
                self, "Lưu preset", f"Preset “{name}” đã có. Ghi đè?") != QMessageBox.Yes:
            return
        self.presets[name] = self.collect()
        core.save_json("presets.json", self.presets)
        self.refresh_presets(name)

    def delete_preset(self):
        name = self.preset_box.currentText()
        if self.preset_box.currentIndex() > 0 and QMessageBox.question(
                self, "Xóa preset", f"Xóa preset “{name}”?") == QMessageBox.Yes:
            del self.presets[name]
            core.save_json("presets.json", self.presets)
            self.refresh_presets()

    # ---------- danh sách video ----------
    def pick_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Thêm thư mục video")
        if path:
            self.add_paths([path])

    def pick_files(self):
        pattern = " ".join("*" + e for e in sorted(core.VIDEO_EXT))
        self.add_paths(QFileDialog.getOpenFileNames(self, "Thêm video", "", f"Video ({pattern})")[0])

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.add_paths([u.toLocalFile() for u in event.mimeData().urls()])

    def add_paths(self, paths):
        files = []
        for path in map(Path, paths):
            if path.is_dir():
                files += sorted((p for p in path.iterdir() if p.is_file()), key=core.natural_key)
                if not self.output.value():
                    self.output.setValue(str(path / "_output"))
            else:
                files.append(path)
        new = []
        for p in files:
            full = os.path.abspath(p)
            if p.suffix.lower() in core.VIDEO_EXT and full not in self.known and ".part." not in p.name:
                self.known.add(full)
                new.append(full)
                self.clips.append({"path": full, "info": None, "icon": None, "frame": None,
                                   "checked": True, "error": ""})
        if new:
            if not self.output.value():
                self.output.setValue(str(Path(new[0]).parent / "_output"))
            self.rebuild_table()
            threading.Thread(target=self.probe_worker, args=(new,), daemon=True).start()

    def probe_worker(self, paths):
        for path in paths:
            try:
                info = core.probe(path)
                self.bridge.probed.emit(path, info, thumbnail(path, 480))
            except Exception as error:
                self.bridge.probed.emit(path, str(error), None)

    def on_probed(self, path, info, image):
        for clip in self.clips:
            if clip["path"] == path:
                if isinstance(info, str):
                    clip.update(error=info, checked=False)
                else:
                    clip.update(info=info, frame=image)
                    if image and not image.isNull():
                        clip["icon"] = QIcon(QPixmap.fromImage(image.scaledToHeight(104, Qt.SmoothTransformation)))
        self.rebuild_table()
        self.update_frame()

    def rebuild_table(self):
        selected = {i.row() for i in self.table.selectionModel().selectedRows()}
        scroll = self.table.verticalScrollBar().value()
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.clips))
        for r, clip in enumerate(self.clips):
            name = QTableWidgetItem(f"{r + 1}.  {Path(clip['path']).name}")
            name.setFlags(name.flags() | Qt.ItemIsUserCheckable)
            name.setCheckState(Qt.Checked if clip["checked"] else Qt.Unchecked)
            name.setToolTip(clip["path"])
            if clip["icon"]:
                name.setIcon(clip["icon"])
            i = clip["info"]
            text = clip["error"] or ("Đang đọc..." if not i else
                    f"{i['w']}×{i['h']} · {i['duration']:.1f}s · {i['fps']:.0f}fps · "
                    f"{'có tiếng' if i['audio'] else 'không tiếng'}")
            self.table.setItem(r, 0, name)
            self.table.setItem(r, 1, QTableWidgetItem(text))
            self.table.setItem(r, 2, QTableWidgetItem(""))
        for r in selected:
            if r < len(self.clips):
                for c in range(3):
                    self.table.item(r, c).setSelected(True)
        self.table.blockSignals(False)
        self.table.verticalScrollBar().setValue(scroll)
        self.regroup()

    def checked_clips(self):
        return [c for c in self.clips if c["checked"] and not c["error"]]

    def regroup(self):
        settings, chosen = self.collect(), self.checked_clips()
        size = settings["group_size"]
        groups = core.make_groups(chosen, size, settings["leftover"])
        labels = {}
        for n, group in enumerate(groups, 1):
            short = f"  ⚠ chỉ {len(group)}/{size}" if len(group) < size else ""
            for clip in group:
                labels[clip["path"]] = f"{settings['prefix']}{n:02d}{short}"
        self.table.blockSignals(True)
        for r, clip in enumerate(self.clips):
            if self.table.item(r, 2):
                text = labels.get(clip["path"], "⚠ bị bỏ (dư)" if clip in chosen else "—")
                item = self.table.item(r, 2)
                item.setText(text)
                item.setForeground(QColor("#c2410c" if "⚠" in text else "#111111"))
        self.table.blockSignals(False)
        total = sum(c["info"]["duration"] for c in chosen if c["info"])
        self.summary.setText(f"{len(chosen)}/{len(self.clips)} video · {int(total // 60)}:{int(total % 60):02d}"
                             f" · {len(groups)} video dài   ")

    def on_check(self, item):
        if item.column() == 0:
            self.clips[item.row()]["checked"] = item.checkState() == Qt.Checked
            self.regroup()

    def toggle_all(self):
        target = not all(c["checked"] for c in self.clips)
        for clip in self.clips:
            clip["checked"] = target
        self.rebuild_table()

    def remove_clips(self):
        rows = {i.row() for i in self.table.selectionModel().selectedRows()}
        if not rows:
            QMessageBox.information(self, "Xóa khỏi danh sách", "Bấm chọn dòng cần xóa trước.")
            return
        for r in rows:
            self.known.discard(self.clips[r]["path"])
        self.clips = [c for r, c in enumerate(self.clips) if r not in rows]
        self.table.clearSelection()
        self.rebuild_table()

    def move_clip(self, step):
        rows = self.table.selectionModel().selectedRows()
        if len(rows) == 1 and 0 <= rows[0].row() + step < len(self.clips):
            r = rows[0].row()
            self.clips[r], self.clips[r + step] = self.clips[r + step], self.clips[r]
            self.table.clearSelection()
            self.rebuild_table()
            self.table.selectRow(r + step)

    def update_frame(self):
        rows = self.table.selectionModel().selectedRows()
        clip = self.clips[rows[0].row()] if rows else (self.clips[0] if self.clips else None)
        self.preview.frame = clip["frame"] if clip else None
        self.preview.update()

    # ---------- xuất ----------
    def export(self):
        settings, chosen = self.collect(), self.checked_clips()
        folder = self.output.value()

        def stop(message):
            QMessageBox.warning(self, "Chưa xuất được", message)

        if any(c["info"] is None for c in chosen):
            return stop("Đang đọc thông tin video, đợi vài giây rồi bấm lại.")
        groups = core.make_groups(chosen, settings["group_size"], settings["leftover"])
        if not groups:
            return stop("Chưa có video nào để ghép (hoặc không đủ clip cho một nhóm).")
        if not folder:
            return stop("Chưa chọn thư mục xuất.")
        if settings["logo_on"] and not Path(settings["logo_path"]).is_file():
            return stop("Đã bật logo nhưng chưa chọn ảnh hợp lệ.")
        try:
            Path(folder).mkdir(parents=True, exist_ok=True)
            if settings["logo_on"]:
                render.load_image(settings["logo_path"])
            if settings["music_on"]:
                core.pick_music(settings)
        except (OSError, RuntimeError) as error:
            return stop(str(error))
        prefix = "".join(c for c in settings["prefix"] if c not in '<>:"/\\|?*')
        names = [f"{prefix}{n:02d}" for n in range(1, len(groups) + 1)]
        overwrite = False
        existing = [n for n in names if (Path(folder) / f"{n}.mp4").exists()]
        if existing and settings["conflict"] == "ask":
            box = QMessageBox(QMessageBox.Warning, "File đã tồn tại",
                              f"{len(existing)} file đã có, ví dụ {existing[0]}.mp4", parent=self)
            replace = box.addButton("Ghi đè", QMessageBox.DestructiveRole)
            rename = box.addButton("Đổi tên mới", QMessageBox.AcceptRole)
            box.addButton("Hủy", QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() not in (replace, rename):
                return
            overwrite = box.clickedButton() is replace
        sources = {os.path.normcase(c["path"]) for c in self.clips}
        for name, group in zip(names, groups):
            taken = self.queue.pending_outputs()
            target = str(Path(folder).resolve() / f"{name}.mp4")
            if not overwrite or target in taken or os.path.normcase(target) in sources:
                target = core.unique_path(Path(folder).resolve(), name, taken)
            self.queue.add([c["path"] for c in group], copy.deepcopy(settings), target)
        self.add_log(f"Đã thêm {len(groups)} việc vào hàng đợi.")
        self.remember()
        self.show_page(1)
        self.queue.start()

    # ---------- hàng đợi ----------
    def queue_page(self):
        page = QWidget()
        column = QVBoxLayout(page)
        column.addWidget(QLabel("Hàng đợi", objectName="title"))
        self.job_table = QTableWidget(0, 4)
        self.job_table.setHorizontalHeaderLabels(["Tên", "Trạng thái", "Tiến độ", "Chi tiết"])
        self.job_table.verticalHeader().setVisible(False)
        self.job_table.verticalHeader().setDefaultSectionSize(46)
        self.job_table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.job_table.setSelectionMode(QAbstractItemView.NoSelection)
        self.job_table.setFocusPolicy(Qt.NoFocus)
        self.job_table.setAlternatingRowColors(True)
        self.job_table.setColumnWidth(0, 210)
        self.job_table.setColumnWidth(1, 120)
        self.job_table.setColumnWidth(2, 260)
        self.job_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.job_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        column.addWidget(self.job_table, 1)
        column.addLayout(row(button("Chạy / tiếp tục", self.queue.start, primary=True),
                             button("Dừng", self.queue.pause), button("Hủy tất cả", self.queue.cancel_all),
                             button("Chạy lại việc lỗi", self.queue.retry_failed),
                             button("Xóa việc đã xong", self.queue.clear_done), None,
                             button("Mở thư mục xuất", lambda: open_folder(self.output.value()))))
        self.log_view = QPlainTextEdit(readOnly=True)
        self.log_view.setFixedHeight(130)
        column.addWidget(self.log_view)
        return page

    def add_log(self, text):
        if hasattr(self, "log_view"):
            self.log_view.appendPlainText(f"{time.strftime('%H:%M:%S')} {text}")

    def reload_jobs(self):
        self.job_table.setRowCount(len(self.queue.jobs))
        for r, job in enumerate(self.queue.jobs):
            for c in (0, 1, 3):
                self.job_table.setItem(r, c, QTableWidgetItem())
            box = QWidget()
            inner = QHBoxLayout(box)
            inner.setContentsMargins(6, 0, 14, 0)
            box.bar = QProgressBar()
            inner.addWidget(box.bar)
            self.job_table.setCellWidget(r, 2, box)
            self.update_job(job["id"])

    def update_job(self, job_id):
        for r, job in enumerate(self.queue.jobs):
            if job["id"] == job_id and self.job_table.item(r, 0):
                for c, text in ((0, job["name"]), (1, job["status"]), (3, job["detail"])):
                    self.job_table.item(r, c).setText(text)
                    self.job_table.item(r, c).setToolTip(text)
                color = {jobs.DONE: "#15803d", jobs.FAIL: "#dc2626", jobs.RUN: "#b45309"}
                self.job_table.item(r, 1).setForeground(QColor(color.get(job["status"], "#111111")))
                self.job_table.cellWidget(r, 2).bar.setValue(job["progress"])

    def on_finished(self, done, fail):
        message = f"Xong {done} video" + (f", {fail} video lỗi" if fail else "")
        self.add_log(message)
        if self.notify.isChecked() and QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
            self.tray.showMessage("Ghép Video", message)
        QApplication.alert(self)

    # ---------- cài đặt ----------
    def settings_page(self):
        page = QWidget()
        column = QVBoxLayout(page)
        column.addWidget(QLabel("Cài đặt và chẩn đoán", objectName="title"))
        box = QGroupBox("Chung")
        form = QFormLayout(box)
        self.encoder = Combo([("auto", "Tự động (khuyên dùng)"), ("nvenc", "NVIDIA NVENC"),
                              ("amf", "AMD AMF"), ("qsv", "Intel QuickSync"), ("cpu", "Chỉ CPU")])
        self.encoder.setValue(self.state.get("encoder", "auto"))
        self.notify = QCheckBox("Thông báo Windows khi xử lý xong")
        self.notify.setChecked(self.state.get("notify", True))
        self.auto_update = QCheckBox("Tự kiểm tra bản mới khi mở app")
        self.auto_update.setChecked(self.state.get("auto_update", True))
        form.addRow("Bộ nén video", self.encoder)
        form.addRow(self.notify)
        form.addRow(self.auto_update)
        form.addRow(button("Lưu cài đặt", self.remember, primary=True))
        column.addWidget(box)

        box = QGroupBox("Chẩn đoán máy")
        inner = QVBoxLayout(box)
        self.report = QPlainTextEdit(readOnly=True)
        inner.addWidget(self.report)
        inner.addLayout(row(button("Dò lại máy", self.run_diagnose),
                            button("Sao chép báo cáo", lambda: QApplication.clipboard().setText(
                                self.report.toPlainText() + "\n\n" + self.log_view.toPlainText())), None))
        column.addWidget(box, 1)
        self.bridge.report.connect(self.report.setPlainText)

        box = QGroupBox("Tích hợp Windows")
        inner = QVBoxLayout(box)
        buttons = [button("Thêm menu chuột phải", lambda: self.windows(system.add_context_menu)),
                   button("Gỡ menu chuột phải", lambda: self.windows(system.remove_context_menu)),
                   button("Tạo shortcut Desktop", lambda: self.windows(system.desktop_shortcut))]
        for item in buttons:
            item.setEnabled(os.name == "nt")
        inner.addLayout(row(*buttons, None))
        inner.addLayout(row(button("Mở thư mục dữ liệu", lambda: open_folder(core.data_dir())),
                            button("Mở thư mục tools", lambda: open_folder(core.app_dir() / "tools")), None))
        column.addWidget(box)
        return page

    def windows(self, action):
        try:
            action()
            QMessageBox.information(self, "Tích hợp Windows", "Đã thực hiện xong.")
        except Exception as error:
            QMessageBox.warning(self, "Tích hợp Windows", str(error))

    def run_diagnose(self):
        self.report.setPlainText("Đang dò máy...")
        core._detected.clear()
        threading.Thread(target=lambda: self.bridge.report.emit(system.diagnose()), daemon=True).start()

    def show_page(self, index):
        self.pages.setCurrentIndex(index)
        self.nav.button(index).setChecked(True)
        if index == 2 and not self.report.toPlainText():
            self.run_diagnose()

    # ---------- khởi động / thoát ----------
    def after_show(self):
        waiting = sum(j["status"] == jobs.WAIT for j in self.queue.jobs)
        if waiting and QMessageBox.question(
                self, "Chạy tiếp?", f"Còn {waiting} video chưa xuất xong. Chạy tiếp không?") == QMessageBox.Yes:
            self.show_page(1)
            self.queue.start()
        if self.auto_update.isChecked():
            self.bridge.update.connect(self.offer_update)
            self.bridge.failed.connect(self.add_log)
            threading.Thread(target=self.check_update, daemon=True).start()

    def check_update(self):
        try:
            found = system.check_update()
            if found:
                self.bridge.update.emit(found)
        except Exception as error:
            self.bridge.failed.emit(f"Không kiểm tra được bản mới: {error}")

    def offer_update(self, found):
        if self.queue.active:
            return self.add_log(f"Có bản mới {found[0]}, mở lại app khi rảnh để cập nhật.")
        if QMessageBox.question(self, "Có bản mới", f"Cập nhật lên {found[0]}?") == QMessageBox.Yes:
            QApplication.setOverrideCursor(Qt.WaitCursor)  # tải bộ cài mất một lúc
            try:
                system.download_and_install(found[1])
                self.close()
            except Exception as error:
                QMessageBox.warning(self, "Cập nhật", str(error))
            finally:
                QApplication.restoreOverrideCursor()

    def remember(self):
        self.state = {"settings": self.collect(), "output": self.output.value(),
                      "parallel": self.parallel.value(), "encoder": self.encoder.value(),
                      "notify": self.notify.isChecked(), "auto_update": self.auto_update.isChecked(),
                      "preset": self.preset_box.currentText()}
        core.save_json("state.json", self.state)

    def closeEvent(self, event):
        if self.queue.active and QMessageBox.question(
                self, "Đang xuất video", "Đóng app sẽ dừng việc đang chạy (lần sau chạy lại được). Đóng?") != QMessageBox.Yes:
            return event.ignore()
        self.queue.shutdown()
        self.remember()
        self.queue.save()
        self.tray.hide()
        event.accept()
