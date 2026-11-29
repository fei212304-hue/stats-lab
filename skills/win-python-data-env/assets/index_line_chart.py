# -*- coding: utf-8 -*-
"""
A 股指数日线 · 取数 + 出图模板

复制到项目里，改顶部 CONFIG 四行即可换标的。

用法：
    <venv>\\Scripts\\python.exe index_line_chart.py

输出：
    <OUT_PREFIX>.csv   日度数据
    <OUT_PREFIX>.png   收盘价折线 + 成交量柱状
"""

import os
import sys
from datetime import datetime, timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ============================ CONFIG ============================
CODE = "000001"            # 东财代码：上证指数 000001 / 深证成指 399001 / 创业板指 399006
SINA_SYMBOL = "sh000001"   # 新浪代码：上证 sh000001 / 深证 sz399001 / 创业板 sz399006
NAME = "上证指数"           # 图标题里显示的名字
N_DAYS = 10                # 取最近 N 个交易日
# ================================================================

RED, GREEN = "#E24B4A", "#639922"      # A 股习惯：涨红跌绿
BLUE, INK = "#185FA5", "#2C2C2A"
HERE = os.path.dirname(os.path.abspath(__file__))

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False


def fetch_by_eastmoney(code, n_days):
    import akshare as ak
    end = datetime.now()
    start = end - timedelta(days=n_days * 3 + 20)   # 交易日 ≠ 自然日，必须留缓冲
    df = ak.index_zh_a_hist(
        symbol=code, period="daily",
        start_date=start.strftime("%Y%m%d"),
        end_date=end.strftime("%Y%m%d"),
    )
    return df.rename(columns={
        "日期": "date", "开盘": "open", "收盘": "close",
        "最高": "high", "最低": "low", "成交量": "volume", "成交额": "amount",
    })


def fetch_by_sina(symbol):
    import akshare as ak
    return ak.stock_zh_index_daily(symbol=symbol)


def load(n_days):
    """双数据源：主源失败自动切备源，并回报实际来源"""
    try:
        return fetch_by_eastmoney(CODE, n_days), "东方财富 · akshare.index_zh_a_hist"
    except Exception as exc:
        print(f"[提示] 东财接口失败（{exc}），改用新浪接口重试…")
        return fetch_by_sina(SINA_SYMBOL), "新浪财经 · akshare.stock_zh_index_daily"


def clean(df, n_days):
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    cols = [c for c in ["date", "open", "high", "low", "close", "volume"] if c in df.columns]
    df = df[cols].tail(n_days).reset_index(drop=True)
    df["pct_change"] = (df["close"].pct_change() * 100).round(2)
    return df


def plot(df, prefix, source):
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(11, 7), sharex=True,
        gridspec_kw={"height_ratios": [3, 1], "hspace": 0.12},
    )
    dates = df["date"].dt.strftime("%m-%d")

    ax1.plot(dates, df["close"], color=BLUE, linewidth=2, zorder=2, label=f"{NAME}收盘价")
    colors = [RED if (i == 0 or df["close"][i] >= df["close"][i - 1]) else GREEN
              for i in range(len(df))]
    ax1.scatter(dates, df["close"], color=colors, s=55, zorder=3,
                edgecolors="white", linewidths=1.2)

    for d, v in zip(dates, df["close"]):
        ax1.annotate(f"{v:.0f}", (d, v), textcoords="offset points", xytext=(0, 11),
                     ha="center", fontsize=9, color="#0C447C")

    ax1.set_title(f"{NAME}最近 {len(df)} 个交易日收盘价走势",
                  fontsize=15, fontweight="bold", pad=14, color=INK)
    ax1.set_ylabel("收盘点位")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="best", frameon=False)
    for side in ("top", "right"):
        ax1.spines[side].set_visible(False)
    ax1.margins(y=0.16)

    if "volume" in df.columns:
        ax2.bar(dates, df["volume"] / 1e8, color="#B5D4F4", width=0.55)
        ax2.set_ylabel("成交量（亿股）", fontsize=10)
        ax2.grid(axis="y", linestyle="--", alpha=0.3)
        for side in ("top", "right"):
            ax2.spines[side].set_visible(False)

    fig.text(0.01, 0.005,
             f"数据来源：{source}　|　生成时间：{datetime.now():%Y-%m-%d %H:%M}",
             fontsize=8, color="#888780")

    png = os.path.join(HERE, f"{prefix}.png")
    fig.savefig(png, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return png


def main():
    df, source = load(N_DAYS)
    df = clean(df, N_DAYS)

    print(f"数据来源 : {source}")
    print(f"样本区间 : {df['date'].min():%Y-%m-%d} ~ {df['date'].max():%Y-%m-%d}"
          f"（{len(df)} 个交易日）\n")
    print(df.to_string(index=False))
    print(f"\n区间涨跌 : {df['close'].iloc[-1] - df['close'].iloc[0]:+.2f} 点"
          f"（{df['close'].iloc[-1] / df['close'].iloc[0] * 100 - 100:+.2f}%）")
    print(f"区间均值 : {df['close'].mean():.2f}")
    print(f"区间最高 : {df['close'].max():.2f}   最低 : {df['close'].min():.2f}")

    prefix = "index_chart"
    png = plot(df, prefix, source)
    csv = os.path.join(HERE, f"{prefix}.csv")
    df.to_csv(csv, index=False, encoding="utf-8-sig")
    print(f"\n[OK] 图片已保存：{png}")
    print(f"[OK] 数据已保存：{csv}")


if __name__ == "__main__":
    sys.exit(main())
