"""Tests for utils/recorder.py — screen recording utility."""
import time
import pytest

from utils.recorder import Recorder


class TestRecorderStart:
    def test_start_returns_string_id(self):
        rec = Recorder(interval=0.5)
        rec_id = rec.start()
        assert isinstance(rec_id, str)
        assert len(rec_id) > 0
        rec.stop(rec_id)

    def test_stop_returns_dict_with_expected_keys(self):
        rec = Recorder(interval=0.5)
        rec_id = rec.start()
        time.sleep(1.5)
        result = rec.stop(rec_id)
        assert result is not None
        assert "total_frames" in result
        assert "duration" in result

    def test_stop_duration_at_least_one_second(self):
        rec = Recorder(interval=0.5)
        rec_id = rec.start()
        time.sleep(1.5)
        result = rec.stop(rec_id)
        assert result["duration"] >= 1.0


class TestRecorderGetFrames:
    def test_get_frames_returns_dict_with_frames_key(self):
        rec = Recorder(interval=0.3)
        rec_id = rec.start()
        time.sleep(0.7)
        result = rec.get_frames(rec_id)
        assert isinstance(result, dict)
        assert "frames" in result
        rec.stop(rec_id)

    def test_get_frames_returns_frame_count(self):
        rec = Recorder(interval=0.3)
        rec_id = rec.start()
        time.sleep(0.7)
        result = rec.get_frames(rec_id)
        assert "frame_count" in result
        rec.stop(rec_id)

    def test_get_frames_returns_elapsed(self):
        rec = Recorder(interval=0.3)
        rec_id = rec.start()
        time.sleep(0.7)
        result = rec.get_frames(rec_id)
        assert "elapsed" in result
        assert result["elapsed"] >= 0.0
        rec.stop(rec_id)

    def test_get_frames_clears_buffer_on_second_call(self):
        rec = Recorder(interval=0.3)
        rec_id = rec.start()
        time.sleep(0.7)
        first = rec.get_frames(rec_id)
        second = rec.get_frames(rec_id)
        # After clearing, second call should have fewer or equal frames
        assert len(second["frames"]) <= len(first["frames"])
        rec.stop(rec_id)


class TestRecorderStopInvalid:
    def test_stop_nonexistent_id_returns_none(self):
        rec = Recorder()
        result = rec.stop("nonexistent")
        assert result is None

    def test_stop_bad_id_does_not_raise(self):
        rec = Recorder()
        try:
            result = rec.stop("bad-id-xyz")
            assert result is None
        except Exception as exc:
            pytest.fail(f"stop() raised an unexpected exception: {exc}")
