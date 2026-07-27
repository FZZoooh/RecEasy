from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

import cv2
import mss
import numpy as np

from .models import Region


@dataclass(slots=True)
class TrackingResult:
    left: int
    top: int
    confidence: float
    found: bool


class GlobalSubjectTracker:
    """Track an extracted subject globally without blocking video capture."""

    def __init__(
        self,
        template_bgra: np.ndarray,
        region: Region,
        callback: Callable[[TrackingResult], None],
        stop_event: threading.Event,
    ) -> None:
        self.template_bgr = cv2.cvtColor(template_bgra, cv2.COLOR_BGRA2BGR)
        self.subject_mask = self._extract_subject(self.template_bgr)
        self.region = Region(region.left, region.top, region.width, region.height)
        self.callback = callback
        self.stop_event = stop_event
        self.enabled = True
        self._lock = threading.Lock()
        self._reinitialize = True
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def join(self, timeout: float = 2.0) -> None:
        self._thread.join(timeout)

    def set_enabled(self, enabled: bool) -> None:
        with self._lock:
            self.enabled = enabled

    def reposition(self, region: Region) -> None:
        with self._lock:
            self.region = Region(region.left, region.top, region.width, region.height)
            self._reinitialize = True

    def _run(self) -> None:
        with mss.mss() as capture:
            desktop = capture.monitors[0]
            scale = min(1.0, 1440 / desktop["width"], 900 / desktop["height"])
            tracker = None
            lost_frames = 0
            smooth_left, smooth_top = float(self.region.left), float(self.region.top)
            while not self.stop_event.is_set():
                started = time.perf_counter()
                with self._lock:
                    enabled = self.enabled
                    region = self.region
                    reinitialize = self._reinitialize
                    self._reinitialize = False
                if not enabled:
                    self.stop_event.wait(0.1)
                    continue
                desktop_frame = np.asarray(capture.grab(desktop))
                bgr = cv2.cvtColor(desktop_frame, cv2.COLOR_BGRA2BGR)
                frame = cv2.resize(bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
                if tracker is None or reinitialize:
                    tracker = self._new_tracker()
                    tracker.init(frame, self._scaled_box(region, desktop, scale))
                    lost_frames = 0
                    smooth_left, smooth_top = float(region.left), float(region.top)
                found, box = tracker.update(frame)
                if found:
                    left = desktop["left"] + box[0] / scale
                    top = desktop["top"] + box[1] / scale
                    smooth_left += (left - smooth_left) * 0.72
                    smooth_top += (top - smooth_top) * 0.72
                    result = TrackingResult(round(smooth_left), round(smooth_top), 0.85, True)
                    lost_frames = 0
                else:
                    lost_frames += 1
                    result = TrackingResult(round(smooth_left), round(smooth_top), 0.0, False)
                    if lost_frames % 4 == 0:
                        match = self._global_match(frame, desktop, scale)
                        if match is not None:
                            result = match
                            smooth_left, smooth_top = float(match.left), float(match.top)
                            region = Region(match.left, match.top, region.width, region.height)
                            tracker = self._new_tracker()
                            tracker.init(frame, self._scaled_box(region, desktop, scale))
                            lost_frames = 0
                with self._lock:
                    self.region.left, self.region.top = result.left, result.top
                self.callback(result)
                elapsed = time.perf_counter() - started
                self.stop_event.wait(max(0.0, 0.08 - elapsed))

    @staticmethod
    def _new_tracker():
        if not hasattr(cv2, "TrackerCSRT_create"):
            raise RuntimeError(
                "OpenCV CSRT tracker is unavailable; install opencv-contrib-python-headless"
            )
        return cv2.TrackerCSRT_create()

    @staticmethod
    def _scaled_box(region: Region, desktop: dict, scale: float) -> tuple[int, int, int, int]:
        return (
            round((region.left - desktop["left"]) * scale),
            round((region.top - desktop["top"]) * scale),
            max(2, round(region.width * scale)),
            max(2, round(region.height * scale)),
        )

    def _global_match(
        self, frame: np.ndarray, desktop: dict, scale: float
    ) -> TrackingResult | None:
        template = cv2.resize(
            self.template_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA
        )
        mask = cv2.resize(
            self.subject_mask,
            (template.shape[1], template.shape[0]),
            interpolation=cv2.INTER_NEAREST,
        )
        if frame.shape[0] < template.shape[0] or frame.shape[1] < template.shape[1]:
            return None
        scores = cv2.matchTemplate(frame, template, cv2.TM_CCORR_NORMED, mask=mask)
        _, confidence, _, point = cv2.minMaxLoc(scores)
        if not np.isfinite(confidence) or confidence < 0.52:
            return None
        return TrackingResult(
            left=desktop["left"] + round(point[0] / scale),
            top=desktop["top"] + round(point[1] / scale),
            confidence=float(confidence),
            found=True,
        )

    @staticmethod
    def _extract_subject(template: np.ndarray) -> np.ndarray:
        height, width = template.shape[:2]
        if width < 16 or height < 16:
            return np.full((height, width), 255, dtype=np.uint8)
        mask = np.zeros((height, width), dtype=np.uint8)
        background = np.zeros((1, 65), dtype=np.float64)
        foreground = np.zeros((1, 65), dtype=np.float64)
        inset = max(2, min(width, height) // 30)
        rect = (inset, inset, width - inset * 2, height - inset * 2)
        try:
            cv2.grabCut(template, mask, rect, background, foreground, 2, cv2.GC_INIT_WITH_RECT)
            subject = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(
                np.uint8
            )
            subject = cv2.morphologyEx(subject, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
            coverage = np.count_nonzero(subject) / subject.size
            if 0.04 <= coverage <= 0.96:
                return subject
        except cv2.error:
            pass
        return np.full((height, width), 255, dtype=np.uint8)
