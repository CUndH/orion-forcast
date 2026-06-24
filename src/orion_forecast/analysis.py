from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .indicators import add_indicators, latest_swing, pct_change
from .universe import Security


@dataclass(frozen=True)
class AnalysisResult:
    security: Security
    text: str
    score: int


def analyze_index(index: Security, df: pd.DataFrame) -> AnalysisResult:
    enriched = add_indicators(df)
    latest = enriched.iloc[-1]
    week = enriched.tail(5)
    week_change = pct_change(float(week.iloc[0]["close"]), float(week.iloc[-1]["close"]))
    ma_state = _ma_state(latest)
    macd_state = _macd_state(enriched)
    kdj_state = _kdj_state(enriched)
    score = _score(latest, enriched)

    text = (
        f"{index.name}: 近5个交易日涨跌幅 {week_change:.2f}%，"
        f"收盘 {latest['close']:.2f}。均线结构{ma_state}，MACD{macd_state}，KDJ{kdj_state}。"
        f"大盘环境判断：{_market_regime(score)}"
    )
    return AnalysisResult(security=index, text=text, score=score)


def analyze_stock(stock: Security, df: pd.DataFrame, index_df: pd.DataFrame) -> AnalysisResult:
    enriched = add_indicators(df)
    index_enriched = add_indicators(index_df)
    latest = enriched.iloc[-1]
    week = enriched.tail(5)
    index_week = index_enriched.tail(5)

    week_change = pct_change(float(week.iloc[0]["close"]), float(week.iloc[-1]["close"]))
    index_change = pct_change(float(index_week.iloc[0]["close"]), float(index_week.iloc[-1]["close"]))
    relative_strength = week_change - index_change
    swing = latest_swing(enriched)
    score = _score(latest, enriched) + _relative_score(relative_strength)

    text = "\n".join(
        [
            f"{stock.name}（{stock.symbol}，{stock.theme}）",
            f"- 近5个交易日涨跌幅 {week_change:.2f}%，相对上证指数 {relative_strength:+.2f}pct；收盘 {latest['close']:.2f}，换手率 {_fmt(latest.get('turnover'))}%。",
            f"- 趋势/波浪：{_wave_view(enriched)}",
            f"- 斐波那契：近30日波段高点 {swing['high']:.2f}、低点 {swing['low']:.2f}，当前位于{swing['direction']}波段；关键位 38.2%={swing['38.2%']:.2f}，50%={swing['50.0%']:.2f}，61.8%={swing['61.8%']:.2f}。",
            f"- MACD/KDJ：MACD{_macd_state(enriched)}；KDJ{_kdj_state(enriched)}。",
            f"- 量价：{_volume_price_view(enriched)}",
            f"- 操作建议：{_action(score, relative_strength, latest, enriched)}",
        ]
    )
    return AnalysisResult(security=stock, text=text, score=score)


def _ma_state(latest: pd.Series) -> str:
    close = latest["close"]
    ma5 = latest.get("ma5")
    ma10 = latest.get("ma10")
    ma20 = latest.get("ma20")
    if pd.notna(ma5) and pd.notna(ma10) and pd.notna(ma20) and close > ma5 > ma10 > ma20:
        return "多头排列"
    if pd.notna(ma5) and pd.notna(ma10) and pd.notna(ma20) and close < ma5 < ma10 < ma20:
        return "空头排列"
    return "震荡修复"


def _macd_state(df: pd.DataFrame) -> str:
    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else latest
    if latest["dif"] > latest["dea"] and latest["macd"] > prev["macd"]:
        return "金叉或红柱扩张，动能改善"
    if latest["dif"] < latest["dea"] and latest["macd"] < prev["macd"]:
        return "死叉或绿柱扩张，动能转弱"
    return "钝化震荡，方向需等量价确认"


def _kdj_state(df: pd.DataFrame) -> str:
    latest = df.iloc[-1]
    k, d, j = latest["k"], latest["d"], latest["j"]
    if pd.isna(k) or pd.isna(d) or pd.isna(j):
        return "样本不足"
    if j > 100:
        return "高位超买，适合盯冲高回落风险"
    if j < 0:
        return "低位超卖，若放量转强可能有弹性修复"
    if k > d and j > k:
        return "短线偏强"
    if k < d and j < k:
        return "短线偏弱"
    return "中性震荡"


def _volume_price_view(df: pd.DataFrame) -> str:
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    vol_ma5 = latest.get("volume_ma5")
    volume_ratio = latest["volume"] / vol_ma5 if pd.notna(vol_ma5) and vol_ma5 else float("nan")
    if latest["close"] > prev["close"] and volume_ratio >= 1.2:
        return f"放量上涨，量比约 {volume_ratio:.2f}，资金进攻意愿较强"
    if latest["close"] < prev["close"] and volume_ratio >= 1.2:
        return f"放量下跌，量比约 {volume_ratio:.2f}，分歧和兑现压力偏大"
    if latest["close"] > prev["close"]:
        return "缩量或温和上涨，适合观察持续性"
    return "缩量回落或震荡，等待重新放量"


def _wave_view(df: pd.DataFrame) -> str:
    recent = df.tail(20)
    close = recent["close"]
    high_break = close.iloc[-1] >= close.tail(10).max()
    low_raise = close.tail(5).min() > close.head(10).min()
    if high_break and low_raise:
        return "疑似处在短周期第3浪/延伸浪，弹性较好但追高要求严格止损"
    if low_raise:
        return "更像第2浪回踩后的右侧修复，需突破前高确认主升"
    if close.iloc[-1] < close.rolling(10).mean().iloc[-1]:
        return "短周期可能处在调整浪，先看止跌结构和缩量企稳"
    return "波浪结构不清晰，按箱体震荡处理"


def _score(latest: pd.Series, df: pd.DataFrame) -> int:
    score = 0
    if latest["close"] > latest.get("ma5", latest["close"]):
        score += 1
    if latest.get("ma5", 0) > latest.get("ma10", 0) > latest.get("ma20", 0):
        score += 2
    if latest["dif"] > latest["dea"]:
        score += 2
    if latest["macd"] > df.iloc[-2]["macd"]:
        score += 1
    if latest["k"] > latest["d"]:
        score += 1
    if latest["j"] > 100:
        score -= 1
    if latest["j"] < 0:
        score += 1
    return score


def _relative_score(relative_strength: float) -> int:
    if relative_strength >= 3:
        return 2
    if relative_strength >= 1:
        return 1
    if relative_strength <= -3:
        return -2
    if relative_strength <= -1:
        return -1
    return 0


def _market_regime(score: int) -> str:
    if score >= 5:
        return "风险偏好较好，可提高科技成长仓位弹性"
    if score >= 3:
        return "结构性行情，可做强势题材但避免无量追高"
    return "环境偏谨慎，优先等待放量确认或控制仓位"


def _action(score: int, relative_strength: float, latest: pd.Series, df: pd.DataFrame) -> str:
    stop = min(float(df.tail(5)["low"].min()), float(latest.get("ma10", latest["close"])))
    if score >= 6 and relative_strength > 1:
        return f"偏进攻关注。适合回踩5日线或突破前高放量时参与，短线防守位参考 {stop:.2f}。"
    if score >= 4:
        return f"可观察低吸/持有。若MACD红柱继续扩张且不跌破 {stop:.2f}，中短期弹性仍在。"
    if latest["j"] < 0:
        return f"超卖反弹候选。只适合小仓试错，需次日放量站回5日线，否则不恋战。"
    return "暂不主动追入。等KDJ重新金叉、MACD绿柱收敛或放量突破后再评估。"


def _fmt(value: object) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{float(value):.2f}"
