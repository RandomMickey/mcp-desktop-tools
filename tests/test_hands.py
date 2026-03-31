"""Tests for utils/hands.py — GUI automation utility."""
import pytest

from utils.hands import list_windows, find_window


class TestListWindows:
    def test_returns_nonempty_list(self):
        result = list_windows()
        assert isinstance(result, list)
        assert len(result) > 0, "Expected at least one visible window"

    def test_entries_have_title_key(self):
        result = list_windows()
        for entry in result:
            assert "title" in entry, f"Entry missing 'title': {entry}"

    def test_entries_have_hwnd_key(self):
        result = list_windows()
        for entry in result:
            assert "hwnd" in entry, f"Entry missing 'hwnd': {entry}"

    def test_entries_have_visible_key(self):
        result = list_windows()
        for entry in result:
            assert "visible" in entry, f"Entry missing 'visible': {entry}"


class TestFindWindow:
    def test_nonexistent_window_returns_none(self):
        result = find_window("NONEXISTENT_WINDOW_12345")
        assert result is None

    def test_nonexistent_does_not_raise(self):
        try:
            result = find_window("ZZZNEVER_EXISTS_WINDOW_XYZ")
            assert result is None
        except Exception as exc:
            pytest.fail(f"find_window raised an unexpected exception: {exc}")
