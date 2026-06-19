"""Safe click execution with cooldown and duplicate prevention."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import List, Optional, Tuple

import pyautogui

logger = logging.getLogger(__name__)

# Safety: fail-safe moves mouse to corner to abort
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05


@dataclass
class ClickConfig:
    cooldown_ms: int = 500
    max_clicks_per_minute: int = 30
    duplicate_radius_px: int = 20
    confidence_min: float = 0.75


@dataclass
class ClickRecord:
    x: int
    y: int
    confidence: float
    timestamp: float


class ClickExecutor:
    """Executes clicks with rate limiting and duplicate detection."""

    def __init__(self, config: Optional[ClickConfig] = None):
        self.config = config or ClickConfig()
        self._history: List[ClickRecord] = []
        self._last_click_time = 0.0

    def _prune_history(self, now: float) -> None:
        cutoff = now - 60.0
        self._history = [r for r in self._history if r.timestamp >= cutoff]

    def _is_duplicate(self, x: int, y: int) -> bool:
        r = self.config.duplicate_radius_px
        for rec in self._history[-10:]:
            if abs(rec.x - x) <= r and abs(rec.y - y) <= r:
                return True
        return False

    def can_click(self, x: int, y: int, confidence: float) -> Tuple[bool, str]:
        now = time.time()
        self._prune_history(now)

        if confidence < self.config.confidence_min:
            return False, f"confidence {confidence:.2f} below threshold"

        if now - self._last_click_time < self.config.cooldown_ms / 1000.0:
            return False, "cooldown active"

        if len(self._history) >= self.config.max_clicks_per_minute:
            return False, "rate limit exceeded"

        if self._is_duplicate(x, y):
            return False, "duplicate click suppressed"

        return True, "ok"

    def click(
        self,
        x: int,
        y: int,
        confidence: float,
        *,
        dry_run: bool = False,
        retries: int = 2,
    ) -> Tuple[bool, str]:
        allowed, reason = self.can_click(x, y, confidence)
        if not allowed:
            logger.info("Click blocked: %s at (%d, %d)", reason, x, y)
            return False, reason

        for attempt in range(retries + 1):
            try:
                if dry_run:
                    logger.info("[DRY RUN] click at (%d, %d) conf=%.2f", x, y, confidence)
                else:
                    pyautogui.click(x, y)
                now = time.time()
                self._last_click_time = now
                self._history.append(ClickRecord(x, y, confidence, now))
                return True, "clicked"
            except pyautogui.FailSafeException:
                return False, "fail-safe triggered (mouse in corner)"
            except Exception as exc:
                logger.warning("Click attempt %d failed: %s", attempt + 1, exc)
                time.sleep(0.1)

        return False, "max retries exceeded"
