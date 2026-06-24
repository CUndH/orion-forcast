from __future__ import annotations

import numpy as np
import pandas as pd


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    enriched = df.copy()
    close = enriched["close"]
    high = enriched["high"]
    low = enriched["low"]

    enriched["ma5"] = close.rolling(5).mean()
    enriched["ma10"] = close.rolling(10).mean()
    enriched["ma20"] = close.rolling(20).mean()
    enriched["volume_ma5"] = enriched["volume"].rolling(5).mean()

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    enriched["dif"] = ema12 - ema26
    enriched["dea"] = enriched["dif"].ewm(span=9, adjust=False).mean()
    enriched["macd"] = (enriched["dif"] - enriched["dea"]) * 2

    low_n = low.rolling(9).min()
    high_n = high.rolling(9).max()
    rsv = (close - low_n) / (high_n - low_n).replace(0, np.nan) * 100
    enriched["k"] = rsv.ewm(com=2, adjust=False).mean()
    enriched["d"] = enriched["k"].ewm(com=2, adjust=False).mean()
    enriched["j"] = 3 * enriched["k"] - 2 * enriched["d"]

    enriched["daily_return"] = close.pct_change()
    enriched["volatility_20"] = enriched["daily_return"].rolling(20).std() * np.sqrt(252)
    return enriched


def pct_change(first: float, last: float) -> float:
    if pd.isna(first) or first == 0:
        return float("nan")
    return (last / first - 1) * 100


def latest_swing(df: pd.DataFrame, window: int = 30) -> dict[str, float]:
    recent = df.tail(window)
    high_idx = recent["high"].idxmax()
    low_idx = recent["low"].idxmin()
    high = float(recent.loc[high_idx, "high"])
    low = float(recent.loc[low_idx, "low"])
    close = float(recent.iloc[-1]["close"])

    if high_idx > low_idx:
        direction = "up"
        span = high - low
        fib = {
            "38.2%": high - span * 0.382,
            "50.0%": high - span * 0.5,
            "61.8%": high - span * 0.618,
        }
    else:
        direction = "down"
        span = high - low
        fib = {
            "38.2%": low + span * 0.382,
            "50.0%": low + span * 0.5,
            "61.8%": low + span * 0.618,
        }

    return {
        "direction": direction,
        "high": high,
        "low": low,
        "close": close,
        **fib,
    }
