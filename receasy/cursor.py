"""Real mouse-cursor overlay for recordings.

mss captures raw pixels without the system cursor, so when cursor recording is
enabled we fetch the current cursor through the Win32 API and composite it onto
every frame before it is handed to FFmpeg.

The cursor is rendered once per distinct cursor handle into a cached BGRA
bitmap (hotspot-relative), and subsequent frames only alpha-blend that bitmap
at the current pointer position. On non-Windows platforms the overlay is a
no-op.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

import numpy as np

DI_NORMAL = 0x0003
BLACKNESS = 0x00000042
DIB_RGB_COLORS = 0
_BI_RGB = 0
_MAX_CURSOR = 512
_CACHE_LIMIT = 8


class _CursorInfo(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("hCursor", ctypes.c_void_p),
        ("ptScreenPos", wintypes.POINT),
    ]


class _IconInfo(ctypes.Structure):
    _fields_ = [
        ("fIcon", wintypes.BOOL),
        ("xHotspot", wintypes.DWORD),
        ("yHotspot", wintypes.DWORD),
        ("hbmMask", ctypes.c_void_p),
        ("hbmColor", ctypes.c_void_p),
    ]


class _Bitmap(ctypes.Structure):
    _fields_ = [
        ("bmType", wintypes.LONG),
        ("bmWidth", wintypes.LONG),
        ("bmHeight", wintypes.LONG),
        ("bmWidthBytes", wintypes.LONG),
        ("bmPlanes", wintypes.WORD),
        ("bmBitsPixel", wintypes.WORD),
        ("bmBits", ctypes.c_void_p),
    ]


class _BitmapInfoHeader(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


def _load_win_api() -> tuple[ctypes.WinDLL, ctypes.WinDLL] | None:
    if sys.platform != "win32":
        return None
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    except (OSError, AttributeError):
        return None
    user32.GetCursorInfo.argtypes = [ctypes.POINTER(_CursorInfo)]
    user32.GetCursorInfo.restype = wintypes.BOOL
    user32.GetIconInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(_IconInfo)]
    user32.GetIconInfo.restype = wintypes.BOOL
    user32.DrawIconEx.argtypes = [
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_uint,
        ctypes.c_void_p,
        ctypes.c_uint,
    ]
    user32.DrawIconEx.restype = wintypes.BOOL
    user32.GetDC.argtypes = [ctypes.c_void_p]
    user32.GetDC.restype = ctypes.c_void_p
    user32.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    user32.ReleaseDC.restype = ctypes.c_int
    gdi32.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
    gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
    gdi32.DeleteDC.argtypes = [ctypes.c_void_p]
    gdi32.DeleteDC.restype = wintypes.BOOL
    gdi32.CreateDIBSection.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(_BitmapInfoHeader),
        ctypes.c_uint,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.c_void_p,
        ctypes.c_uint,
    ]
    gdi32.CreateDIBSection.restype = ctypes.c_void_p
    gdi32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    gdi32.SelectObject.restype = ctypes.c_void_p
    gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
    gdi32.DeleteObject.restype = wintypes.BOOL
    gdi32.PatBlt.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
    gdi32.PatBlt.restype = wintypes.BOOL
    gdi32.GetObjectW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
    gdi32.GetObjectW.restype = ctypes.c_int
    return user32, gdi32


def _render_cursor(
    user32: ctypes.WinDLL, gdi32: ctypes.WinDLL, hcursor: int
) -> tuple[np.ndarray, int, int] | None:
    """Render the cursor into a BGRA bitmap aligned to its hotspot."""
    icon = _IconInfo()
    if not user32.GetIconInfo(hcursor, ctypes.byref(icon)):
        return None
    try:
        hotspot_x, hotspot_y = int(icon.xHotspot), int(icon.yHotspot)
        hbm = icon.hbmColor or icon.hbmMask
        bitmap = _Bitmap()
        if not hbm or not gdi32.GetObjectW(hbm, ctypes.sizeof(_Bitmap), ctypes.byref(bitmap)):
            return None
        width, height = int(bitmap.bmWidth), int(bitmap.bmHeight)
        if not icon.hbmColor:
            # Monochrome cursors store AND and XOR masks stacked vertically.
            height //= 2
        if width <= 0 or height <= 0 or width > _MAX_CURSOR or height > _MAX_CURSOR:
            return None
        screen_dc = user32.GetDC(None)
        if not screen_dc:
            return None
        mem_dc = gdi32.CreateCompatibleDC(screen_dc)
        try:
            header = _BitmapInfoHeader()
            header.biSize = ctypes.sizeof(_BitmapInfoHeader)
            header.biWidth = width
            header.biHeight = -height  # top-down rows
            header.biPlanes = 1
            header.biBitCount = 32
            header.biCompression = _BI_RGB
            bits = ctypes.c_void_p()
            dib = gdi32.CreateDIBSection(
                mem_dc, ctypes.byref(header), DIB_RGB_COLORS, ctypes.byref(bits), None, 0
            )
            if not dib or not bits.value:
                return None
            previous = gdi32.SelectObject(mem_dc, dib)
            gdi32.PatBlt(mem_dc, 0, 0, width, height, BLACKNESS)
            # Draw the cursor at its natural position so the full bitmap is kept.
            # The hotspot is stored and applied when compositing, so nothing is
            # clipped (drawing at -hotspot would cut off parts of the cursor).
            user32.DrawIconEx(mem_dc, 0, 0, hcursor, 0, 0, 0, None, DI_NORMAL)
            gdi32.SelectObject(mem_dc, previous)
            buffer = (ctypes.c_uint8 * (width * height * 4)).from_address(bits.value)
            image = np.frombuffer(buffer, dtype=np.uint8).reshape(height, width, 4).copy()
            gdi32.DeleteObject(dib)
        finally:
            gdi32.DeleteDC(mem_dc)
            user32.ReleaseDC(None, screen_dc)
        _fix_alpha(image)
        return image, hotspot_x, hotspot_y
    finally:
        if icon.hbmColor:
            gdi32.DeleteObject(icon.hbmColor)
        if icon.hbmMask:
            gdi32.DeleteObject(icon.hbmMask)


def _fix_alpha(image: np.ndarray) -> None:
    """Normalize alpha and RGB of a cursor bitmap rendered by GDI.

    DrawIconEx alpha-blends the cursor against a black background, which
    leaves premultiplied RGB; un-premultiply it. When GDI wrote no alpha at
    all (legacy cursors), derive alpha from the RGB content.
    """
    alpha = image[:, :, 3]
    if not alpha.any():
        alpha[:] = np.where(image[:, :, :3].any(axis=2), 255, 0)
        return
    rgb = image[:, :, :3].astype(np.float32)
    opaque = alpha > 0
    if opaque.any():
        rgb[opaque] = np.minimum(255.0, rgb[opaque] * (255.0 / alpha[opaque, None]))
        image[:, :, :3] = rgb.astype(np.uint8)


def _blend(frame: np.ndarray, image: np.ndarray, x: int, y: int) -> None:
    """Alpha-composite `image` (BGRA) into `frame` (BGRA) at (x, y)."""
    ih, iw = image.shape[:2]
    fh, fw = frame.shape[:2]
    if x >= fw or y >= fh or x + iw <= 0 or y + ih <= 0:
        return
    start_x, start_y = max(0, -x), max(0, -y)
    end_x, end_y = min(iw, fw - x), min(ih, fh - y)
    if end_x <= start_x or end_y <= start_y:
        return
    target = frame[y + start_y : y + end_y, x + start_x : x + end_x]
    cursor = image[start_y:end_y, start_x:end_x]
    alpha = cursor[:, :, 3:4].astype(np.float32) / 255.0
    foreground = cursor[:, :, :3].astype(np.float32)
    background = target[:, :, :3].astype(np.float32)
    target[:, :, :3] = (foreground * alpha + background * (1.0 - alpha)).astype(np.uint8)


class CursorOverlay:
    """Draws the live Windows cursor onto captured BGRA frames."""

    def __init__(self) -> None:
        self._api = _load_win_api()
        self._cache: dict[int, tuple[np.ndarray, int, int]] = {}
        self._current: tuple[np.ndarray, int, int] | None = None
        self._current_handle: int | None = None

    @property
    def available(self) -> bool:
        return self._api is not None

    def draw(self, frame: np.ndarray, left: int, top: int) -> None:
        """Composite the cursor onto `frame`, which covers (left, top)."""
        if self._api is None:
            return
        user32, gdi32 = self._api
        info = _CursorInfo()
        info.cbSize = ctypes.sizeof(_CursorInfo)
        if not user32.GetCursorInfo(ctypes.byref(info)):
            return
        if not info.flags or not info.hCursor:
            return  # cursor currently hidden
        handle = int(info.hCursor)
        if handle != self._current_handle:
            cached = self._cache.get(handle)
            if cached is None:
                cached = _render_cursor(user32, gdi32, handle)
                if cached is None:
                    return
                if len(self._cache) >= _CACHE_LIMIT:
                    self._cache.clear()
                self._cache[handle] = cached
            self._current = cached
            self._current_handle = handle
        image, hotspot_x, hotspot_y = self._current
        _blend(
            frame,
            image,
            info.ptScreenPos.x - left - hotspot_x,
            info.ptScreenPos.y - top - hotspot_y,
        )
