from __future__ import annotations

import pandas as pd

from orion_forecast.indicators import add_indicators, latest_swing, pct_change


def sample_prices() -> pd.DataFrame:
    rows = []
    for idx in range(40):
        close = 10 + idx * 0.2
        rows.append(
            {
                "date": pd.Timestamp("2024-01-01") + pd.Timedelta(days=idx),
                "open": close - 0.1,
                "high": close + 0.2,
                "low": close - 0.3,
                "close": close,
                "volume": 1000 + idx * 10,
                "amount": 100000 + idx * 1000,
            }
        )
    return pd.DataFrame(rows)


def test_add_indicators_has_macd_and_kdj() -> None:
    df = add_indicators(sample_prices())

    assert {"dif", "dea", "macd", "k", "d", "j"}.issubset(df.columns)
    assert pd.notna(df.iloc[-1]["macd"])
    assert pd.notna(df.iloc[-1]["j"])


def test_pct_change() -> None:
    assert pct_change(10, 11) == 10


def test_latest_swing_returns_fibonacci_levels() -> None:
    swing = latest_swing(add_indicators(sample_prices()), window=30)

    assert swing["direction"] == "up"
    assert swing["high"] > swing["low"]
    assert swing["38.2%"] > swing["61.8%"]
