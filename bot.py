import argparse
import os
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    symbols: tuple[str, ...]
    fast_sma: int
    slow_sma: int
    max_position_pct: Decimal


def moving_average(values: Iterable[float], period: int) -> float | None:
    window = list(values)[-period:]
    if period < 1:
        raise ValueError("Moving-average period must be positive")
    if len(window) < period:
        return None
    return sum(window) / period


def strategy_signal(closes: Iterable[float], fast_period: int, slow_period: int) -> str:
    values = list(closes)
    fast = moving_average(values, fast_period)
    slow = moving_average(values, slow_period)
    if fast is None or slow is None:
        return "hold"
    return "buy" if fast > slow else "sell" if fast < slow else "hold"


def load_config() -> Config:
    load_dotenv()
    symbols = tuple(
        symbol.strip().upper()
        for symbol in os.getenv("SYMBOLS", "AAPL,MSFT,SPY").split(",")
        if symbol.strip()
    )
    fast_sma = int(os.getenv("FAST_SMA", "20"))
    slow_sma = int(os.getenv("SLOW_SMA", "50"))
    max_position_pct = Decimal(os.getenv("MAX_POSITION_PCT", "0.10"))

    if fast_sma < 1 or slow_sma < 1:
        raise ValueError("SMA periods must be positive")
    if fast_sma >= slow_sma:
        raise ValueError("FAST_SMA must be less than SLOW_SMA")
    if max_position_pct <= 0 or max_position_pct > 1:
        raise ValueError("MAX_POSITION_PCT must be greater than 0 and at most 1")
    if not symbols:
        raise ValueError("SYMBOLS must contain at least one symbol")
    return Config(symbols, fast_sma, slow_sma, max_position_pct)


def run_once(config: Config) -> None:
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame
    from alpaca.trading.client import TradingClient
    from alpaca.trading.enums import OrderSide, TimeInForce
    from alpaca.trading.requests import MarketOrderRequest

    api_key = os.getenv("ALPACA_API_KEY")
    api_secret = os.getenv("ALPACA_API_SECRET")
    if not api_key or not api_secret:
        raise RuntimeError(
            "Set ALPACA_API_KEY and ALPACA_API_SECRET for your Alpaca paper account"
        )

    trading = TradingClient(api_key, api_secret, paper=True)
    market_data = StockHistoricalDataClient(api_key, api_secret)
    account = trading.get_account()
    cash = Decimal(str(account.cash))
    positions = {position.symbol: position for position in trading.get_all_positions()}

    request = StockBarsRequest(
        symbol_or_symbols=list(config.symbols),
        timeframe=TimeFrame.Day,
        limit=config.slow_sma + 5,
    )
    bars_by_symbol = market_data.get_stock_bars(request).data

    for symbol in config.symbols:
        bars = bars_by_symbol.get(symbol, [])
        closes = [float(bar.close) for bar in bars]
        signal = strategy_signal(closes, config.fast_sma, config.slow_sma)
        position = positions.get(symbol)

        if signal == "buy" and position is None:
            if closes:
                notional = cash * config.max_position_pct
                if notional >= Decimal("1"):
                    order = MarketOrderRequest(
                        symbol=symbol,
                        notional=round(notional, 2),
                        side=OrderSide.BUY,
                        time_in_force=TimeInForce.DAY,
                    )
                    trading.submit_order(order)
                    print(f"BUY  {symbol}: ${notional:.2f} notional")
                else:
                    print(f"HOLD {symbol}: insufficient cash")
        elif signal == "sell" and position is not None:
            order = MarketOrderRequest(
                symbol=symbol,
                qty=position.qty,
                side=OrderSide.SELL,
                time_in_force=TimeInForce.DAY,
            )
            trading.submit_order(order)
            print(f"SELL {symbol}: {position.qty} shares")
        else:
            print(f"HOLD {symbol}: {signal}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Alpaca paper-trading bot")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    args = parser.parse_args()
    config = load_config()

    if args.once:
        run_once(config)
        return

    print("Paper-trading loop started. Press Ctrl+C to stop.")
    try:
        while True:
            run_once(config)
            time.sleep(300)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
