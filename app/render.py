"""Vẽ logo và chữ thành lớp ảnh trong suốt. Dùng chung cho xem trước và xuất."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QImage, QImageReader, QPainter,
                           QPainterPath, QPen)

def load_image(path):
    reader = QImageReader(path)
    reader.setDecideFormatFromContent(True)
    reader.setAutoTransform(True)
    image = reader.read()
    if image.isNull():
        raise RuntimeError(f"Không mở được ảnh logo: {path}")
    return image

def _place(x, y, w, h, W, H):
    """Tâm (x, y) theo tỉ lệ, giữ trọn trong khung."""
    left = min(max(x * W - w / 2, 0), max(W - w, 0))
    top = min(max(y * H - h / 2, 0), max(H - h, 0))
    return QRectF(left, top, w, h)

def draw_logo(painter, settings, W, H, image=None):
    image = image or load_image(settings["logo_path"])
    width = W * settings["logo_size"] / 100
    height = width * image.height() / image.width()
    if height > H:
        width, height = width * H / height, H
    rect = _place(settings["logo_x"], settings["logo_y"], width, height, W, H)
    painter.save()
    painter.setOpacity(settings["logo_opacity"] / 100)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    painter.drawImage(rect, image)
    painter.restore()
    return rect

def draw_text(painter, item, W, H):
    font = QFont("Segoe UI")
    font.setPixelSize(max(8, round(W * item["size"] / 100)))
    font.setBold(True)
    metrics = QFontMetricsF(font)
    lines = []
    for paragraph in item["text"].split("\n"):  # tự xuống dòng khi quá rộng
        line = ""
        for word in paragraph.split():
            trial = f"{line} {word}".strip()
            if line and metrics.horizontalAdvance(trial) > W * 0.9:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
    width = max(metrics.horizontalAdvance(t) for t in lines)
    rect = _place(item["x"], item["y"], width, metrics.height() * len(lines), W, H)
    path = QPainterPath()
    for i, line in enumerate(lines):
        left = rect.left() + (width - metrics.horizontalAdvance(line)) / 2
        path.addText(QPointF(left, rect.top() + i * metrics.height() + metrics.ascent()), font, line)
    painter.save()
    painter.setOpacity(item.get("opacity", 100) / 100)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.strokePath(path, QPen(QColor(0, 0, 0, 220), font.pixelSize() * 0.16,
                                  Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.fillPath(path, QColor(item["color"]))
    painter.restore()
    return rect

def layer(W, H, draw, target):
    image = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    try:
        draw(painter)
    finally:
        painter.end()
    if not image.save(target, "PNG"):
        raise RuntimeError("Không ghi được lớp chữ/logo.")

def build_overlays(settings, W, H, total, workdir):
    out = []
    if settings["logo_on"]:
        if not settings["logo_path"]:
            raise RuntimeError("Đã bật logo nhưng chưa chọn ảnh.")
        png = f"{workdir}/logo.png"
        layer(W, H, lambda p: draw_logo(p, settings, W, H), png)
        out.append((png, None, None))
    for n, item in enumerate(settings["texts"]):
        if item["on"] and item["text"].strip():
            png = f"{workdir}/text{n}.png"
            layer(W, H, lambda p: draw_text(p, item, W, H), png)
            if item["whole"]:
                out.append((png, None, None))
            elif item["from_end"]:
                out.append((png, max(0.0, total - item["duration"]), total + 1))
            else:
                out.append((png, item["start"], item["start"] + item["duration"]))
    return out
