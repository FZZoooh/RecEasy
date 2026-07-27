import cv2
import numpy as np

from receasy.tracking import GlobalSubjectTracker


def test_csrt_tracker_is_available() -> None:
    tracker = GlobalSubjectTracker._new_tracker()
    assert tracker is not None
    assert hasattr(cv2, "TrackerCSRT_create")


def test_foreground_extraction_returns_binary_mask() -> None:
    image = np.full((80, 100, 3), 230, dtype=np.uint8)
    cv2.circle(image, (50, 40), 22, (20, 80, 220), -1)
    mask = GlobalSubjectTracker._extract_subject(image)
    assert mask.shape == image.shape[:2]
    assert set(np.unique(mask)).issubset({0, 255})
    assert mask[40, 50] == 255


def test_scaled_box_uses_virtual_desktop_origin() -> None:
    from receasy.models import Region

    desktop = {"left": -1920, "top": 0, "width": 3840, "height": 1080}
    region = Region(-1720, 100, 400, 200)
    assert GlobalSubjectTracker._scaled_box(region, desktop, 0.5) == (100, 50, 200, 100)
