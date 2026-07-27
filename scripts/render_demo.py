from __future__ import annotations

import math
import shutil
import subprocess
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / "docs" / "assets" / ".demo_frames"
OUTPUT = ROOT / "docs" / "assets" / "receasy-demo.gif"
WIDTH, HEIGHT, FPS, COUNT = 960, 540, 12, 60


def text(painter: QPainter, value: str, rect: QRectF, size: int, color: str, bold=False):
    painter.setPen(QColor(color))
    painter.setFont(QFont("Arial", size, QFont.Bold if bold else QFont.Normal))
    painter.drawText(rect, Qt.AlignCenter, value)


def rounded(painter: QPainter, rect: QRectF, color: str, radius=12, border=None):
    painter.setBrush(QColor(color))
    painter.setPen(QPen(QColor(border), 1) if border else Qt.NoPen)
    painter.drawRoundedRect(rect, radius, radius)


def radial(painter: QPainter, cx: float, cy: float, recording: bool, hover=2, seconds=0):
    labels = ("FULL", "RECT", "FREE", "TRACK", "STOP", "SET")
    outer, inner = 86, 42
    painter.setPen(QPen(QColor("#151A26"), 3))
    painter.setBrush(QColor("#0C0F17"))
    painter.drawEllipse(QPointF(cx, cy), outer + 3, outer + 3)
    for index, label in enumerate(labels):
        center_angle = index * 60
        start = 90 - (center_angle + 30)
        outer_rect = QRectF(cx - outer, cy - outer, outer * 2, outer * 2)
        inner_rect = QRectF(cx - inner, cy - inner, inner * 2, inner * 2)
        path = QPainterPath()
        path.arcMoveTo(outer_rect, start)
        path.arcTo(outer_rect, start, 60)
        path.arcTo(inner_rect, start + 60, -60)
        path.closeSubpath()
        active = index == 4 if recording else index != 4
        color = (
            "#D93852" if recording and index == 4 else "#315DCC" if index == hover else "#252A38"
        )
        if not active:
            color = "#202430"
        painter.setBrush(QColor(color))
        painter.setPen(QPen(QColor("#3A4050"), 1))
        painter.drawPath(path)
        angle = math.radians(index * 60 - 90)
        x, y = cx + math.cos(angle) * 64, cy + math.sin(angle) * 64
        text(
            painter,
            label,
            QRectF(x - 25, y - 8, 50, 16),
            7,
            "#F5F7FB" if active else "#626878",
            True,
        )
    painter.setBrush(QColor("#171B27"))
    painter.setPen(QPen(QColor("#4D5568"), 1))
    painter.drawEllipse(QPointF(cx, cy), inner, inner)
    title = f"REC {seconds:02d}s" if recording else "RecEasy"
    text(
        painter,
        title,
        QRectF(cx - 38, cy - 13, 76, 21),
        9,
        "#FF6578" if recording else "#F4F6FA",
        True,
    )
    text(painter, "DRAG", QRectF(cx - 30, cy + 8, 60, 15), 6, "#7E879A")
    painter.setBrush(QColor("#3A4050"))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPointF(cx + 68, cy - 68), 12, 12)
    painter.setPen(QPen(QColor("white"), 2))
    painter.drawLine(QPointF(cx + 64, cy - 72), QPointF(cx + 72, cy - 64))
    painter.drawLine(QPointF(cx + 72, cy - 72), QPointF(cx + 64, cy - 64))


def pet(painter: QPainter, x: float, y: float, phase: float):
    bob = math.sin(phase * math.pi * 2) * 3
    y += bob
    painter.setBrush(QColor("#FFB84D"))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(QPointF(x, y), 28, 24)
    ear = QPainterPath()
    ear.moveTo(x - 23, y - 14)
    ear.lineTo(x - 18, y - 36)
    ear.lineTo(x - 6, y - 20)
    ear.closeSubpath()
    painter.drawPath(ear)
    ear2 = QPainterPath()
    ear2.moveTo(x + 23, y - 14)
    ear2.lineTo(x + 18, y - 36)
    ear2.lineTo(x + 6, y - 20)
    ear2.closeSubpath()
    painter.drawPath(ear2)
    painter.setPen(QPen(QColor("#262936"), 3))
    painter.drawPoint(QPointF(x - 9, y - 3))
    painter.drawPoint(QPointF(x + 9, y - 3))
    painter.drawArc(QRectF(x - 8, y + 2, 16, 10), 200 * 16, 140 * 16)


def render(index: int) -> QImage:
    image = QImage(WIDTH, HEIGHT, QImage.Format_RGB32)
    image.fill(QColor("#10131B"))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    rounded(painter, QRectF(26, 24, 908, 492), "#181C27", 20, "#2C3242")
    rounded(painter, QRectF(48, 48, 864, 42), "#222735", 10)
    for dot, color in zip((70, 91, 112), ("#FF6578", "#F6C85F", "#5ED39C"), strict=True):
        painter.setBrush(QColor(color))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(dot, 69), 6, 6)
    text(
        painter,
        "RecEasy - screenshot-like recording",
        QRectF(145, 51, 390, 35),
        13,
        "#DDE2EE",
        True,
    )
    rounded(painter, QRectF(68, 116, 570, 350), "#202534", 16)
    rounded(painter, QRectF(91, 143, 524, 58), "#2A3040", 10)
    text(
        painter,
        "Your desktop stays usable while RecEasy records",
        QRectF(110, 153, 480, 38),
        14,
        "#DDE2EE",
        True,
    )
    for row, width in enumerate((420, 470, 350, 440)):
        rounded(painter, QRectF(105, 228 + row * 45, width, 18), "#313849", 8)
    t = index / FPS
    if t < 1.0:
        px, py = 455, 382
        radial(painter, 790, 405, False, hover=3)
        pet(painter, px, py, t)
        text(painter, "1. Choose TRACK", QRectF(665, 112, 240, 45), 17, "#F5F7FB", True)
    elif t < 2.0:
        progress = t - 1.0
        px, py = 455, 382
        radial(painter, 790, 405, False, hover=None)
        pet(painter, px, py, t)
        size = 20 + progress * 82
        painter.setPen(QPen(QColor("#42A5F5"), 3, Qt.DashLine))
        painter.setBrush(QColor(66, 165, 245, 35))
        painter.drawRect(QRectF(px - size / 2, py - size / 2, size, size * 0.78))
        text(painter, "2. Draw around the subject", QRectF(650, 112, 270, 45), 17, "#F5F7FB", True)
    elif t < 4.2:
        progress = (t - 2.0) / 2.2
        px = 420 - progress * 245
        py = 382 - math.sin(progress * math.pi) * 120
        radial(painter, 790, 405, True, hover=None, seconds=int(t - 2))
        pet(painter, px, py, t)
        painter.setPen(QPen(QColor("#FF4D67"), 3))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(QRectF(px - 42, py - 42, 84, 78), 7, 7)
        rounded(painter, QRectF(px - 42, py - 66, 96, 24), "#FF4D67", 6)
        text(painter, "REC - FOLLOW", QRectF(px - 39, py - 64, 90, 19), 7, "#FFFFFF", True)
        text(painter, "3. The capture follows", QRectF(650, 112, 270, 45), 17, "#F5F7FB", True)
    else:
        radial(painter, 790, 405, False, hover=None)
        rounded(painter, QRectF(232, 185, 430, 190), "#F7F8FC", 18)
        text(painter, "Recording complete", QRectF(260, 205, 370, 42), 19, "#171923", True)
        text(
            painter,
            "Rename, open folder, or discard safely",
            QRectF(260, 252, 370, 32),
            12,
            "#697084",
        )
        rounded(painter, QRectF(287, 307, 150, 42), "#E7EAF1", 9)
        text(painter, "KEEP", QRectF(287, 307, 150, 42), 11, "#313647", True)
        rounded(painter, QRectF(454, 307, 150, 42), "#2563EB", 9)
        text(painter, "SAVE", QRectF(454, 307, 150, 42), 11, "#FFFFFF", True)
    painter.end()
    return image


def main() -> None:
    app = QApplication([])
    FRAMES.mkdir(parents=True, exist_ok=True)
    for index in range(COUNT):
        render(index).save(str(FRAMES / f"frame-{index:03d}.png"))
    command = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(FPS),
        "-i",
        str(FRAMES / "frame-%03d.png"),
        "-vf",
        "split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer",
        "-loop",
        "0",
        str(OUTPUT),
    ]
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.rmtree(FRAMES)
    print(f"Created {OUTPUT} ({OUTPUT.stat().st_size / 1024:.0f} KiB)")
    app.quit()


if __name__ == "__main__":
    main()
