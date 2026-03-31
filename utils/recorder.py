"""Screen recording utility — captures periodic screenshots, stores only changed frames."""
import base64
import io
import threading
import time
import uuid
from typing import Optional

import numpy as np
from PIL import ImageGrab, Image


def _image_to_base64(img: Image.Image) -> str:
    """Convert a PIL Image to a base64-encoded PNG string."""
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _images_differ(img1: Image.Image, img2: Image.Image, threshold: float = 0.02) -> bool:
    """Return True if more than `threshold` fraction of pixels differ between two images."""
    arr1 = np.array(img1.convert("RGB"))
    arr2 = np.array(img2.convert("RGB"))
    if arr1.shape != arr2.shape:
        return True
    diff = np.any(arr1 != arr2, axis=-1)
    changed_fraction = diff.sum() / diff.size
    return changed_fraction > threshold


def _grab(region: Optional[dict]) -> Image.Image:
    """Grab a screenshot, optionally restricted to a region dict {x, y, width, height}."""
    if region:
        bbox = (
            region["x"],
            region["y"],
            region["x"] + region["width"],
            region["y"] + region["height"],
        )
        return ImageGrab.grab(bbox=bbox)
    return ImageGrab.grab()


class Recorder:
    """Captures periodic screenshots and stores only frames where the screen changed."""

    def __init__(self, interval: float = 5.0, region: Optional[dict] = None):
        self._interval = interval
        self._default_region = region
        # Maps recording_id -> recording state dict
        self._recordings: dict[str, dict] = {}

    def start(self, region: Optional[dict] = None) -> str:
        """Start a new recording session. Returns the recording ID."""
        rec_id = str(uuid.uuid4())[:8]
        stop_event = threading.Event()
        state = {
            "frames": [],        # all stored frames
            "read_index": 0,     # index of next unread frame
            "start_time": time.time(),
            "stop_event": stop_event,
            "thread": None,
        }
        self._recordings[rec_id] = state

        capture_region = region if region is not None else self._default_region
        thread = threading.Thread(
            target=self._capture_loop,
            args=(rec_id, capture_region),
            daemon=True,
        )
        state["thread"] = thread
        thread.start()
        return rec_id

    def _capture_loop(self, rec_id: str, region: Optional[dict]) -> None:
        """Background thread: captures frames at the configured interval."""
        state = self._recordings[rec_id]
        stop_event: threading.Event = state["stop_event"]
        last_img: Optional[Image.Image] = None

        while not stop_event.is_set():
            try:
                img = _grab(region)
                if last_img is None or _images_differ(last_img, img):
                    frame = {
                        "timestamp": time.time(),
                        "image": _image_to_base64(img),
                    }
                    state["frames"].append(frame)
                    last_img = img
            except Exception:
                pass  # Never crash the daemon thread

            # Sleep in small increments so stop_event is checked promptly
            stop_event.wait(timeout=self._interval)

    def get_frames(self, rec_id: str) -> dict:
        """Return new frames captured since the last call. Advances the read pointer."""
        state = self._recordings.get(rec_id)
        if state is None:
            return {"frames": [], "frame_count": 0, "elapsed": 0.0}

        all_frames = state["frames"]
        read_from = state["read_index"]
        new_frames = list(all_frames[read_from:])
        state["read_index"] = len(all_frames)

        elapsed = time.time() - state["start_time"]
        return {
            "frames": new_frames,
            "frame_count": len(new_frames),
            "elapsed": elapsed,
        }

    def stop(self, rec_id: str) -> Optional[dict]:
        """Stop a recording and return summary. Returns None for unknown IDs."""
        state = self._recordings.get(rec_id)
        if state is None:
            return None

        state["stop_event"].set()
        thread: threading.Thread = state["thread"]
        if thread is not None:
            thread.join(timeout=self._interval + 2.0)

        duration = time.time() - state["start_time"]
        total_frames = len(state["frames"])

        del self._recordings[rec_id]
        return {
            "total_frames": total_frames,
            "duration": duration,
        }
