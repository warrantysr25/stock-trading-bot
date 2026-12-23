from decimal import Decimal

import pytest

import bot


def test_moving_average_requires_full_window():
    assert bot.moving_average([1, 2, 3], 4) is None
    assert bot.moving_average([1, 2, 3, 4], 2) == 3.5


def test_moving_average_rejects_zero_period():
    with pytest.raises(ValueError):
        bot.moving_average([1, 2], 0)


def test_strategy_signals_uptrend_and_downtrend():
    rising = list(range(1, 51))
    falling = list(reversed(rising))
    assert bot.strategy_signal(rising, 20, 50) == "buy"
    assert bot.strategy_signal(falling, 20, 50) == "sell"


def test_strategy_holds_until_both_windows_exist():
    assert bot.strategy_signal([10, 11, 12], 2, 5) == "hold"


def test_config_validation(monkeypatch):
    monkeypatch.setenv("SYMBOLS", "AAPL")
    monkeypatch.setenv("FAST_SMA", "10")
    monkeypatch.setenv("SLOW_SMA", "5")
    with pytest.raises(ValueError, match="FAST_SMA"):
        bot.load_config()

    monkeypatch.setenv("FAST_SMA", "20")
    monkeypatch.setenv("SLOW_SMA", "50")
    monkeypatch.setenv("MAX_POSITION_PCT", "1.5")
    with pytest.raises(ValueError, match="MAX_POSITION_PCT"):
        bot.load_config()
