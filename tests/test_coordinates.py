from receasy.coordinates import ScreenTransform
from receasy.models import Region


def test_logical_region_converts_to_physical_pixels() -> None:
    transform = ScreenTransform(
        logical_left=0,
        logical_top=0,
        physical_left=0,
        physical_top=0,
        scale=1.5,
    )
    region = Region(100, 80, 640, 360, [(100, 80), (740, 440)])
    physical = transform.to_physical(region)
    assert (physical.left, physical.top) == (150, 120)
    assert (physical.width, physical.height) == (960, 540)
    assert physical.points == [(150, 120), (1110, 660)]


def test_tracking_position_converts_back_to_logical_coordinates() -> None:
    transform = ScreenTransform(
        logical_left=-1280,
        logical_top=0,
        physical_left=-1920,
        physical_top=0,
        scale=1.5,
    )
    assert transform.position_to_logical(-1770, 150) == (-1180, 100)
