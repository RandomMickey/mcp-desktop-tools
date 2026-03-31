"""
MCP server for Desktop Tools.
Exposes 12 tools for screenshot capture, GUI automation, screen recording,
and text-to-speech via a FastMCP server on stdio transport.

Usage: Launched by Claude Code via .mcp.json (stdio transport).
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastmcp import FastMCP
from utils.screen import capture_screen, capture_window
from utils.hands import list_windows, find_window, focus_window, click, type_text, press_key
from utils.recorder import Recorder
from utils.audio import speak

mcp = FastMCP("Desktop Tools")
_recorder = Recorder()


# ══════════════════════════════════════════════════════
# Screenshot tools
# ══════════════════════════════════════════════════════

@mcp.tool()
def take_screenshot(region: dict = None) -> dict:
    """Capture a screenshot of the full screen or a specific region.

    Returns a base64-encoded PNG image. Use this to see the current state of
    the desktop before performing any GUI automation.

    Args:
        region: Optional bounding box as {"x": int, "y": int, "width": int, "height": int}.
                If omitted, the full screen is captured.

    Returns:
        {"success": True, "image": "<base64 PNG>"} on success, or
        {"success": False, "error": "<message>"} on failure.
    """
    try:
        image = capture_screen(region)
        return {"success": True, "image": image}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool()
def screenshot_window(title: str) -> dict:
    """Capture a screenshot of a specific window matched by title substring.

    Finds the first visible window whose title contains `title` (case-insensitive)
    and captures only that window's bounding rectangle.

    Args:
        title: Substring to match against window titles (case-insensitive).

    Returns:
        {"success": True, "image": "<base64 PNG>"} on success,
        {"success": False, "error": "No window found matching '<title>'"} if no match, or
        {"success": False, "error": "<message>"} on other failure.
    """
    try:
        image = capture_window(title)
        if image is None:
            return {"success": False, "error": f"No window found matching '{title}'"}
        return {"success": True, "image": image}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


# ══════════════════════════════════════════════════════
# Hands (GUI automation) tools
# ══════════════════════════════════════════════════════

@mcp.tool()
def click_at(x: int, y: int, button: str = "left", double: bool = False) -> dict:
    """Click the mouse at the given screen coordinates.

    Moves the mouse to (x, y) and performs a click. Use take_screenshot() first
    to identify the target coordinates.

    Args:
        x: Horizontal screen coordinate in pixels.
        y: Vertical screen coordinate in pixels.
        button: Mouse button to use — "left" (default), "right", or "middle".
        double: If True, performs a double-click instead of a single click.

    Returns:
        {"success": True, "x": x, "y": y} on success, or
        {"success": False, "error": "<message>"} on failure.
    """
    try:
        return click(x, y, button=button, double=double)
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool()
def type_at_cursor(text: str, interval: float = 0.02) -> dict:
    """Type text at the current keyboard cursor position.

    Simulates keypresses for each character. The target input field must already
    be focused — use activate_window() or click_at() first if needed.

    Args:
        text: The string to type. ASCII characters are typed directly; non-ASCII
              characters are handled character-by-character.
        interval: Delay between keystrokes in seconds (default 0.02).

    Returns:
        {"success": True, "length": <char count>} on success, or
        {"success": False, "error": "<message>"} on failure.
    """
    try:
        return type_text(text, interval=interval)
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool()
def press(keys: str) -> dict:
    """Press a key or keyboard shortcut.

    For single keys, pass the key name (e.g. "enter", "tab", "escape", "f5").
    For combos, join keys with "+" (e.g. "ctrl+s", "ctrl+shift+t", "alt+f4").

    Args:
        keys: Key name or combo string (e.g. "enter", "ctrl+c", "ctrl+shift+n").

    Returns:
        {"success": True, "keys": "<keys>"} on success, or
        {"success": False, "error": "<message>"} on failure.
    """
    try:
        return press_key(keys)
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool()
def get_windows() -> dict:
    """List all visible windows currently open on the desktop.

    Returns metadata for every window including its handle, title, and visibility.
    Use this to discover what applications are running before targeting them with
    activate_window() or screenshot_window().

    Returns:
        {"success": True, "windows": [{"hwnd": int, "title": str, "visible": bool}, ...]} on success, or
        {"success": False, "error": "<message>"} on failure.
    """
    try:
        windows = list_windows()
        return {"success": True, "windows": windows}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool()
def get_window(title: str) -> dict:
    """Find a window by title substring and return its position and size.

    Returns geometry (x, y, width, height) of the first window whose title
    contains `title` (case-insensitive). Useful for computing click coordinates
    relative to a window.

    Args:
        title: Substring to match against window titles (case-insensitive).

    Returns:
        {"success": True, "hwnd": int, "title": str, "x": int, "y": int,
         "width": int, "height": int} on success,
        {"success": False, "error": "No window found matching '<title>'"} if no match, or
        {"success": False, "error": "<message>"} on other failure.
    """
    try:
        result = find_window(title)
        if result is None:
            return {"success": False, "error": f"No window found matching '{title}'"}
        return {"success": True, **result}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool()
def activate_window(title: str) -> dict:
    """Bring a window to the foreground and give it keyboard focus.

    Finds the first window whose title contains `title` (case-insensitive) and
    calls SetFocus on it. Use this before type_at_cursor() or press() to ensure
    input goes to the right application.

    Args:
        title: Substring to match against window titles (case-insensitive).

    Returns:
        {"success": True} on success, or
        {"success": False, "error": "<message>"} on failure.
    """
    try:
        return focus_window(title)
    except Exception as exc:
        return {"success": False, "error": str(exc)}


# ══════════════════════════════════════════════════════
# Screen recording tools
# ══════════════════════════════════════════════════════

@mcp.tool()
def start_recording(interval_seconds: float = 5.0, region: dict = None) -> dict:
    """Start a periodic screen recording session.

    Captures a screenshot every `interval_seconds` seconds in a background thread.
    Only frames where the screen changed are stored (diff-based deduplication).
    Returns a recording ID used by get_recording() and stop_recording().

    Args:
        interval_seconds: Seconds between screenshot captures (default 5.0).
        region: Optional bounding box as {"x": int, "y": int, "width": int, "height": int}.
                If omitted, the full screen is captured.

    Returns:
        {"success": True, "recording_id": "<id>"} on success, or
        {"success": False, "error": "<message>"} on failure.
    """
    try:
        rec_id = _recorder.start(region=region)
        return {"success": True, "recording_id": rec_id}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool()
def get_recording(recording_id: str) -> dict:
    """Fetch new frames captured since the last call for a recording session.

    Each call advances the read pointer — frames are only returned once.
    Each frame includes a Unix timestamp and a base64-encoded PNG image.

    Args:
        recording_id: The ID returned by start_recording().

    Returns:
        {"success": True, "frames": [...], "frame_count": int, "elapsed": float} on success, or
        {"success": False, "error": "<message>"} on failure.
    """
    try:
        result = _recorder.get_frames(recording_id)
        return {"success": True, **result}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


@mcp.tool()
def stop_recording(recording_id: str) -> dict:
    """Stop a recording session and return a summary.

    Signals the background capture thread to stop, waits for it to finish,
    and cleans up the recording state. Returns total frame count and duration.

    Args:
        recording_id: The ID returned by start_recording().

    Returns:
        {"success": True, "total_frames": int, "duration": float} on success,
        {"success": False, "error": "Unknown recording ID"} if the ID is not found, or
        {"success": False, "error": "<message>"} on other failure.
    """
    try:
        result = _recorder.stop(recording_id)
        if result is None:
            return {"success": False, "error": "Unknown recording ID"}
        return {"success": True, **result}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


# ══════════════════════════════════════════════════════
# Voice tools
# ══════════════════════════════════════════════════════

@mcp.tool()
def say(text: str, voice: str = "en-US-AriaNeural") -> dict:
    """Speak text aloud using text-to-speech.

    Generates speech from `text` using the Microsoft Edge TTS engine, saves it
    to a temp MP3 file, and plays it through the system default audio output.
    Blocks until playback is estimated to be complete (approx. 150 ms per word).

    Args:
        text: The text to speak.
        voice: Edge TTS voice name (default "en-US-AriaNeural"). Other options
               include "en-US-GuyNeural", "en-GB-SoniaNeural", etc.

    Returns:
        {"success": True} on success, or
        {"success": False, "error": "<message>"} on failure.
    """
    try:
        return speak(text, voice=voice)
    except Exception as exc:
        return {"success": False, "error": str(exc)}


if __name__ == "__main__":
    mcp.run()
