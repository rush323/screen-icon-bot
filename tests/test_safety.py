"""Safety controller tests."""

from src.safety.controller import BotState, SafetyController, SafetyConfig


def test_emergency_stop():
    ctrl = SafetyController(SafetyConfig(max_consecutive_failures=2))
    ctrl.start()
    assert ctrl.is_operational()
    ctrl.emergency_stop("test")
    assert ctrl.state == BotState.EMERGENCY_STOP
    assert not ctrl.is_operational()


def test_consecutive_failures_trigger_stop():
    ctrl = SafetyController(SafetyConfig(max_consecutive_failures=3))
    ctrl.start()
    ctrl.record_failure("a")
    ctrl.record_failure("b")
    assert ctrl.is_operational()
    ctrl.record_failure("c")
    assert ctrl.state == BotState.EMERGENCY_STOP


def test_action_log():
    ctrl = SafetyController()
    ctrl.log("test", "detail")
    assert len(ctrl.action_log) == 1
