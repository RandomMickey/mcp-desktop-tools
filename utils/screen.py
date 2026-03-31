"""Screenshot capture utilities using PIL and pywinauto."""
import base64
import io

from PIL import ImageGrab


def capture_screen(region=None):
    """Capture full screen or a specific region. Returns base64-encoded PNG.

    Args:
        region: Optional dict with keys x, y, width, height. If None, captures
                the full screen.

    Returns:
        Base64-encoded PNG string.
    """
    if region is not None:
        x = region["x"]
        y = region["y"]
        w = region["width"]
        h = region["height"]
        bbox = (x, y, x + w, y + h)
        img = ImageGrab.grab(bbox=bbox)
    else:
        img = ImageGrab.grab()

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def capture_window(title):
    """Capture a specific window by title substring. Returns base64 PNG or None.

    Args:
        title: Substring to match against window titles (case-insensitive).

    Returns:
        Base64-encoded PNG string, or None if no matching window is found.
    """
    try:
        from pywinauto import Desktop

        desktop = Desktop(backend="uia")
        windows = desktop.windows()
        match = None
        title_lower = title.lower()
        for w in windows:
            try:
                if title_lower in w.window_text().lower():
                    match = w
                    break
            except Exception:
                continue

        if match is None:
            return None

        rect = match.rectangle()
        bbox = (rect.left, rect.top, rect.right, rect.bottom)
        img = ImageGrab.grab(bbox=bbox)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("ascii")

    except Exception:
        return None
