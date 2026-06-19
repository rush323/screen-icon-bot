"""Safety mechanisms: emergency stop, rollback, misclick recovery."""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Callable, List, Optional

logger = logging.getLogger(__name__)


class BotState(Enum):
    IDLE = auto()
    RUNNING = auto()
    PAUSED = auto()
    EMERGENCY_STOP = auto()
    RECOVERING = auto()


@dataclass
class SafetyConfig:
    max_consecutive_failures: int = 3
    rollback_on_low_confidence: bool = True
    pause_after_misclick_ms: int = 2000
    emergency_stop_key: str = "f12"


@dataclass
class ActionLog:
    action: str
    detail: str
    timestamp: float = field(default_factory=time.time)


class SafetyController:
    """
    Monitors bot health and triggers stop/recovery.

    Rollback heuristics:
    - Immediate stop on emergency key or remote stop command
    - Pause after low-confidence click or consecutive failures
    - Optional ESC key press as recovery (undo dialog heuristic)
    """

    def __init__(
        self,
        config: Optional[SafetyConfig] = None,
        on_state_change: Optional[Callable[[BotState], None]] = None,
    ):
        self.config = config or SafetyConfig()
        self.state = BotState.IDLE
        self.consecutive_failures = 0
        self.action_log: List[ActionLog] = []
        self._on_state_change = on_state_change
        self._listener_thread: Optional[threading.Thread] = None
        self._stop_listener = threading.Event()

    def _set_state(self, state: BotState) -> None:
        self.state = state
        logger.info("Safety state -> %s", state.name)
        if self._on_state_change:
            self._on_state_change(state)

    def log(self, action: str, detail: str) -> None:
        entry = ActionLog(action=action, detail=detail)
        self.action_log.append(entry)
        if len(self.action_log) > 200:
            self.action_log = self.action_log[-200:]

    def start(self) -> None:
        self._set_state(BotState.RUNNING)
        self._start_hotkey_listener()

    def pause(self, reason: str) -> None:
        self.log("pause", reason)
        self._set_state(BotState.PAUSED)

    def resume(self) -> None:
        if self.state != BotState.EMERGENCY_STOP:
            self.consecutive_failures = 0
            self._set_state(BotState.RUNNING)

    def emergency_stop(self, reason: str = "manual") -> None:
        self.log("emergency_stop", reason)
        self._set_state(BotState.EMERGENCY_STOP)

    def record_success(self) -> None:
        self.consecutive_failures = 0

    def record_failure(self, reason: str) -> None:
        self.consecutive_failures += 1
        self.log("failure", reason)
        if self.consecutive_failures >= self.config.max_consecutive_failures:
            self.emergency_stop(f"{self.consecutive_failures} consecutive failures")

    def handle_misclick(self, confidence: float, threshold: float) -> None:
        """Heuristic rollback after suspected misclick."""
        self.log("misclick_suspected", f"conf={confidence:.2f}")
        self._set_state(BotState.RECOVERING)
        try:
            import pyautogui

            # Heuristic: press ESC to dismiss accidental dialogs
            pyautogui.press("escape")
            time.sleep(0.2)
            if self.config.rollback_on_low_confidence and confidence < threshold:
                pyautogui.hotkey("alt", "left")  # browser/app back heuristic
        except Exception as exc:
            logger.warning("Rollback action failed: %s", exc)
        finally:
            time.sleep(self.config.pause_after_misclick_ms / 1000.0)
            if self.state == BotState.RECOVERING:
                self._set_state(BotState.PAUSED)

    def is_operational(self) -> bool:
        return self.state == BotState.RUNNING

    def _start_hotkey_listener(self) -> None:
        try:
            from pynput import keyboard
        except ImportError:
            logger.warning("pynput not available; hotkey listener disabled")
            return

        key_name = self.config.emergency_stop_key.lower()

        def on_press(key):
            try:
                k = getattr(key, "name", None) or str(key).replace("Key.", "").lower()
                if k == key_name:
                    self.emergency_stop("hotkey")
            except Exception:
                pass

        def run():
            with keyboard.Listener(on_press=on_press) as listener:
                self._stop_listener.wait()
                listener.stop()

        self._stop_listener.clear()
        self._listener_thread = threading.Thread(target=run, daemon=True)
        self._listener_thread.start()

    def shutdown(self) -> None:
        self._stop_listener.set()
