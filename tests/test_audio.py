"""Tests for utils/audio.py — audio lock and TTS utilities."""
import os
import tempfile
import threading
import time

import pytest

from utils.audio import AudioLock, tts_to_file


class TestAudioLock:
    def test_acquire_and_release(self):
        lock = AudioLock()
        result = lock.acquire(timeout=2)
        assert result is True
        lock.release()

    def test_context_manager(self):
        lock = AudioLock()
        with lock:
            # Inside the context the lock is held — a second lock with
            # timeout=0 should fail to acquire.
            lock2 = AudioLock()
            assert lock2.acquire(timeout=0) is False

    def test_second_lock_blocks_while_first_held(self):
        lock1 = AudioLock()
        lock2 = AudioLock()

        acquired1 = lock1.acquire(timeout=2)
        assert acquired1 is True

        # lock2 should not be able to acquire while lock1 is held
        acquired2 = lock2.acquire(timeout=0)
        assert acquired2 is False

        # after lock1 releases, lock2 should succeed
        lock1.release()
        acquired2_retry = lock2.acquire(timeout=2)
        assert acquired2_retry is True
        lock2.release()

    def test_second_lock_succeeds_after_first_released(self):
        """Threaded variant: second thread waits, then succeeds after release."""
        lock1 = AudioLock()
        lock2 = AudioLock()
        results = {}

        lock1.acquire(timeout=2)

        def try_acquire():
            results["acquired"] = lock2.acquire(timeout=3)

        t = threading.Thread(target=try_acquire)
        t.start()

        time.sleep(0.1)  # give thread time to start blocking
        lock1.release()
        t.join(timeout=5)

        assert results.get("acquired") is True
        lock2.release()

    def test_release_without_acquire_does_not_raise(self):
        lock = AudioLock()
        # Should not raise even if not acquired
        try:
            lock.release()
        except Exception as exc:
            pytest.fail(f"release() raised unexpectedly: {exc}")


class TestTtsToFile:
    def test_creates_nonempty_mp3(self, tmp_path):
        output_path = str(tmp_path / "hello.mp3")
        result = tts_to_file("Hello world", output_path)

        assert result["success"] is True
        assert result["path"] == output_path
        assert os.path.exists(output_path)
        assert os.path.getsize(output_path) > 0

    def test_returns_success_dict_keys(self, tmp_path):
        output_path = str(tmp_path / "test.mp3")
        result = tts_to_file("Test", output_path)

        assert "success" in result
        assert "path" in result

    def test_custom_voice(self, tmp_path):
        output_path = str(tmp_path / "voice_test.mp3")
        result = tts_to_file("Hi there", output_path, voice="en-US-GuyNeural")

        assert result["success"] is True
        assert os.path.getsize(output_path) > 0

    def test_error_dict_on_bad_voice(self, tmp_path):
        output_path = str(tmp_path / "bad.mp3")
        result = tts_to_file("Hello", output_path, voice="xx-XX-FakeVoice")

        # Should return success: False with an error key, not raise
        assert result["success"] is False
        assert "error" in result
