import numpy as np

from receasy.tracking import TemplateTracker


def _pattern() -> np.ndarray:
    image = np.zeros((24, 30, 4), dtype=np.uint8)
    image[:, :, 3] = 255
    image[3:20, 4:9, :3] = (30, 180, 240)
    image[13:18, 8:26, :3] = (220, 80, 40)
    return image


def test_template_tracker_follows_moved_region() -> None:
    template = _pattern()
    search = np.zeros((100, 120, 4), dtype=np.uint8)
    search[:, :, 3] = 255
    search[44:68, 57:87] = template
    tracker = TemplateTracker(template, left=20, top=20)
    tracker.smoothing = 1.0
    result = tracker.locate(search, search_left=0, search_top=0)
    assert result.found
    assert result.left == 57
    assert result.top == 44
    assert result.confidence > 0.9


def test_template_tracker_reports_missing_target() -> None:
    template = _pattern()
    search = np.zeros((80, 90, 4), dtype=np.uint8)
    search[:, :, 3] = 255
    tracker = TemplateTracker(template, left=12, top=14)
    result = tracker.locate(search, search_left=0, search_top=0)
    assert not result.found
    assert (result.left, result.top) == (12, 14)
