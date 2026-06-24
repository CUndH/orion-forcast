# Orion Forecast

基于 AkShare 的 A 股中短期技术分析小工具。默认分析：

- 大盘：上证指数
- 个股：光迅科技、海思科、兆易创新、沪电股份、麦格米特、埃斯顿、长电科技
- 框架：波浪结构、斐波那契回撤、MACD、KDJ、量价与相对大盘强弱

## 安装

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## 运行

```bash
orion-forecast
```

也可以直接运行模块：

```bash
python -m orion_forecast.cli
```

默认会抓取约 90 个自然日行情用于技术指标计算，并重点输出最近一周表现。程序只向终端打印分析结果，不生成本地报告文件。

## 说明

本项目输出仅用于研究和交易复盘辅助，不构成任何投资建议。A 股存在波动、流动性、停牌、公告、政策和数据源异常等风险。
