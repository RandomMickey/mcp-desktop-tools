"""Audio utilities — TTS output, mic recording, and audio device lock."""
import asyncio
import os
import tempfile
import wave

import filelock
import numpy as np
import sounddevice as sd


_LOCK_PATH = os.path.join(tempfile.gettempdir(), "claude_audio.lock")


class AudioLock:
    """File-based mutex for mic/speaker access.

    Prevents the MCP server and voice daemon from colliding on audio devices.
    Uses a filelock so it works across processes.
    """

    def __init__(self):
        self._lock = filelock.FileLock(_LOCK_PATH)
        self._held = False

    def acquire(self, timeout=5) -> bool:
        """Try to acquire the lock. Returns True on success, False on timeout."""
        try:
            self._lock.acquire(timeout=timeout)
            self._held = True
            return True
        except filelock.Timeout:
            return False

    def release(self):
        """Release the lock. Safe to call even if not currently held."""
        if self._held:
            try:
                self._lock.release()
            except Exception:
                pass
            self._held = False

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *args):
        self.release()


def tts_to_file(text, output_path, voice="en-US-AriaNeural") -> dict:
    """Generate TTS audio file using edge-tts.

    Args:
        text: Text to synthesize.
        output_path: Destination file path (MP3).
        voice: Edge TTS voice name.

    Returns:
        {"success": True, "path": output_path} on success, or
        {"success": False, "error": str} on failure.
    """
    try:
        import edge_tts

        async def _generate():
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(output_path)

        asyncio.run(_generate())
        return {"success": True, "path": output_path}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def speak(text, voice="en-US-AriaNeural") -> dict:
    """Speak text aloud.

    Acquires the audio lock, generates a TTS MP3 to a temp file,
    plays it with os.startfile(), waits an estimated duration based on
    word count (~150 ms/word), then releases the lock.

    Args:
        text: Text to speak.
        voice: Edge TTS voice name.

    Returns:
        {"success": True} on success, or {"success": False, "error": str}.
    """
    lock = AudioLock()
    if not lock.acquire(timeout=10):
        return {"success": False, "error": "Could not acquire audio lock within timeout"}

    try:
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".mp3")
        os.close(tmp_fd)

        result = tts_to_file(text, tmp_path, voice=voice)
        if not result["success"]:
            return result

        os.startfile(tmp_path)

        word_count = len(text.split())
        wait_seconds = max(1.0, word_count * 0.15)
        import time
        time.sleep(wait_seconds)

        return {"success": True}
    except Exception as exc:
        return {"success": False, "error": str(exc)}
    finally:
        lock.release()
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


def record_audio(duration=10, samplerate=16000, silence_threshold=500, silence_duration=1.5):
    """Record from mic until silence or max duration.

    Captures audio in 100 ms chunks. Stops recording after
    `silence_duration` consecutive seconds where the RMS amplitude is below
    `silence_threshold`, or after `duration` seconds total.

    Args:
        duration: Maximum recording duration in seconds.
        samplerate: Sample rate in Hz.
        silence_threshold: RMS amplitude below which audio is considered silence.
        silence_duration: Seconds of consecutive silence that triggers stop.

    Returns:
        Numpy float32 array of audio samples, or None on error.
    """
    chunk_size = int(samplerate * 0.1)  # 100 ms chunks
    frames = []
    stop_event = __import__("threading").Event()
    silence_chunks_needed = int(silence_duration / 0.1)
    silence_counter = [0]

    def callback(indata, frame_count, time_info, status):
        frames.append(indata.copy())
        rms = np.sqrt(np.mean(indata.astype(np.float32) ** 2))
        if rms < silence_threshold:
            silence_counter[0] += 1
        else:
            silence_counter[0] = 0
        if silence_counter[0] >= silence_chunks_needed:
            stop_event.set()

    try:
        with sd.InputStream(
            samplerate=samplerate,
            channels=1,
            dtype="int16",
            blocksize=chunk_size,
            callback=callback,
        ):
            stop_event.wait(timeout=duration)

        if not frames:
            return None

        audio = np.concatenate(frames, axis=0).flatten().astype(np.float32)
        return audio
    except Exception:
        return None


def save_wav(audio_data, path, samplerate=16000):
    """Save a numpy audio array to a WAV file.

    Converts float32 samples to int16 before writing.

    Args:
        audio_data: Numpy array of audio samples (float32 or int16).
        path: Destination file path.
        samplerate: Sample rate in Hz.
    """
    if audio_data.dtype != np.int16:
        # Clip to [-1, 1] then scale to int16 range
        clipped = np.clip(audio_data, -1.0, 1.0)
        int16_data = (clipped * 32767).astype(np.int16)
    else:
        int16_data = audio_data

    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 2 bytes = int16
        wf.setframerate(samplerate)
        wf.writeframes(int16_data.tobytes())
