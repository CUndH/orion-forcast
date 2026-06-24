from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Security:
    name: str
    symbol: str
    theme: str


INDEX = Security(name="上证指数", symbol="sh000001", theme="大盘")

STOCKS: tuple[Security, ...] = (
    Security(name="光迅科技", symbol="002281", theme="光通信/AI算力"),
    Security(name="海思科", symbol="002653", theme="创新药"),
    Security(name="兆易创新", symbol="603986", theme="半导体/存储"),
    Security(name="沪电股份", symbol="002463", theme="AI服务器PCB"),
    Security(name="麦格米特", symbol="002851", theme="电力电子/机器人链"),
    Security(name="埃斯顿", symbol="002747", theme="机器人/工业自动化"),
    Security(name="长电科技", symbol="600584", theme="半导体封测"),
)
