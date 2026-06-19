"""Cross-platform screen capture using MSS."""

from __future__ import annotations

import platform
import time
from dataclasses import dataclass
from typing import Optional, Tuple

import cv2
import mss
import numpy as np


@dataclass
class CaptureConfig:
    monitor_index: int = 1
    region: Optional[Tuple[int, int, int, int]] = None  # x, y, w, h
    fps_target: float = 15.0


class ScreenCapture:
    """OpenCV-compatible screen capture wrapper."""

    def __init__(self, config: Optional[CaptureConfig] = None):
        self.config = config or CaptureConfig()
        self._sct = mss.mss()
        self._last_frame_time = 0.0

    def _monitor_dict(self) -> dict:
        monitors = self._sct.monitors
        idx = min(self.config.monitor_index, len(monitors) - 1)
        base = monitors[idx]
        if self.config.region:
            x, y, w, h = self.config.region
            return {"left": x, "top": y, "width": w, "height": h}
        return base

    def grab(self) -> np.ndarray:
        """Capture one frame as BGR numpy array."""
        if self.config.fps_target > 0:
            interval = 1.0 / self.config.fps_target
            elapsed = time.perf_counter() - self._last_frame_time
            if elapsed < interval:
                time.sleep(interval - elapsed)

        shot = self._sct.grab(self._monitor_dict())
        frame = np.array(shot)
        # MSS returns BGRA
        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
        self._last_frame_time = time.perf_counter()
        return frame

    @staticmethod
    def platform_hint() -> str:
        system = platform.system()
        if system == "Windows":
            return "Using MSS (Windows). For multi-monitor, set monitor_index in config."
        if system == "Linux":
            return "Using MSS (Linux/X11). Wayland may require xdg-desktop-portal or XWayland."
        return f"Using MSS on {system}."

    def close(self) -> None:
        self._sct.close()
