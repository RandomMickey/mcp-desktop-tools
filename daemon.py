"""Voice daemon -- wake word -> record -> transcribe -> Claude -> speak.

Standalone background service. Start manually or on boot.
NOT an MCP server.

Usage:
    py daemon.py [--model base.en] [--voice en-US-AriaNeural]
"""

import argparse
import logging
import os
import re
import subprocess
import sys
import tempfile
import time

import numpy as np
import sounddevice as sd

from utils.audio import AudioLock, record_audio, save_wav, speak

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Model loading
# ──────────────────────────────────────────────────────────────────────────────


def load_wake_word_model():
    """Load openwakeword model. Returns Model instance."""
    from openwakeword.model import Model

    log.info("Loading openwakeword model (hey_mycroft / hey_jarvis)…")
    # openwakeword ships built-in models; "hey_mycroft" is the closest to
    # "hey claude" phonetically. Pass wakeword_models=[] to use all built-ins.
    model = Model(inference_framework="onnx")
    log.info("Wake word model loaded.")
    return model


def load_whisper_model(model_name="base.en"):
    """Load Whisper model. Returns whisper model."""
    import whisper

    log.info("Loading Whisper model '%s'…", model_name)
    model = whisper.load_model(model_name)
    log.info("Whisper model loaded.")
    return model


# ──────────────────────────────────────────────────────────────────────────────
# Wake word detection
# ──────────────────────────────────────────────────────────────────────────────

_WAKE_SCORE_THRESHOLD = 0.5


def listen_for_wake_word(oww_model, samplerate=16000, chunk_ms=80):
    """Block until wake word detected. Returns True.

    Streams 80 ms chunks from the default mic into openwakeword.predict().
    Triggers when any model score exceeds the threshold.
    """
    chunk_size = int(samplerate * chunk_ms / 1000)  # samples per chunk
    detected_event = __import__("threading").Event()

    def callback(indata, frames, time_info, status):
        if detected_event.is_set():
            return
        # openwakeword expects int16 PCM; sounddevice gives int16 when dtype="int16"
        audio_chunk = indata[:, 0] if indata.ndim > 1 else indata.flatten()
        prediction = oww_model.predict(audio_chunk)
        for model_name, score in prediction.items():
            if score > _WAKE_SCORE_THRESHOLD:
                log.info("Wake word detected! (model=%s, score=%.3f)", model_name, score)
                detected_event.set()
                break

    with sd.InputStream(
        samplerate=samplerate,
        channels=1,
        dtype="int16",
        blocksize=chunk_size,
        callback=callback,
    ):
        detected_event.wait()  # blocks indefinitely until detection

    oww_model.reset()
    return True


# ──────────────────────────────────────────────────────────────────────────────
# Transcription
# ──────────────────────────────────────────────────────────────────────────────


def transcribe(whisper_model, audio_path):
    """Transcribe audio file. Returns text string."""
    result = whisper_model.transcribe(audio_path, fp16=False)
    text = result.get("text", "").strip()
    log.info("Transcribed: %r", text)
    return text


# ──────────────────────────────────────────────────────────────────────────────
# Claude integration
# ──────────────────────────────────────────────────────────────────────────────


def pipe_to_claude(text):
    """Send text to Claude Code via subprocess. Returns response string."""
    log.info("Sending to Claude: %r", text)
    try:
        result = subprocess.run(
            ["claude", "--print", "-p", text],
            capture_output=True,
            text=True,
            timeout=120,
        )
        response = result.stdout.strip()
        if result.returncode != 0 and not response:
            stderr = result.stderr.strip()
            log.warning("Claude returned non-zero exit code. stderr: %s", stderr)
            return f"Claude returned an error: {stderr or 'unknown error'}"
        return response
    except subprocess.TimeoutExpired:
        log.error("Claude timed out after 120 seconds.")
        return "Sorry, Claude timed out. Please try again."
    except FileNotFoundError:
        log.error("'claude' command not found. Is Claude Code installed and on PATH?")
        return "Sorry, the Claude command was not found. Please check your installation."


# ──────────────────────────────────────────────────────────────────────────────
# Audio helpers
# ──────────────────────────────────────────────────────────────────────────────


def play_chime():
    """Play a short 800 Hz tone to confirm wake word detection."""
    samplerate = 16000
    duration = 0.25  # seconds
    t = np.linspace(0, duration, int(samplerate * duration), endpoint=False)
    tone = (0.4 * np.sin(2 * np.pi * 800 * t)).astype(np.float32)
    sd.play(tone, samplerate=samplerate)
    sd.wait()


def _strip_markdown(text):
    """Remove common markdown formatting that sounds awkward when spoken."""
    # Remove fenced code blocks
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    # Remove inline code
    text = re.sub(r"`[^`]*`", "", text)
    # Remove bold/italic markers
    text = re.sub(r"\*{1,3}([^*]*)\*{1,3}", r"\1", text)
    # Remove heading markers
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    # Collapse extra whitespace
    text = re.sub(r"\n{2,}", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ──────────────────────────────────────────────────────────────────────────────
# Main loop
# ──────────────────────────────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(
        description="Voice daemon: hey-claude -> record -> transcribe -> Claude -> speak."
    )
    parser.add_argument(
        "--model",
        default="base.en",
        help="Whisper model to use (default: base.en)",
    )
    parser.add_argument(
        "--voice",
        default="en-US-AriaNeural",
        help="Edge TTS voice (default: en-US-AriaNeural)",
    )
    args = parser.parse_args()

    log.info("Starting voice daemon (whisper=%s, voice=%s)", args.model, args.voice)

    # Load models once at startup
    oww_model = load_wake_word_model()
    whisper_model = load_whisper_model(args.model)

    log.info("Ready. Listening for wake word…")

    try:
        while True:
            # ── 1. Block until wake word ──────────────────────────────────
            listen_for_wake_word(oww_model)

            # ── 2. Chime to signal readiness ──────────────────────────────
            play_chime()

            # ── 3. Acquire audio lock, record, save ───────────────────────
            lock = AudioLock()
            if not lock.acquire(timeout=5):
                log.warning("Could not acquire AudioLock — skipping this turn.")
                continue

            tmp_wav = None
            try:
                log.info("Recording…")
                audio_data = record_audio(duration=15, samplerate=16000)

                if audio_data is None or len(audio_data) == 0:
                    log.warning("No audio captured.")
                    lock.release()
                    continue

                # Save to temp WAV
                tmp_fd, tmp_wav = tempfile.mkstemp(suffix=".wav")
                os.close(tmp_fd)
                save_wav(audio_data, tmp_wav, samplerate=16000)

                # ── 4. Transcribe (CPU-bound, release lock first) ─────────
                lock.release()
                text = transcribe(whisper_model, tmp_wav)

            finally:
                # Always release the lock in case transcribe raised
                lock.release()
                if tmp_wav and os.path.exists(tmp_wav):
                    try:
                        os.unlink(tmp_wav)
                    except Exception:
                        pass

            if not text:
                log.info("Empty transcription — ignoring.")
                continue

            # ── 5. Send to Claude ─────────────────────────────────────────
            response = pipe_to_claude(text)

            if not response:
                log.info("Empty response from Claude — skipping TTS.")
                continue

            # ── 6. Clean up and speak the response ───────────────────────
            cleaned = _strip_markdown(response)
            spoken = cleaned[:500]  # limit to 500 chars
            if len(cleaned) > 500:
                spoken = cleaned[:497] + "..."

            log.info("Speaking response (%d chars)…", len(spoken))
            speak(spoken, voice=args.voice)

            log.info("Done. Listening for wake word…")

    except KeyboardInterrupt:
        log.info("Interrupted by user — shutting down.")
        sys.exit(0)


if __name__ == "__main__":
    main()
