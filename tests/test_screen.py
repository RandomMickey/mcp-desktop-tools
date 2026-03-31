"""Tests for utils/screen.py — screenshot capture utility."""
import base64
import pytest

from utils.screen import capture_screen, capture_window

PNG_HEADER = b"\x89PNG\r\n\x1a\n"


def _decode_png_bytes(b64_string):
    """Decode a base64 string and return the raw bytes."""
    return base64.b64decode(b64_string)


class TestCaptureScreen:
    def test_full_screen_returns_base64_png(self):
        result = capture_screen()
        assert result is not None
        raw = _decode_png_bytes(result)
        assert raw[:8] == PNG_HEADER, "Result is not a valid PNG"

    def test_region_capture_returns_base64_png(self):
        region = {"x": 0, "y": 0, "width": 100, "height": 100}
        result = capture_screen(region=region)
        assert result is not None
        raw = _decode_png_bytes(result)
        assert raw[:8] == PNG_HEADER, "Region capture is not a valid PNG"

    def test_region_result_is_string(self):
        region = {"x": 0, "y": 0, "width": 200, "height": 200}
        result = capture_screen(region=region)
        assert isinstance(result, str)

    def test_full_screen_result_is_string(self):
        result = capture_screen()
        assert isinstance(result, str)


class TestCaptureWindow:
    def test_nonexistent_window_returns_none(self):
        result = capture_window("NONEXISTENT_WINDOW_12345")
        assert result is None

    def test_returns_none_not_raises_for_missing_window(self):
        # Should not raise any exception
        try:
            result = capture_window("ZZZNEVER_EXISTS_WINDOW_XYZ")
            assert result is None
        except Exception as exc:
            pytest.fail(f"capture_window raised an unexpected exception: {exc}")
