from __future__ import annotations

import math
import shutil
import subprocess
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QImage, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / "docs" / "assets" / ".demo_frames"
OUTPUT = ROOT / "docs" / "assets" / "receasy-demo-v3.gif"
FONT_FAMILY = "Segoe UI"
WIDTH, HEIGHT, FPS, COUNT = 960, 540, 12, 108


def text(
    painter: QPainter,
    value: str,
    rect: QRectF,
    size: int,
    color: str,
    bold=False,
    align=Qt.AlignCenter,
):
    painter.setPen(QColor(color))
    painter.setFont(QFont(FONT_FAMILY, size, QFont.Bold if bold else QFont.Normal))
    painter.drawText(rect, align, value)


def rounded(painter: QPainter, rect: QRectF, color: str, radius=12, border=None):
    painter.setBrush(QColor(color))
    painter.setPen(QPen(QColor(border), 1) if border else Qt.NoPen)
    painter.drawRoundedRect(rect, radius, radius)


def radial(painter: QPainter, cx: float, cy: float, recording: bool, hover=2, seconds=0):
    labels = ("Full", "Rect", "Free", "Track", "Stop", "Set")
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
    title = f"● 00:{seconds:02d}" if recording else "RecEasy"
    text(
        painter,
        title,
        QRectF(cx - 38, cy - 13, 76, 21),
        9,
        "#FF6578" if recording else "#F4F6FA",
        True,
    )
    text(painter, "Drag to move", QRectF(cx - 38, cy + 8, 76, 15), 6, "#7E879A")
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
    if t < 0.8:
        radial(painter, 790, 405, False, hover=1)
        pet(painter, 455, 382, t)
        text(painter, "RECT  FREE  TRACK", QRectF(650, 112, 270, 45), 16, "#F5F7FB", True)
    elif t < 2.4:
        phase = (t - 0.8) / 1.6
        radial(painter, 790, 405, phase > 0.55, hover=1 if phase <= 0.55 else None)
        pet(painter, 455, 382, t)
        progress = min(1.0, phase / 0.55)
        rect = QRectF(335, 286, 245 * progress, 130 * progress)
        painter.setPen(QPen(QColor("#42A5F5" if phase <= 0.55 else "#FF4D67"), 3))
        painter.setBrush(QColor(66, 165, 245, 28) if phase <= 0.55 else Qt.NoBrush)
        painter.drawRoundedRect(rect, 7, 7)
        text(
            painter,
            "1. Rectangle selection" if phase <= 0.55 else "RECT  -  REC",
            QRectF(650, 112, 270, 45),
            17,
            "#F5F7FB",
            True,
        )
    elif t < 4.5:
        phase = (t - 2.4) / 2.1
        radial(painter, 790, 405, phase > 0.52, hover=2 if phase <= 0.52 else None)
        pet(painter, 455, 382, t)
        points = [(350, 322), (407, 276), (495, 290), (556, 349), (520, 421), (425, 432), (350, 382)]
        count = max(2, min(len(points), int(2 + phase / 0.52 * (len(points) - 1))))
        path = QPainterPath(QPointF(*points[0]))
        for point in points[1:count]:
            path.lineTo(QPointF(*point))
        if phase > 0.52:
            path.closeSubpath()
        painter.setPen(QPen(QColor("#9C6DFF" if phase <= 0.52 else "#FF4D67"), 3))
        painter.setBrush(QColor(156, 109, 255, 38) if phase > 0.52 else Qt.NoBrush)
        painter.drawPath(path)
        text(
            painter,
            "2. Draw a freeform area" if phase <= 0.52 else "FREE  -  REC",
            QRectF(650, 112, 270, 45),
            17,
            "#F5F7FB",
            True,
        )
    elif t < 7.8:
        phase = (t - 4.5) / 3.3
        if phase < 0.22:
            px, py = 455, 382
            radial(painter, 790, 405, False, hover=3)
            pet(painter, px, py, t)
            text(painter, "3. Choose TRACK", QRectF(650, 112, 270, 45), 17, "#F5F7FB", True)
        elif phase < 0.42:
            px, py = 455, 382
            radial(painter, 790, 405, False, hover=None)
            pet(painter, px, py, t)
            grow = (phase - 0.22) / 0.20
            size = 22 + grow * 70
            painter.setPen(QPen(QColor("#42A5F5"), 3, Qt.DashLine))
            painter.setBrush(QColor(66, 165, 245, 30))
            painter.drawRect(QRectF(px - size / 2, py - size / 2, size, size * 0.78))
            text(painter, "Select the subject", QRectF(650, 112, 270, 45), 17, "#F5F7FB", True)
        else:
            move = (phase - 0.42) / 0.58
            px = 455 - move * 280
            py = 382 - math.sin(move * math.pi) * 125
            radial(painter, 790, 405, True, hover=None, seconds=int(t - 4.5))
            pet(painter, px, py, t)
            painter.setPen(QPen(QColor("#FF4D67"), 3))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(px - 42, py - 42, 84, 78), 7, 7)
            rounded(painter, QRectF(px - 42, py - 66, 96, 24), "#FF4D67", 6)
            text(painter, "REC - FOLLOW", QRectF(px - 39, py - 64, 90, 19), 7, "#FFFFFF", True)
            text(painter, "The capture follows", QRectF(650, 112, 270, 45), 17, "#F5F7FB", True)
    else:
        rounded(painter, QRectF(145, 112, 670, 342), "#F7F8FC", 14, "#AEB4C1")
        rounded(painter, QRectF(145, 112, 670, 42), "#EFF2F7", 14)
        rounded(painter, QRectF(145, 140, 670, 14), "#EFF2F7", 0)
        rounded(painter, QRectF(162, 124, 18, 18), "#E6F0EA", 2, "#8CA296")
        text(painter, "Recording complete", QRectF(188, 117, 280, 32), 10, "#171923", align=Qt.AlignLeft | Qt.AlignVCenter)
        text(painter, "Recording complete", QRectF(183, 172, 560, 42), 22, "#171923", True, Qt.AlignLeft | Qt.AlignVCenter)
        text(painter, "Your video is safely saved in\nC:\\Users\\You\\AppData\\Local\\RecEasy\\recordings", QRectF(183, 218, 590, 52), 12, "#697084", align=Qt.AlignLeft | Qt.AlignVCenter)
        rounded(painter, QRectF(183, 279, 590, 56), "#FFFFFF", 10, "#2563EB")
        text(painter, "RecEasy-20260727-183742", QRectF(201, 279, 550, 56), 14, "#171923", align=Qt.AlignLeft | Qt.AlignVCenter)
        text(painter, "Discard recording", QRectF(183, 362, 156, 48), 11, "#C9364D", True)
        rounded(painter, QRectF(397, 362, 188, 48), "#E8EAF1", 9)
        text(painter, "Keep default name", QRectF(397, 362, 188, 48), 11, "#313647", True)
        rounded(painter, QRectF(603, 362, 170, 48), "#2563EB", 9)
        text(painter, "Save name", QRectF(603, 362, 170, 48), 11, "#FFFFFF", True)
    painter.end()
    return image


def main() -> None:
    app = QApplication([])
    font_path = Path(r"C:\Windows\Fonts\segoeui.ttf")
    if font_path.exists():
        font_id = QFontDatabase.addApplicationFont(str(font_path))
        families = QFontDatabase.applicationFontFamilies(font_id)
        if families:
            global FONT_FAMILY
            FONT_FAMILY = families[0]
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
