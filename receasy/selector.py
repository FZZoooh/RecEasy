from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QMouseEvent, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from .i18n import tr
from .models import Region, SelectionMode


class SelectionOverlay(QWidget):
    selected = Signal(object)
    cancelled = Signal()

    def __init__(self, mode: SelectionMode, language: str = "zh_CN") -> None:
        super().__init__()
        self.mode = mode
        self.language = language
        self.origin: QPoint | None = None
        self.current: QPoint | None = None
        self.points: list[QPoint] = []
        geometry = QGuiApplication.primaryScreen().virtualGeometry()
        self.setGeometry(geometry)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.CrossCursor)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self.origin = event.position().toPoint()
            self.current = self.origin
            self.points = [self.origin]
            self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.origin and event.buttons() & Qt.LeftButton:
            self.current = event.position().toPoint()
            if self.mode == "freeform":
                self.points.append(self.current)
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.LeftButton or not self.origin:
            return
        self.current = event.position().toPoint()
        if self.mode != "freeform":
            rect = QRect(self.origin, self.current).normalized()
            points = None
        else:
            self.points.append(self.current)
            xs, ys = [p.x() for p in self.points], [p.y() for p in self.points]
            rect = QRect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
            points = [(p.x() + self.x(), p.y() + self.y()) for p in self.points]
        if rect.width() < 8 or rect.height() < 8:
            self.cancelled.emit()
        else:
            self.hide()
            self.selected.emit(
                Region(
                    rect.x() + self.x(), rect.y() + self.y(), rect.width(), rect.height(), points
                )
            )
        self.close()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self.cancelled.emit()
            self.close()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 90))
        painter.setPen(QColor("white"))
        painter.drawText(
            QRect(0, 24, self.width(), 42), Qt.AlignHCenter, tr(self.language, "select_hint")
        )
        painter.setPen(QPen(QColor("#42a5f5"), 2))
        painter.setBrush(QColor(66, 165, 245, 45))
        if not self.origin or not self.current:
            return
        if self.mode != "freeform":
            painter.drawRect(QRect(self.origin, self.current).normalized())
        elif len(self.points) > 1:
            path = QPainterPath(self.points[0])
            for point in self.points[1:]:
                path.lineTo(point)
            painter.drawPath(path)
