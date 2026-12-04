# -*- coding: utf-8 -*-
"""
上证指数日度数据获取 + 折线图绘制

用法：
    python shanghai_index.py
    （或直接用 .venv\Scripts\python.exe shanghai_index.py）

输出：
    shanghai_index.csv   最近 N 个交易日的日度数据
    shanghai_index.png   收盘价折线图 + 成交量柱状图
"""

import os
import sys
from datetime import datetime, timedelta

import matplotlib
matplotlib.use("Agg")           # 不弹窗，直接存文件
import matplotlib.pyplot as plt
import pandas as pd

# 输出重定向到文件时强制 UTF-8，避免中文乱码
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ---- 中文字体：不设置的话标题会变成一堆方框 ----
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

INDEX_CODE = "000001"       # 上证指数代码
INDEX_SYMBOL = "sh000001"   # 新浪接口用的带前缀代码
N_DAYS = 10                 # 取最近 N 个交易日

# A 股习惯：涨 = 红，跌 = 绿
RED = "#E24B4A"
GREEN = "#639922"
HERE = os.path.dirname(os.path.abspath(__file__))


def fetch_by_eastmoney(n_days):
    """东方财富接口（推荐，字段规范）"""
    import akshare as ak
    end = datetime.now()
    start = end - timedelta(days=n_days * 3 + 20)   # 多取一些自然日，保证覆盖 n_days 个交易日
    df = ak.index_zh_a_hist(
        symbol=INDEX_CODE,
        period="daily",
        start_date=start.strftime("%Y%m%d"),
        end_date=end.strftime("%Y%m%d"),
    )
    df = df.rename(columns={
        "日期": "date", "开盘": "open", "收盘": "close",
        "最高": "high", "最低": "low", "成交量": "volume", "成交额": "amount",
    })
    return df


def fetch_by_sina():
    """新浪接口（备用）"""
    import akshare as ak
    return ak.stock_zh_index_daily(symbol=INDEX_SYMBOL)


def main():
    try:
        df = fetch_by_eastmoney(N_DAYS)
        source = "东方财富 · akshare.index_zh_a_hist"
    except Exception as exc:
        print(f"[提示] 东财接口失败（{exc}），改用新浪接口重试…")
        df = fetch_by_sina()
        source = "新浪财经 · akshare.stock_zh_index_daily"

    # ---- 清洗：统一类型、排序、截取最近 N 个交易日 ----
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    df = df[["date", "open", "high", "low", "close", "volume"]].tail(N_DAYS).reset_index(drop=True)
    df["pct_change"] = (df["close"].pct_change() * 100).round(2)

    print(f"数据来源 : {source}")
    print(f"样本区间 : {df['date'].min():%Y-%m-%d} ~ {df['date'].max():%Y-%m-%d}（{len(df)} 个交易日）")
    print()
    print(df.to_string(index=False))
    print()
    print(f"区间涨跌 : {df['close'].iloc[-1] - df['close'].iloc[0]:+.2f} 点 "
          f"（{df['close'].iloc[-1] / df['close'].iloc[0] * 100 - 100:+.2f}%）")
    print(f"区间均值 : {df['close'].mean():.2f}")
    print(f"区间最高 : {df['close'].max():.2f}   最低 : {df['close'].min():.2f}")

    # ---- 绘图 ----
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(11, 7), sharex=True,
        gridspec_kw={"height_ratios": [3, 1], "hspace": 0.12},
    )

    dates = df["date"].dt.strftime("%m-%d")

    ax1.plot(dates, df["close"], color="#185FA5", linewidth=2, zorder=2, label="上证指数收盘价")

    # 按当日涨跌给点着色：红涨绿跌
    colors = [RED if (i == 0 or df["close"][i] >= df["close"][i - 1]) else GREEN
              for i in range(len(df))]
    ax1.scatter(dates, df["close"], color=colors, s=55, zorder=3, edgecolors="white", linewidths=1.2)

    # 每个点标注收盘点位
    for i, (d, v) in enumerate(zip(dates, df["close"])):
        ax1.annotate(f"{v:.0f}", (d, v), textcoords="offset points", xytext=(0, 11),
                     ha="center", fontsize=9, color="#0C447C")

    ax1.set_title(f"上证指数（000001）最近 {len(df)} 个交易日收盘价走势",
                  fontsize=15, fontweight="bold", pad=14, color="#2C2C2A")
    ax1.set_ylabel("收盘点位", fontsize=11)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="best", frameon=False)
    for side in ("top", "right"):
        ax1.spines[side].set_visible(False)
    ax1.margins(y=0.16)

    ax2.bar(dates, df["volume"] / 1e8, color="#B5D4F4", width=0.55)
    ax2.set_ylabel("成交量（亿股）", fontsize=10)
    ax2.grid(axis="y", linestyle="--", alpha=0.3)
    for side in ("top", "right"):
        ax2.spines[side].set_visible(False)

    fig.text(0.01, 0.005,
             f"数据来源：{source}　|　生成时间：{datetime.now():%Y-%m-%d %H:%M}",
             fontsize=8, color="#888780")

    png = os.path.join(HERE, "shanghai_index.png")
    fig.savefig(png, dpi=150, bbox_inches="tight", facecolor="white")
    print(f"\n[OK] 图片已保存：{png}")

    csv = os.path.join(HERE, "shanghai_index.csv")
    df.to_csv(csv, index=False, encoding="utf-8-sig")
    print(f"[OK] 数据已保存：{csv}")


if __name__ == "__main__":
    sys.exit(main())
