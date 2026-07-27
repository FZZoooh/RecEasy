from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(slots=True)
class TrackingResult:
    left: int
    top: int
    confidence: float
    found: bool


class TemplateTracker:
    """Small visual tracker optimized for tightly selected desktop regions."""

    def __init__(self, template_bgra: np.ndarray, left: int, top: int) -> None:
        self.template = self._gray(template_bgra)
        self.left = float(left)
        self.top = float(top)
        self.threshold = 0.40
        self.smoothing = 0.58

    @staticmethod
    def _gray(frame: np.ndarray) -> np.ndarray:
        return cv2.cvtColor(frame, cv2.COLOR_BGRA2GRAY)

    def locate(self, search_bgra: np.ndarray, search_left: int, search_top: int) -> TrackingResult:
        search = self._gray(search_bgra)
        if search.shape[0] < self.template.shape[0] or search.shape[1] < self.template.shape[1]:
            return TrackingResult(round(self.left), round(self.top), 0.0, False)
        scores = cv2.matchTemplate(search, self.template, cv2.TM_CCOEFF_NORMED)
        _, confidence, _, point = cv2.minMaxLoc(scores)
        found = bool(np.isfinite(confidence) and confidence >= self.threshold)
        if found:
            target_left = search_left + point[0]
            target_top = search_top + point[1]
            self.left += (target_left - self.left) * self.smoothing
            self.top += (target_top - self.top) * self.smoothing
        return TrackingResult(round(self.left), round(self.top), float(confidence), found)
