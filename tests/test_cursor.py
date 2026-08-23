import numpy as np

from receasy.cursor import CursorOverlay, _blend


def test_overlay_is_safe_off_windows() -> None:
    overlay = CursorOverlay()
    frame = np.zeros((4, 4, 4), dtype=np.uint8)
    overlay.draw(frame, 0, 0)  # must not raise anywhere
    assert frame.shape == (4, 4, 4)


def test_blend_draws_opaque_pixel() -> None:
    frame = np.full((3, 3, 4), 10, dtype=np.uint8)
    cursor = np.zeros((1, 1, 4), dtype=np.uint8)
    cursor[0, 0] = (200, 100, 50, 255)
    _blend(frame, cursor, 1, 1)
    assert frame[1, 1, :3].tolist() == [200, 100, 50]


def test_blend_respects_alpha() -> None:
    frame = np.full((2, 2, 4), 0, dtype=np.uint8)
    cursor = np.zeros((1, 1, 4), dtype=np.uint8)
    cursor[0, 0] = (100, 100, 100, 128)
    _blend(frame, cursor, 0, 0)
    assert 49 <= frame[0, 0, 0] <= 51  # ~half of 100
    assert frame[0, 0, 3] == 0  # alpha channel untouched


def test_blend_clips_outside_frame() -> None:
    frame = np.zeros((2, 2, 4), dtype=np.uint8)
    cursor = np.full((4, 4, 4), 255, dtype=np.uint8)
    cursor[:, :, 3] = 255
    _blend(frame, cursor, -4, -4)
    assert frame[0, 0, :3].tolist() == [0, 0, 0]
    _blend(frame, cursor, 3, 3)
    assert frame[1, 1, :3].tolist() == [0, 0, 0]
