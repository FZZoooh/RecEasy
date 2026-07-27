from __future__ import annotations

import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import mss
import numpy as np
from platformdirs import user_videos_dir
from PySide6.QtCore import QObject, Signal

from .models import Region
from .tracking import TemplateTracker


class ScreenRecorder(QObject):
    stopped = Signal(str)
    failed = Signal(str)
    tracking_updated = Signal(int, int, float, bool)

    def __init__(self, fps: int = 30, output_dir: str | None = None) -> None:
        super().__init__()
        self.fps = fps
        self.output_dir = output_dir
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._startup_error: str | None = None
        self._thread: threading.Thread | None = None
        self._region_lock = threading.Lock()
        self._region: Region | None = None
        self._tracking = False
        self.output: Path | None = None

    @property
    def active(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def start(self, region: Region, tracking: bool = False) -> Path:
        if self.active:
            raise RuntimeError("已经在录制")
        if not shutil.which("ffmpeg"):
            raise RuntimeError("找不到 ffmpeg，请安装并加入 PATH")
        folder = Path(self.output_dir) if self.output_dir else Path(user_videos_dir()) / "RecEasy"
        folder.mkdir(parents=True, exist_ok=True)
        self.output = folder / f"RecEasy-{datetime.now():%Y%m%d-%H%M%S}.mp4"
        self._stop.clear()
        self._ready.clear()
        self._startup_error = None
        with self._region_lock:
            self._region = region
            self._tracking = tracking
        self._thread = threading.Thread(target=self._run, args=(region,), daemon=True)
        self._thread.start()
        if not self._ready.wait(timeout=8):
            self._stop.set()
            raise RuntimeError("录制引擎启动超时")
        if self._startup_error:
            raise RuntimeError(self._startup_error)
        return self.output

    def stop(self) -> None:
        self._stop.set()

    def set_tracking(self, enabled: bool) -> None:
        with self._region_lock:
            self._tracking = enabled

    def update_region(self, region: Region) -> None:
        with self._region_lock:
            self._region = region

    def _run(self, initial: Region) -> None:
        assert self.output
        width, height = initial.width // 2 * 2, initial.height // 2 * 2
        command = [
            "ffmpeg",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "bgra",
            "-video_size",
            f"{width}x{height}",
            "-framerate",
            str(self.fps),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            str(self.output),
        ]
        process = None
        try:
            creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                creationflags=creationflags,
            )
            mask = self._mask(initial, width, height)
            interval = 1 / self.fps
            frame_number = 0
            with mss.mss() as capture:
                desktop = capture.monitors[0]
                tracker: TemplateTracker | None = None
                with self._region_lock:
                    tracking = self._tracking
                if tracking:
                    template = np.asarray(
                        capture.grab(
                            {
                                "left": initial.left,
                                "top": initial.top,
                                "width": width,
                                "height": height,
                            }
                        )
                    ).copy()
                    tracker = TemplateTracker(template, initial.left, initial.top)
                self._ready.set()
                deadline = time.perf_counter()
                while not self._stop.is_set():
                    with self._region_lock:
                        current = self._region
                        tracking = self._tracking
                        assert current is not None
                        left, top = current.left, current.top
                    if tracking:
                        frame, tracker = self._tracked_frame(
                            capture, desktop, left, top, width, height, tracker, frame_number
                        )
                    else:
                        frame = np.asarray(
                            capture.grab(
                                {"left": left, "top": top, "width": width, "height": height}
                            )
                        )
                    if mask is not None:
                        frame[~mask] = (0, 0, 0, 255)
                    assert process.stdin
                    process.stdin.write(frame.tobytes())
                    frame_number += 1
                    deadline = max(deadline + interval, time.perf_counter())
                    self._stop.wait(max(0, deadline - time.perf_counter()))
            assert process.stdin
            process.stdin.close()
            process.wait(timeout=15)
            if process.returncode:
                raise RuntimeError(f"ffmpeg 退出码 {process.returncode}")
            self.stopped.emit(str(self.output))
        except Exception as exc:
            self._startup_error = str(exc)
            self._ready.set()
            if process and process.poll() is None:
                process.kill()
            self.failed.emit(str(exc))

    def _tracked_frame(self, capture, desktop, left, top, width, height, tracker, frame_number):
        if frame_number % 2:
            frame = np.asarray(
                capture.grab({"left": left, "top": top, "width": width, "height": height})
            )
            return frame, tracker
        margin_x, margin_y = max(240, width), max(180, height)
        search_left = max(desktop["left"], left - margin_x)
        search_top = max(desktop["top"], top - margin_y)
        search_right = min(desktop["left"] + desktop["width"], left + width + margin_x)
        search_bottom = min(desktop["top"] + desktop["height"], top + height + margin_y)
        search = np.asarray(
            capture.grab(
                {
                    "left": search_left,
                    "top": search_top,
                    "width": search_right - search_left,
                    "height": search_bottom - search_top,
                }
            )
        )
        if tracker is None:
            x, y = left - search_left, top - search_top
            template = search[y : y + height, x : x + width].copy()
            tracker = TemplateTracker(template, left, top)
        result = tracker.locate(search, search_left, search_top)
        left, top = result.left, result.top
        with self._region_lock:
            if self._region:
                dx, dy = left - self._region.left, top - self._region.top
                self._region.left, self._region.top = left, top
                if self._region.points:
                    self._region.points = [(x + dx, y + dy) for x, y in self._region.points]
        self.tracking_updated.emit(left, top, result.confidence, result.found)
        x, y = left - search_left, top - search_top
        if x < 0 or y < 0 or x + width > search.shape[1] or y + height > search.shape[0]:
            return np.asarray(
                capture.grab({"left": left, "top": top, "width": width, "height": height})
            ), tracker
        return search[y : y + height, x : x + width].copy(), tracker

    @staticmethod
    def _mask(region: Region, width: int, height: int) -> np.ndarray | None:
        if not region.points:
            return None
        from PySide6.QtCore import QPoint
        from PySide6.QtGui import QColor, QImage, QPainter, QPolygon

        image = QImage(width, height, QImage.Format_Grayscale8)
        image.fill(0)
        painter = QPainter(image)
        painter.setBrush(QColor(255, 255, 255))
        local = [QPoint(x - region.left, y - region.top) for x, y in region.points]
        painter.drawPolygon(QPolygon(local))
        painter.end()
        raw = np.frombuffer(image.bits(), dtype=np.uint8, count=image.sizeInBytes())
        return raw.reshape(height, image.bytesPerLine())[:, :width].copy() > 0
