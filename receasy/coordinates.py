from __future__ import annotations

from dataclasses import dataclass

import mss
from PySide6.QtCore import QPoint
from PySide6.QtGui import QGuiApplication

from .models import Region


@dataclass(slots=True)
class ScreenTransform:
    logical_left: int
    logical_top: int
    physical_left: int
    physical_top: int
    scale: float

    @classmethod
    def for_region(cls, region: Region) -> ScreenTransform:
        center = QPoint(region.left + region.width // 2, region.top + region.height // 2)
        screen = QGuiApplication.screenAt(center) or QGuiApplication.primaryScreen()
        assert screen is not None
        screens = QGuiApplication.screens()
        index = screens.index(screen)
        with mss.mss() as capture:
            monitors = capture.monitors[1:]
            monitor = monitors[min(index, len(monitors) - 1)] if monitors else capture.monitors[0]
        geometry = screen.geometry()
        return cls(
            logical_left=geometry.x(),
            logical_top=geometry.y(),
            physical_left=monitor["left"],
            physical_top=monitor["top"],
            scale=screen.devicePixelRatio(),
        )

    def to_physical(self, region: Region) -> Region:
        points = None
        if region.points:
            points = [self.point_to_physical(x, y) for x, y in region.points]
        return Region(
            left=self.physical_left + round((region.left - self.logical_left) * self.scale),
            top=self.physical_top + round((region.top - self.logical_top) * self.scale),
            width=max(2, round(region.width * self.scale)),
            height=max(2, round(region.height * self.scale)),
            points=points,
        )

    def point_to_physical(self, x: int, y: int) -> tuple[int, int]:
        return (
            self.physical_left + round((x - self.logical_left) * self.scale),
            self.physical_top + round((y - self.logical_top) * self.scale),
        )

    def position_to_logical(self, left: int, top: int) -> tuple[int, int]:
        return (
            self.logical_left + round((left - self.physical_left) / self.scale),
            self.logical_top + round((top - self.physical_top) / self.scale),
        )
