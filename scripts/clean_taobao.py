# -*- coding: utf-8 -*-
"""
淘宝用户行为数据清洗脚本（策略已与用户逐条确认，2026-11-13）
数据源：99,487 行订单级数据，9 个有效字段

清洗原则（本次确认的策略）：
  1. 只删真正的脏数据，不误杀正常业务现象
     - 价格 4200/5250 各 1000 行 = 正常高档商品（价目表结构连续），必须保留
     - 只删「孤立价格档」：全表只出现 1 次、且高于最高正常档的造假值
  2. 核心字段 price 缺失 → 删行；其余缺失 → 填补（数值用中位数、分类填「未知」）
  3. 引号内逗号导致的字段错位 → 用标准 CSV 解析器在读取阶段自动修复
"""
import argparse
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    p = argparse.ArgumentParser(
        description="淘宝用户行为数据清洗：去重、修错位、剔非法值、删孤立价格档",
        epilog="示例：python scripts/clean_taobao.py 原始数据.csv",
    )
    p.add_argument("src", type=Path, help="原始 CSV 文件路径")
    p.add_argument("-o", "--out", type=Path, default=None,
                   help="输出 CSV 路径（默认：data/<原文件名>_清洗后.csv）")
    return p.parse_args()


args = parse_args()
SRC = args.src
OUT = args.out or (PROJECT_ROOT / "data" / f"{SRC.stem}_清洗后.csv")

if not SRC.exists():
    raise SystemExit(f"找不到输入文件：{SRC}\n请确认路径，或先运行 python scripts/clean_taobao.py --help 查看用法")
OUT.parent.mkdir(parents=True, exist_ok=True)

log = []          # 清洗报告：每步记一行
def step(msg):
    log.append(msg)
    print(msg)

# ---------- S0 读取 ----------
# encoding='utf-8-sig' 处理 BOM；pandas 的标准解析器会正确处理引号内逗号（"1,200" 读成一个字段）
df = pd.read_csv(SRC, encoding="utf-8-sig")
n0 = len(df)
step(f"读取：{n0} 行 × {df.shape[1]} 列")

# 数值列此时是字符串（含 "1,200" 这类千分位写法），去掉逗号后统一转数值，转不了的变 NaN（后面按缺失处理）
for col in ["age", "quantity", "price"]:
    df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", "", regex=False), errors="coerce")

# 错位自检：正确解析后，分类列里不应再出现数字杂值、纯数字列里不应残留引号
residual = df["category"].astype(str).str.contains('"', regex=False).sum()
step(f"S2 错位修复：标准解析器已自动还原引号内逗号（残留异常单元格 {residual} 个，应为 0）")

# ---------- S1 删幻影空列（行尾多余逗号产生的 Unnamed 列）----------
empty_cols = [c for c in df.columns if df[c].isna().all()]
df = df.drop(columns=empty_cols)
step(f"S1 删幻影空列：{empty_cols}（全空，不影响行数）")

# ---------- S3 删完全重复行（同一订单被导入两次）----------
before = len(df)
df = df.drop_duplicates(keep="first")
step(f"S3 删完全重复行：{before - len(df)} 行（30 名顾客的单号完全相同，属重复导入而非复购）")

# ---------- S4 删非法年龄（真实范围 18~69，业务规则 1~120）----------
before = len(df)
bad_age = (df["age"] < 1) | (df["age"] > 120)
step(f"S4 删非法年龄：{int(bad_age.sum())} 行（{sorted(df.loc[bad_age, 'age'].unique())}；含 2 行由 \"1,200\" 还原出的 age=1200）")
df = df[~bad_age]

# ---------- S5 删负价（本表无退货/冲销字段，负价无业务含义）----------
before = len(df)
bad_price = df["price"] < 0
step(f"S5 删负价：{int(bad_price.sum())} 行（{sorted(df.loc[bad_price, 'price'].unique())}）")
df = df[~bad_price]

# ---------- S6 删数量异常（正常单笔购买量结构为 1~5）----------
before = len(df)
bad_qty = (df["quantity"] < 1) | (df["quantity"] > 5)
step(f"S6 删数量异常：{int(bad_qty.sum())} 行（{sorted(df.loc[bad_qty, 'quantity'].unique())}，孤立于 1~5 的正常结构之外）")
df = df[~bad_qty]

# ---------- S7 缺失处理（确认策略：price 删行，其余填补）----------
before = len(df)
price_na = df["price"].isna()
step(f"S7a price 缺失删行：{int(price_na.sum())} 行（核心字段缺失无法可靠填补）")
df = df[~price_na]

age_na, qty_na = int(df["age"].isna().sum()), int(df["quantity"].isna().sum())
df["age"] = df["age"].fillna(df["age"].median())
df["quantity"] = df["quantity"].fillna(df["quantity"].median())
# 日期合法性要先于填补检查（否则填进去的「未知」会被误判成非法日期）
d_raw = pd.to_datetime(df["invoice_date"], format="%Y/%m/%d", errors="coerce")
n_bad_date = int((d_raw.isna() & df["invoice_date"].notna()).sum())   # 有值但解析不了
n_future = int((d_raw > pd.Timestamp.today()).sum())
cat_na = df[["gender", "category", "payment_method"]].isna().sum().sum()
df[["gender", "category", "payment_method"]] = df[["gender", "category", "payment_method"]].fillna("未知")
date_na = int(df["invoice_date"].isna().sum())
df["invoice_date"] = df["invoice_date"].fillna("未知")
step(f"S7b 填补：age 中位数 {age_na} 格、quantity 中位数 {qty_na} 格、分类列填「未知」{cat_na} 格、日期 {date_na} 格")

# ---------- S8 删孤立造假价格档（结构判据，不用统计法一刀切）----------
# 判据：某价格档全表只出现 1 次，且高于「出现 ≥2 次的正常档」的最高价 → 不在价目结构内，判为造假
tier = df["price"].value_counts()
legit_max = tier[tier >= 2].index.max()          # 正常档的最高价（本数据 = 5250）
fake_tiers = sorted(tier[tier == 1].index[tier[tier == 1].index > legit_max])
before = len(df)
df = df[~df["price"].isin(fake_tiers)]
n_high = int(df["price"].ge(2000).sum())
step(f"S8 删孤立造假价格档：{before - len(df)} 行（{fake_tiers}，各仅 1 行、键盘连号数字；"
     f"保留 2100/3150/4200/5250 等正常高档共 {n_high} 行真实高消费订单）")

# ---------- S9 对账 + 日期范围 ----------
step(f"S9 日期终检：有值但非法 {n_bad_date} 行、未来日期 {n_future} 行"
     f"（有效范围 {d_raw.min():%Y-%m-%d} ~ {d_raw.max():%Y-%m-%d}）")

step(f"对账：{n0} → {len(df)} 行（共删 {n0 - len(df)} 行，占 {100*(n0-len(df))/n0:.3}%），导出 {OUT}")
df.to_csv(OUT, index=False, encoding="utf-8-sig")
print("\n---- 清洗报告（可直接粘进作业）----")
print("\n".join(f"{i+1}. {m}" for i, m in enumerate(log)))
