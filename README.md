# Stock Trading Bot

A conservative Python paper-trading bot that uses an Alpaca paper account and a
dual moving-average strategy.

## Strategy

- Buy when the fast SMA is above the slow SMA.
- Sell when the fast SMA is below the slow SMA.
- Limit a single position to a configurable percentage of available cash.
- Use market-day time-in-force.
- Never send live orders: Alpaca's paper trading endpoint is always used.

This project is for experimentation and education, not financial advice.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
```

Add your Alpaca paper API credentials to `.env`.

## Run

```bash
python bot.py
```

Run the strategy once and exit:

```bash
python bot.py --once
```

## Test

```bash
pytest -q
```
