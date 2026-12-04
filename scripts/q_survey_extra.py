# -*- coding: utf-8 -*-
"""补充分析：选项方向校验、单题均值、交叉表"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")


def parse_args():
    p = argparse.ArgumentParser(
        description="问卷补充分析：选项方向校验、单题均值排序、交叉表",
        epilog="示例：python scripts/q_survey_extra.py 问卷.xlsx",
    )
    p.add_argument("src", type=Path, help="问卷 Excel 文件路径（.xlsx）")
    return p.parse_args()


args = parse_args()
SRC = args.src
if not SRC.exists():
    raise SystemExit(f"找不到输入文件：{SRC}\n请确认路径，或先运行 python scripts/q_survey_extra.py --help 查看用法")
df = pd.read_excel(SRC)


def C(pfx):
    for c in df.columns:
        if re.match(rf"^{pfx}(?![0-9])", str(c)):
            return c
    raise KeyError(pfx)


def num(c):
    return pd.to_numeric(df[c], errors="coerce")


DIMS = {
    "认知水平": ["CA1", "CA2"],
    "文化认同": ["CI1", "CI2", "CI3", "CI4"],
    "数字技术态度": ["DA1", "DA2", "DA3"],
    "旅游意向": ["TI1", "TI2"],
    "参与意向": ["HI1", "HI2"],
    "发展支持": ["DS1", "DS2", "DS3"],
}


def dimscore(codes):
    return pd.DataFrame({x: num(C(x)) for x in codes}).mean(axis=1)


print("=== 有序题选项方向校验（选项序号 与 相关量表分的皮尔逊相关）===")
checks = [("A6", "听说程度", ["CA1", "CA2"]),
          ("A9", "了解程度", ["CA1", "CA2"]),
          ("A11", "两岸联系了解", ["CA1", "CA2", "CI1"]),
          ("A14", "参加意愿", ["TI1", "TI2", "HI1", "HI2"])]
for code, name, codes in checks:
    s = num(C(code))
    d = dimscore(codes)
    r = s.corr(d)
    prof = pd.DataFrame({"o": s, "d": d}).groupby("o")["d"].mean().round(2).to_dict()
    print(f"{code} {name}: r={r:+.3f} | 各选项对应量表均分 {prof}")

print("\n=== 16 道量表题均值排序 ===")
rows = []
for d, codes in DIMS.items():
    for x in codes:
        v = num(C(x))
        rows.append((x, str(C(x))[len(x):].strip(), d, round(v.mean(), 2), round(v.std(ddof=1), 2),
                     round((v >= 4).mean() * 100, 1), round((v <= 2).mean() * 100, 1), round((v == 3).mean() * 100, 1)))
for r in sorted(rows, key=lambda x: -x[3]):
    print(f"{r[0]:4s} {r[1][:36]:38s} {r[2]:6s} M={r[3]} SD={r[4]} 同意{r[5]}% 中立{r[7]}% 不同意{r[6]}%")

print("\n=== 选项序号与量表分的整体相关（判断人口学变量有无区分度）===")
for code in ["A2", "A3", "A4", "A5"]:
    s = num(C(code))
    total = pd.DataFrame({x: num(C(x)) for codes in DIMS.values() for x in codes}).mean(axis=1)
    print(f"{code}: r={s.corr(total):+.3f}")

print("\n=== 交叉表：A3 与顺昌关系 × 各维度（选项序号分组）===")
for d, codes in DIMS.items():
    sc = dimscore(codes)
    g = pd.DataFrame({"k": num(C("A3")), "s": sc}).groupby("k")["s"].agg(["count", "mean"]).round(2)
    print(f"  {d}: " + " | ".join(f"{int(i)}:n={int(r['count'])},M={r['mean']}" for i, r in g.iterrows()))

print("\n=== 交叉表：A6 听说程度 × 各维度 ===")
for d, codes in DIMS.items():
    sc = dimscore(codes)
    g = pd.DataFrame({"k": num(C("A6")), "s": sc}).groupby("k")["s"].agg(["count", "mean"]).round(2)
    print(f"  {d}: " + " | ".join(f"{int(i)}:n={int(r['count'])},M={r['mean']}" for i, r in g.iterrows()))

print("\n=== 交叉表：A2 身份 × 各维度 ===")
for d, codes in DIMS.items():
    sc = dimscore(codes)
    g = pd.DataFrame({"k": num(C("A2")), "s": sc}).groupby("k")["s"].agg(["count", "mean"]).round(2)
    print(f"  {d}: " + " | ".join(f"{int(i)}:n={int(r['count'])},M={r['mean']}" for i, r in g.iterrows()))

print("\n=== 交叉表：A5 学历 × 各维度 ===")
for d, codes in DIMS.items():
    sc = dimscore(codes)
    g = pd.DataFrame({"k": num(C("A5")), "s": sc}).groupby("k")["s"].agg(["count", "mean"]).round(2)
    print(f"  {d}: " + " | ".join(f"{int(i)}:n={int(r['count'])},M={r['mean']}" for i, r in g.iterrows()))

print("\n=== 多选题零选择情况 ===")
for pfx in ["A7", "A8", "A10", "A12", "A13", "A15"]:
    cols = [c for c in df.columns if re.match(rf"^{pfx}[\(（]", str(c))]
    tot = df[cols].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
    print(f"  {pfx}: {len(cols)} 项, 人均 {tot.mean():.2f}, 0选 {int((tot==0).sum())} 人, 选满超上限 {int((tot>3).sum()) if pfx=='A15' else '-'}")

print("\n=== A15 是否遵守最多选3项 ===")
cols = [c for c in df.columns if re.match(r"^A15[\(（]", str(c))]
tot = df[cols].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
print(tot.value_counts().sort_index().to_dict())
