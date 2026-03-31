"""Tests for server.py — FastMCP Desktop Tools server."""
import asyncio
import pytest
import sys
import os

# Ensure project root is on path so `import server` resolves correctly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server


EXPECTED_TOOLS = {
    "take_screenshot",
    "screenshot_window",
    "click_at",
    "type_at_cursor",
    "press",
    "get_windows",
    "get_window",
    "activate_window",
    "start_recording",
    "get_recording",
    "stop_recording",
    "say",
}


class TestServerSetup:
    def test_mcp_instance_is_not_none(self):
        """server.mcp must be a FastMCP instance."""
        assert server.mcp is not None

    def test_all_12_tools_registered(self):
        """All 12 expected tool names must be registered with the MCP server."""
        tools = asyncio.run(server.mcp.list_tools())
        registered_names = {t.name for t in tools}
        missing = EXPECTED_TOOLS - registered_names
        assert not missing, f"Missing tools: {missing}"

    def test_no_extra_tools(self):
        """No unexpected tools should be registered beyond the 12 specified."""
        tools = asyncio.run(server.mcp.list_tools())
        registered_names = {t.name for t in tools}
        extra = registered_names - EXPECTED_TOOLS
        assert not extra, f"Unexpected extra tools: {extra}"

    def test_tool_count_is_12(self):
        """Exactly 12 tools must be registered."""
        tools = asyncio.run(server.mcp.list_tools())
        assert len(tools) == 12, f"Expected 12 tools, got {len(tools)}"

    def test_all_tools_have_descriptions(self):
        """Every tool must have a non-empty description (docstring)."""
        tools = asyncio.run(server.mcp.list_tools())
        for tool in tools:
            assert tool.description, f"Tool '{tool.name}' has no description"
            assert len(tool.description.strip()) > 0, (
                f"Tool '{tool.name}' has an empty description"
            )


class TestScreenshotTools:
    def test_take_screenshot_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "take_screenshot" in names

    def test_screenshot_window_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "screenshot_window" in names


class TestHandsTools:
    def test_click_at_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "click_at" in names

    def test_type_at_cursor_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "type_at_cursor" in names

    def test_press_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "press" in names

    def test_get_windows_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "get_windows" in names

    def test_get_window_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "get_window" in names

    def test_activate_window_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "activate_window" in names


class TestRecordingTools:
    def test_start_recording_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "start_recording" in names

    def test_get_recording_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "get_recording" in names

    def test_stop_recording_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "stop_recording" in names


class TestVoiceTools:
    def test_say_registered(self):
        tools = asyncio.run(server.mcp.list_tools())
        names = {t.name for t in tools}
        assert "say" in names
