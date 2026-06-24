from __future__ import annotations

from collections.abc import Callable
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, timedelta
import io
import inspect
from typing import TypeVar

import akshare as ak
import pandas as pd


PRICE_COLUMNS = ["date", "open", "high", "low", "close", "volume", "amount"]
T = TypeVar("T")


def yyyymmdd(value: date) -> str:
    return value.strftime("%Y%m%d")


def default_start_date(end_date: date, lookback_days: int) -> date:
    return end_date - timedelta(days=lookback_days)


def fetch_stock_history(
    symbol: str,
    start_date: date,
    end_date: date,
    adjust: str = "qfq",
    timeout: float | None = 15,
) -> pd.DataFrame:
    """Fetch A-share daily history from Eastmoney via AkShare."""
    try:
        raw = _call_quietly(
            ak.stock_zh_a_hist,
            symbol=symbol,
            period="daily",
            start_date=yyyymmdd(start_date),
            end_date=yyyymmdd(end_date),
            adjust=adjust,
            timeout=timeout,
        )
    except Exception:
        return fetch_stock_history_tx(symbol, start_date, end_date, adjust=adjust, timeout=timeout)
    if raw.empty:
        return pd.DataFrame(columns=PRICE_COLUMNS + ["change_pct", "turnover"])

    df = raw.rename(
        columns={
            "日期": "date",
            "开盘": "open",
            "最高": "high",
            "最低": "low",
            "收盘": "close",
            "成交量": "volume",
            "成交额": "amount",
            "涨跌幅": "change_pct",
            "换手率": "turnover",
        }
    )
    keep = [col for col in PRICE_COLUMNS + ["change_pct", "turnover"] if col in df.columns]
    df = df[keep].copy()
    df["date"] = pd.to_datetime(df["date"])
    return _numeric_sort(df)


def fetch_stock_history_tx(
    symbol: str,
    start_date: date,
    end_date: date,
    adjust: str = "qfq",
    timeout: float | None = 15,
) -> pd.DataFrame:
    """Fetch A-share daily history from Tencent via AkShare as a fallback."""
    raw = _call_quietly(
        ak.stock_zh_a_hist_tx,
        symbol=_with_market_prefix(symbol),
        start_date=yyyymmdd(start_date),
        end_date=yyyymmdd(end_date),
        adjust=adjust,
        timeout=timeout,
    )
    if raw.empty:
        return pd.DataFrame(columns=PRICE_COLUMNS + ["change_pct", "turnover"])

    df = raw.rename(columns={"date": "date", "amount": "volume"}).copy()
    df["date"] = pd.to_datetime(df["date"])
    df["amount"] = pd.NA
    df["change_pct"] = pd.to_numeric(df["close"], errors="coerce").pct_change() * 100
    df["turnover"] = pd.NA
    keep = [col for col in PRICE_COLUMNS + ["change_pct", "turnover"] if col in df.columns]
    return _numeric_sort(df[keep].copy())


def fetch_index_history(symbol: str, start_date: date, end_date: date) -> pd.DataFrame:
    """Fetch index daily history from Tencent via AkShare."""
    signature = inspect.signature(ak.stock_zh_index_daily_tx)
    if "start_date" in signature.parameters and "end_date" in signature.parameters:
        raw = _call_quietly(
            ak.stock_zh_index_daily_tx,
            symbol=symbol,
            start_date=yyyymmdd(start_date),
            end_date=yyyymmdd(end_date),
        )
    else:
        raw = _call_quietly(ak.stock_zh_index_daily_tx, symbol=symbol)
    if raw.empty:
        return pd.DataFrame(columns=PRICE_COLUMNS)

    df = raw.rename(columns={"date": "date", "amount": "volume"}).copy()
    df["date"] = pd.to_datetime(df["date"])
    if "amount" not in df.columns:
        df["amount"] = pd.NA
    keep = [col for col in PRICE_COLUMNS if col in df.columns]
    df = _numeric_sort(df[keep].copy())
    start_ts = pd.Timestamp(start_date)
    end_ts = pd.Timestamp(end_date)
    return df[(df["date"] >= start_ts) & (df["date"] <= end_ts)].reset_index(drop=True)


def _with_market_prefix(symbol: str) -> str:
    if symbol.startswith(("sh", "sz", "bj")):
        return symbol
    if symbol.startswith(("6", "9")):
        return f"sh{symbol}"
    if symbol.startswith(("0", "2", "3")):
        return f"sz{symbol}"
    if symbol.startswith(("4", "8")):
        return f"bj{symbol}"
    return symbol


def _call_quietly(func: Callable[..., T], *args: object, **kwargs: object) -> T:
    buffer = io.StringIO()
    with redirect_stdout(buffer), redirect_stderr(buffer):
        return func(*args, **kwargs)


def _numeric_sort(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.columns:
        if col != "date":
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.sort_values("date").reset_index(drop=True)
