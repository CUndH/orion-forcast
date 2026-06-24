from __future__ import annotations

import argparse
from datetime import date

from .analysis import analyze_index, analyze_stock
from .data import default_start_date, fetch_index_history, fetch_stock_history
from .universe import INDEX, STOCKS


DISCLAIMER = "仅用于研究和交易复盘辅助，不构成投资建议；请结合仓位、成本、公告和个人风险承受能力决策。"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A-share short-term technical analysis.")
    parser.add_argument("--lookback-days", type=int, default=90, help="历史行情回看自然日数，默认90天。")
    parser.add_argument("--adjust", default="qfq", choices=["", "qfq", "hfq"], help="个股复权方式，默认前复权。")
    parser.add_argument("--timeout", type=float, default=15, help="AkShare 单次请求超时秒数，默认15秒。")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    end = date.today()
    start = default_start_date(end, args.lookback_days)

    index_df = fetch_index_history(INDEX.symbol, start, end)
    if index_df.empty or len(index_df) < 30:
        raise RuntimeError("上证指数数据不足，无法完成技术分析。")

    index_result = analyze_index(INDEX, index_df)
    print("=" * 80)
    print("Orion Forecast A股中短期弹性分析")
    print(f"日期: {end.isoformat()} | 数据区间: {start.isoformat()} 至 {end.isoformat()}")
    print(DISCLAIMER)
    print("=" * 80)
    print(index_result.text)
    print("-" * 80)

    results = []
    for stock in STOCKS:
        try:
            stock_df = fetch_stock_history(stock.symbol, start, end, adjust=args.adjust, timeout=args.timeout)
        except Exception as exc:  # noqa: BLE001 - keep scheduled runs alive when one data source fails.
            print(f"{stock.name}（{stock.symbol}）: 数据获取失败，跳过。原因: {exc}")
            continue
        if stock_df.empty or len(stock_df) < 30:
            print(f"{stock.name}（{stock.symbol}）: 数据不足，跳过。")
            continue
        results.append(analyze_stock(stock, stock_df, index_df))

    for result in sorted(results, key=lambda item: item.score, reverse=True):
        print(result.text)
        print("-" * 80)


if __name__ == "__main__":
    main()
