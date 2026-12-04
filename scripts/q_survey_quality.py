# -*- coding: utf-8 -*-
"""数据质量深查：题间相关结构、分布雷同性、作答模式"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")


def parse_args():
    p = argparse.ArgumentParser(
        description="问卷数据质量深查：题间相关、分布雷同、作答模式、开放题与时长",
        epilog="示例：python scripts/q_survey_quality.py 问卷.xlsx",
    )
    p.add_argument("src", type=Path, help="问卷 Excel 文件路径（.xlsx）")
    return p.parse_args()


args = parse_args()
SRC = args.src
if not SRC.exists():
    raise SystemExit(f"找不到输入文件：{SRC}\n请确认路径，或先运行 python scripts/q_survey_quality.py --help 查看用法")
df = pd.read_excel(SRC)

sc = [c for c in df.columns if re.match(r"^(CA|CI|DA|TI|HI|DS)\d", str(c))]
codes = [re.match(r"^[A-Z]{2}\d+", str(c)).group(0) for c in sc]
M = df[sc].apply(pd.to_numeric, errors="coerce")
M.columns = codes

print("=== 1. 16 题两两相关分布 ===")
cm = M.corr()
iu = np.triu_indices(len(codes), 1)
vals = cm.values[iu]
print(f"平均相关 r={vals.mean():.3f} | 中位 {np.median(vals):.3f} | 最小 {vals.min():.3f} | 最大 {vals.max():.3f}")
print(f"|r|<0.1 的题目对: {int((abs(vals)<0.1).sum())}/{len(vals)} = {abs(vals)<0.1}")
print(f"r>0.4 的题目对: {int((vals>0.4).sum())}/{len(vals)}")
print("\n相关矩阵（保留 2 位）:")
print((cm * 100).round(0).astype(int).to_string())

print("\n=== 2. 每题 5 点分布（%），看是否雷同 ===")
pct = pd.DataFrame({c: M[c].value_counts(normalize=True).reindex([1, 2, 3, 4, 5], fill_value=0) * 100 for c in codes}).T.round(1)
pct.index.name = "题"
print(pct.to_string())
print("\n各题分布的标准差（跨题目比较同一选项占比的离散程度）:")
print(pct.std().round(2).to_dict())

print("\n=== 3. 作答模式：每人用了几个不同分值 ===")
nun = M.nunique(axis=1)
print(nun.value_counts().sort_index().to_dict())
print(f"16 题只用 ≤2 种分值的人数: {int((nun<=2).sum())}")

print("\n=== 4. 每人 16 题的标准差分布 ===")
sd = M.std(axis=1, ddof=1)
print(f"median={sd.median():.2f} | min={sd.min():.2f} | max={sd.max():.2f} | <0.5 的人 {int((sd<0.5).sum())}")

print("\n=== 5. 维度内与跨维度平均相关 ===")
DIMS = {"认知": ["CA1", "CA2"], "文化认同": ["CI1", "CI2", "CI3", "CI4"],
        "数字": ["DA1", "DA2", "DA3"], "旅游": ["TI1", "TI2"],
        "参与": ["HI1", "HI2"], "发展支持": ["DS1", "DS2", "DS3"]}
dim_of = {c: d for d, cs in DIMS.items() for c in cs}
within, between = [], []
for i, a in enumerate(codes):
    for j, b in enumerate(codes):
        if j <= i:
            continue
        r = cm.loc[a, b]
        (within if dim_of[a] == dim_of[b] else between).append(r)
print(f"维度内平均 r = {np.mean(within):.3f} (n={len(within)})")
print(f"维度间平均 r = {np.mean(between):.3f} (n={len(between)})")

print("\n=== 6. 单选与量表的一致性（应强相关的配对）===")
def C(pfx):
    for c in df.columns:
        if re.match(rf"^{pfx}(?![0-9])", str(c)):
            return c
for code, target, label in [("A6", ["CA1", "CA2"], "听说程度 vs 认知"),
                            ("A9", ["CA1", "CA2"], "了解程度 vs 认知"),
                            ("A11", ["CA1", "CA2", "CI1"], "两岸了解 vs 认知/认同")]:
    s = pd.to_numeric(df[C(code)], errors="coerce")
    t = M[target].mean(axis=1)
    print(f"{label}: r={s.corr(t):+.3f}")

print("\n=== 7. 开放题 A16 ===")
print(df[[c for c in df.columns if str(c).startswith("A16")][0]].value_counts().to_dict())

print("\n=== 8. 答题时长分布 ===")
t = df["所用时间"].astype(str).str.extract(r"(\d+)")[0].astype(float)
print(t.describe().round(1).to_dict())
print("时长值种类:", t.nunique(), "| 前 10 个:", sorted(t.unique())[:10])
