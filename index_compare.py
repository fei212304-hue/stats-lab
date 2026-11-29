# -*- coding: utf-8 -*-
"""
多指数走势对比（新加的脚本，用来演示「仓库能装新东西」）

和 shanghai_index.py 的区别：
    - 代码和天数不写死，从命令行传进去
    - 一次取多个指数，画在同一张图上
    - 因为上证 3900 点、创业板 2500 点，点位不可直接比，
      所以统一换算成「基期 = 100」的相对涨幅

用法：
    python index_compare.py
    python index_compare.py 000001 399001 399006
    python index_compare.py 000001 399001 --days 30

输出：
    index_compare.csv   各指数每日收盘点位 + 归一化数值
    index_compare.png   归一化走势对比图
"""

import argparse
import os
import sys
from datetime import datetime, timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

# 常用指数。表里没有的代码也能传，只是图上会显示代码本身。
INDEX_NAMES = {
    "000001": "上证指数",
    "399001": "深证成指",
    "399006": "创业板指",
    "000300": "沪深300",
    "000905": "中证500",
    "000852": "中证1000",
}

# 区分不同指数用的颜色（不是涨跌色，涨跌色只用于单指数场景）
PALETTE = ["#185FA5", "#D85A30", "#534AB7", "#0F6E56", "#BA7517", "#993556"]

HERE = os.path.dirname(os.path.abspath(__file__))


def to_sina_symbol(code):
    """新浪接口要带交易所前缀：399 开头是深市，其余按沪市处理"""
    return ("sz" if code.startswith("399") else "sh") + code


def fetch_one(code, n_days):
    """取单个指数，返回 date / close 两列。东财失败自动降级到新浪。"""
    import akshare as ak

    end = datetime.now()
    start = end - timedelta(days=n_days * 2 + 40)   # 自然日要放宽，才能覆盖够交易日

    try:
        df = ak.index_zh_a_hist(
            symbol=code, period="daily",
            start_date=start.strftime("%Y%m%d"),
            end_date=end.strftime("%Y%m%d"),
        )
        df = df.rename(columns={"日期": "date", "收盘": "close"})[["date", "close"]]
        source = "东方财富"
    except Exception as exc:
        print(f"  [降级] {code} 东财接口失败（{exc}），改用新浪")
        df = ak.stock_zh_index_daily(symbol=to_sina_symbol(code))[["date", "close"]]
        source = "新浪财经"

    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").tail(n_days).reset_index(drop=True)
    return df, source


def main():
    parser = argparse.ArgumentParser(description="多指数走势对比")
    parser.add_argument("codes", nargs="*", default=None,
                        help="指数代码，空格分隔。默认 000001 399001")
    parser.add_argument("--days", type=int, default=60,
                        help="取最近多少个交易日，默认 60")
    args = parser.parse_args()

    codes = args.codes or ["000001", "399001"]
    n_days = args.days

    print(f"取数范围：最近 {n_days} 个交易日")
    print(f"指数代码：{', '.join(codes)}")

    frames = {}
    sources = set()
    for code in codes:
        name = INDEX_NAMES.get(code, code)
        df, src = fetch_one(code, n_days)
        df["close"] = pd.to_numeric(df["close"], errors="coerce")
        df = df.dropna().reset_index(drop=True)
        # 归一化：第一个交易日 = 100
        df["norm"] = df["close"] / df["close"].iloc[0] * 100
        frames[name] = df
        sources.add(src)
        first, last = df["close"].iloc[0], df["close"].iloc[-1]
        print(f"  {name:<8} {len(df):>3} 个交易日  "
              f"{df['date'].iloc[0]:%Y-%m-%d} ~ {df['date'].iloc[-1]:%Y-%m-%d}  "
              f"区间 {last / first * 100 - 100:+.2f}%")

    # ---- 拼成宽表并保存 ----
    close_wide = pd.DataFrame({k: v.set_index("date")["close"] for k, v in frames.items()})
    norm_wide = pd.DataFrame({k: v.set_index("date")["norm"] for k, v in frames.items()})
    out = close_wide.round(2).join(norm_wide.round(2), rsuffix="_相对基期100")
    csv_path = os.path.join(HERE, "index_compare.csv")
    out.to_csv(csv_path, encoding="utf-8-sig")

    print("\n区间表现：")
    print(f"  {'指数':<10}{'起始':>10}{'最新':>10}{'涨跌幅':>10}{'日均波动':>10}")
    for name, df in frames.items():
        daily_std = df["close"].pct_change().std() * 100
        print(f"  {name:<10}{df['close'].iloc[0]:>10.2f}{df['close'].iloc[-1]:>10.2f}"
              f"{df['close'].iloc[-1] / df['close'].iloc[0] * 100 - 100:>9.2f}%"
              f"{daily_std:>9.2f}%")

    # ---- 绘图 ----
    fig, ax = plt.subplots(figsize=(11, 6.2))
    for i, (name, df) in enumerate(frames.items()):
        color = PALETTE[i % len(PALETTE)]
        ax.plot(df["date"], df["norm"], color=color, linewidth=2, label=name)
        ax.scatter(df["date"].iloc[-1], df["norm"].iloc[-1],
                   color=color, s=45, zorder=3, edgecolors="white", linewidths=1.2)
        ax.annotate(f"{df['norm'].iloc[-1]:.1f}",
                    (df["date"].iloc[-1], df["norm"].iloc[-1]),
                    textcoords="offset points", xytext=(8, 0),
                    va="center", fontsize=10, color=color)

    ax.axhline(100, color="#B4B2A9", linewidth=1, linestyle="--", zorder=0)
    ax.set_title(f"指数走势对比（基期 = 100，最近 {n_days} 个交易日）",
                 fontsize=15, fontweight="bold", pad=14, color="#2C2C2A")
    ax.set_ylabel("相对基期数值（100 = 区间起点）", fontsize=11)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.legend(loc="best", frameon=False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    fig.text(0.01, 0.005,
             f"数据来源：{' / '.join(sorted(sources))}　|　生成时间：{datetime.now():%Y-%m-%d %H:%M}"
             f"　|　指数点位不可直接比较，故统一换算为相对涨跌",
             fontsize=8, color="#888780")

    png_path = os.path.join(HERE, "index_compare.png")
    fig.savefig(png_path, dpi=150, bbox_inches="tight", facecolor="white")

    print(f"\n[OK] 图片：{png_path}")
    print(f"[OK] 数据：{csv_path}")


if __name__ == "__main__":
    sys.exit(main())
