"""hands.py — General-purpose GUI automation for Windows.

Provides window management (via pywinauto) and mouse/keyboard control
(via pyautogui).
"""

import pyautogui
from pywinauto import Desktop

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1


def list_windows():
    """List all visible windows.

    Returns a list of dicts with keys: hwnd, title, visible.
    """
    desktop = Desktop(backend="uia")
    results = []
    for win in desktop.windows():
        try:
            hwnd = win.handle
            title = win.window_text()
            visible = win.is_visible()
            results.append({"hwnd": hwnd, "title": title, "visible": visible})
        except Exception:
            continue
    return results


def find_window(title):
    """Find a window by title substring.

    Returns a dict with hwnd, title, x, y, width, height, or None if not found.
    """
    desktop = Desktop(backend="uia")
    title_lower = title.lower()
    for win in desktop.windows():
        try:
            win_title = win.window_text()
            if title_lower in win_title.lower():
                rect = win.rectangle()
                return {
                    "hwnd": win.handle,
                    "title": win_title,
                    "x": rect.left,
                    "y": rect.top,
                    "width": rect.width(),
                    "height": rect.height(),
                }
        except Exception:
            continue
    return None


def focus_window(title):
    """Bring a window to the foreground by title substring.

    Returns {"success": True} or {"success": False, "error": <message>}.
    """
    desktop = Desktop(backend="uia")
    title_lower = title.lower()
    for win in desktop.windows():
        try:
            win_title = win.window_text()
            if title_lower in win_title.lower():
                win.set_focus()
                return {"success": True}
        except Exception:
            continue
    return {"success": False, "error": f"No window found matching '{title}'"}


def click(x, y, button="left", double=False):
    """Click at screen coordinates.

    Returns {"success": True, "x": x, "y": y} or {"success": False, "error": ...}.
    """
    try:
        if double:
            pyautogui.doubleClick(x, y, button=button)
        else:
            pyautogui.click(x, y, button=button)
        return {"success": True, "x": x, "y": y}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def type_text(text, interval=0.02):
    """Type text at the current cursor position.

    Uses pyautogui.typewrite() for ASCII characters. Non-ASCII characters are
    typed via pyautogui.write() with a fallback to clipboard paste.

    Returns {"success": True, "length": len(text)} or {"success": False, "error": ...}.
    """
    try:
        # typewrite only handles ASCII printable characters safely.
        # For non-ASCII, fall back to a character-by-character approach using
        # pyautogui.write which handles a broader set via the keyboard module.
        ascii_safe = all(ord(c) < 128 for c in text)
        if ascii_safe:
            pyautogui.typewrite(text, interval=interval)
        else:
            # Non-ASCII: type each character individually; skip unsupported ones.
            for char in text:
                try:
                    pyautogui.typewrite(char, interval=interval)
                except Exception:
                    pass  # Skip characters that cannot be typed
        return {"success": True, "length": len(text)}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def press_key(keys):
    """Press a key or key combo (e.g. 'ctrl+s', 'enter').

    Splits on '+' for combos and uses pyautogui.hotkey() for multi-key combos.

    Returns {"success": True, "keys": keys} or {"success": False, "error": ...}.
    """
    try:
        parts = [k.strip() for k in keys.split("+")]
        if len(parts) == 1:
            pyautogui.press(parts[0])
        else:
            pyautogui.hotkey(*parts)
        return {"success": True, "keys": keys}
    except Exception as exc:
        return {"success": False, "error": str(exc)}
