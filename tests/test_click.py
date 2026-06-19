"""Click executor tests."""

from src.click.executor import ClickConfig, ClickExecutor


def test_duplicate_click_blocked():
    exe = ClickExecutor(ClickConfig(cooldown_ms=0, duplicate_radius_px=30))
    ok1, _ = exe.click(100, 100, 0.9, dry_run=True)
    ok2, msg2 = exe.click(105, 105, 0.9, dry_run=True)
    assert ok1 is True
    assert ok2 is False
    assert "duplicate" in msg2


def test_low_confidence_blocked():
    exe = ClickExecutor(ClickConfig(confidence_min=0.8))
    ok, msg = exe.click(50, 50, 0.5, dry_run=True)
    assert ok is False
    assert "confidence" in msg
