from __future__ import annotations

import ctypes
import math
import sys
from dataclasses import replace

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QPolygon,
    QRegion,
)
from PySide6.QtWidgets import QWidget

from .i18n import tr
from .models import Region


def exclude_from_capture(widget: QWidget) -> None:
    """Ask Windows to keep a helper window out of screen capture."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.user32.SetWindowDisplayAffinity(int(widget.winId()), 0x11)
    except (AttributeError, OSError):
        pass


class MiniToolbar(QWidget):
    """Compact radial controller; the center is its drag handle."""

    fullscreen_requested = Signal()
    rectangle_requested = Signal()
    freeform_requested = Signal()
    tracking_requested = Signal()
    stop_requested = Signal()
    settings_requested = Signal()
    hidden_requested = Signal()

    SIZE = 184
    CENTER_RADIUS = 43
    OUTER_RADIUS = 88
    # The close button sits at (158, 26) with radius 12, detached from the disc.
    CLOSE_POSITION = QPointF(158, 26)
    CLOSE_RADIUS = 13

    def __init__(self, language: str = "zh_CN") -> None:
        super().__init__()
        self.language = language
        self._drag_offset: QPoint | None = None
        self._pressed_sector: int | None = None
        self._hover_sector: int | None = None
        self._recording = False
        self._close_pressed = False
        self._hover_close = False
        self._seconds = 0
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setMouseTracking(True)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self._apply_circular_mask()

    @staticmethod
    def _circle_polygon(center: QPointF, radius: float, steps: int) -> QPolygon:
        polygon = QPolygon()
        for index in range(steps):
            angle = 2 * math.pi * index / steps
            polygon.append(
                QPoint(
                    round(center.x() + math.cos(angle) * radius),
                    round(center.y() + math.sin(angle) * radius),
                )
            )
        return polygon

    def _apply_circular_mask(self) -> None:
        """Clip the window to the disc and its close button.

        A translucent (layered) window silently breaks SetWindowDisplayAffinity,
        so the helper windows would show up in recordings. Using a mask instead
        keeps the round look while staying a plain window that Windows can
        exclude from screen capture.
        """
        center = QPointF(self.width() / 2, self.height() / 2)
        disc = QRegion(self._circle_polygon(center, self.OUTER_RADIUS + 3, 64))
        close = QRegion(self._circle_polygon(self.CLOSE_POSITION, self.CLOSE_RADIUS, 32))
        self.setMask(disc.united(close))

    def showEvent(self, event) -> None:
        super().showEvent(event)
        exclude_from_capture(self)

    def set_language(self, language: str) -> None:
        self.language = language
        self.update()

    def set_recording(self, active: bool) -> None:
        self._recording = active
        if active:
            self._seconds = 0
            self.timer.start(1000)
        else:
            self.timer.stop()
        self.update()

    def _tick(self) -> None:
        self._seconds += 1
        self.update()

    def _sector_path(self, index: int) -> QPainterPath:
        center = QPointF(self.width() / 2, self.height() / 2)
        outer = QRectF(
            center.x() - self.OUTER_RADIUS,
            center.y() - self.OUTER_RADIUS,
            self.OUTER_RADIUS * 2,
            self.OUTER_RADIUS * 2,
        )
        inner = QRectF(
            center.x() - self.CENTER_RADIUS,
            center.y() - self.CENTER_RADIUS,
            self.CENTER_RADIUS * 2,
            self.CENTER_RADIUS * 2,
        )
        clockwise_center = index * 60.0
        qt_start = 90.0 - (clockwise_center + 30.0)
        path = QPainterPath()
        path.arcMoveTo(outer, qt_start)
        path.arcTo(outer, qt_start, 60.0)
        path.arcTo(inner, qt_start + 60.0, -60.0)
        path.closeSubpath()
        return path

    def _sector_at(self, point: QPointF) -> int | None:
        dx = point.x() - self.width() / 2
        dy = point.y() - self.height() / 2
        distance = math.hypot(dx, dy)
        if distance < self.CENTER_RADIUS or distance > self.OUTER_RADIUS:
            return None
        clockwise = math.degrees(math.atan2(dx, -dy)) % 360
        return int((clockwise + 30) % 360 // 60)

    def _close_at(self, point: QPointF) -> bool:
        return math.hypot(point.x() - 158, point.y() - 26) <= 13

    def _sector_enabled(self, index: int) -> bool:
        return index == 4 if self._recording else index != 4

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        center = QPointF(self.width() / 2, self.height() / 2)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(12, 15, 23, 245))
        painter.drawEllipse(center, self.OUTER_RADIUS + 2, self.OUTER_RADIUS + 2)
        for index, key in enumerate(("fullscreen", "rectangle", "freeform", "tracking", "stop", "settings")):
            label = tr(self.language, key)
            enabled = self._sector_enabled(index)
            if not enabled:
                color = QColor("#222633")
            elif index == 4 and self._recording:
                color = QColor("#D93852")
            elif index == self._hover_sector:
                color = QColor("#315DCC")
            else:
                color = QColor("#252A38")
            painter.setBrush(color)
            painter.setPen(QPen(QColor("#3A4050"), 1))
            painter.drawPath(self._sector_path(index))
            angle = math.radians(index * 60 - 90)
            radius = 65
            x = center.x() + math.cos(angle) * radius
            y = center.y() + math.sin(angle) * radius
            painter.setPen(QColor("#F5F7FB" if enabled else "#686E7C"))
            painter.setFont(QFont("Microsoft YaHei UI", 9, QFont.Weight.Medium))
            painter.drawText(QRectF(x - 22, y - 10, 44, 20), Qt.AlignCenter, label)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#E84C61" if self._hover_close else "#383E4D"))
        painter.drawEllipse(QPointF(158, 26), 12, 12)
        painter.setPen(QPen(QColor("white"), 2))
        painter.drawLine(QPointF(154, 22), QPointF(162, 30))
        painter.drawLine(QPointF(162, 22), QPointF(154, 30))
        painter.setPen(QPen(QColor("#4D5568"), 1))
        painter.setBrush(QColor("#171B27"))
        painter.drawEllipse(center, self.CENTER_RADIUS, self.CENTER_RADIUS)
        painter.setPen(QColor("#FF5A70" if self._recording else "#F4F6FA"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        if self._recording:
            minutes, seconds = divmod(self._seconds, 60)
            title = f"● {minutes:02d}:{seconds:02d}"
        else:
            title = "RecEasy"
        painter.drawText(
            QRectF(
                center.x() - self.CENTER_RADIUS,
                center.y() - 13,
                self.CENTER_RADIUS * 2,
                26,
            ),
            Qt.AlignCenter,
            title,
        )
        painter.setPen(QColor("#7E879A"))
        painter.setFont(QFont("Segoe UI", 7))
        painter.drawText(
            QRectF(center.x() - 34, center.y() + 12, 68, 16), Qt.AlignCenter, tr(self.language, "drag")
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.LeftButton:
            return
        if self._close_at(event.position()):
            self._close_pressed = True
            return
        center = QPointF(self.width() / 2, self.height() / 2)
        if (
            math.hypot(event.position().x() - center.x(), event.position().y() - center.y())
            <= self.CENTER_RADIUS
        ):
            self._drag_offset = event.globalPosition().toPoint() - self.pos()
            self.setCursor(Qt.ClosedHandCursor)
        else:
            self._pressed_sector = self._sector_at(event.position())

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            return
        self._hover_close = self._close_at(event.position())
        self._hover_sector = None if self._hover_close else self._sector_at(event.position())
        self.setCursor(Qt.OpenHandCursor if self._hover_sector is None else Qt.PointingHandCursor)
        self.update()

    def leaveEvent(self, event) -> None:
        self._hover_sector = None
        self._hover_close = False
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._close_pressed:
            self._close_pressed = False
            if self._close_at(event.position()):
                self.hidden_requested.emit()
            return
        if self._drag_offset is not None:
            self._drag_offset = None
            self.setCursor(Qt.OpenHandCursor)
            return
        sector = self._sector_at(event.position())
        if sector is not None and sector == self._pressed_sector and self._sector_enabled(sector):
            signals = (
                self.fullscreen_requested,
                self.rectangle_requested,
                self.freeform_requested,
                self.tracking_requested,
                self.stop_requested,
                self.settings_requested,
            )
            signals[sector].emit()
        self._pressed_sector = None


class RecordingFrame(QWidget):
    region_moved = Signal(object)

    PADDING = 8
    HANDLE_HEIGHT = 24

    def __init__(self, region: Region, language: str = "zh_CN") -> None:
        super().__init__()
        self.region = replace(region, points=list(region.points) if region.points else None)
        self.language = language
        self._drag_global: QPoint | None = None
        self._tracking_found = True
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.SizeAllCursor)
        self._sync_geometry()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        exclude_from_capture(self)

    def _sync_geometry(self) -> None:
        p = self.PADDING
        self.setGeometry(
            self.region.left - p,
            self.region.top - p - self.HANDLE_HEIGHT,
            self.region.width + p * 2,
            self.region.height + p * 2 + self.HANDLE_HEIGHT,
        )
        self._update_input_mask()

    def _local_path(self) -> QPainterPath:
        p = self.PADDING
        offset_y = p + self.HANDLE_HEIGHT
        path = QPainterPath()
        if not self.region.points:
            path.addRect(QRect(p, offset_y, self.region.width, self.region.height))
            return path
        points = [
            QPoint(x - self.region.left + p, y - self.region.top + offset_y)
            for x, y in self.region.points
        ]
        path.moveTo(points[0])
        for point in points[1:]:
            path.lineTo(point)
        path.closeSubpath()
        return path

    def _update_input_mask(self) -> None:
        stroker = QPainterPathStroker()
        stroker.setWidth(12)
        stroke = stroker.createStroke(self._local_path())
        region = QRegion(stroke.toFillPolygon().toPolygon())
        handle = QRect(self.PADDING, 0, 92, self.HANDLE_HEIGHT + self.PADDING)
        self.setMask(region.united(QRegion(handle)))

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        color = QColor("#FF4D67" if self._tracking_found else "#F5B942")
        path = self._local_path()
        # Draw the border only OUTSIDE the recorded region: the video contains
        # exactly the region rect, so no border pixel can ever end up in it.
        outside = QPainterPath()
        outside.addRect(self.rect())
        painter.save()
        painter.setClipPath(outside.subtracted(path))
        painter.setPen(QPen(color, 6))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)
        painter.restore()
        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(self.PADDING, 2, 86, 24, 7, 7)
        painter.setPen(QColor("white"))
        label = tr(self.language, "recording" if self._tracking_found else "target_lost")
        painter.drawText(QRect(self.PADDING, 2, 86, 24), Qt.AlignCenter, label)

    def set_tracked_position(self, left: int, top: int, found: bool) -> None:
        dx, dy = left - self.region.left, top - self.region.top
        self.region.left, self.region.top = left, top
        if self.region.points:
            self.region.points = [(x + dx, y + dy) for x, y in self.region.points]
        self._tracking_found = found
        self._sync_geometry()
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_global = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_global is None or not event.buttons() & Qt.LeftButton:
            return
        current = event.globalPosition().toPoint()
        delta = current - self._drag_global
        self._drag_global = current
        self.region.left += delta.x()
        self.region.top += delta.y()
        if self.region.points:
            self.region.points = [(x + delta.x(), y + delta.y()) for x, y in self.region.points]
        self.move(self.pos() + delta)
        self.region_moved.emit(self.region)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_global = None
