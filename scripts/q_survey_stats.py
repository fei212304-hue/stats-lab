# -*- coding: utf-8 -*-
"""文化根脉与两岸文化认同调查问卷 —— 描述统计分析
输出：结构化统计结果（JSON）+ 控制台可读摘要
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    p = argparse.ArgumentParser(
        description="问卷描述统计：样本结构、单选频数、多选分布、量表均值与维度相关",
        epilog="示例：python scripts/q_survey_stats.py 问卷.xlsx",
    )
    p.add_argument("src", type=Path, help="问卷 Excel 文件路径（.xlsx）")
    p.add_argument("-o", "--out", type=Path, default=None,
                   help="输出 JSON 路径（默认：输出/<原文件名>_描述统计.json）")
    return p.parse_args()


args = parse_args()
SRC = args.src
OUT = args.out or (PROJECT_ROOT / "输出" / f"{SRC.stem}_描述统计.json")

if not SRC.exists():
    raise SystemExit(f"找不到输入文件：{SRC}\n请确认路径，或先运行 python scripts/q_survey_stats.py --help 查看用法")
OUT.parent.mkdir(parents=True, exist_ok=True)

df = pd.read_excel(SRC)
N = len(df)

# ---------- 元数据 ----------
df["答题秒数"] = df["所用时间"].astype(str).str.extract(r"(\d+)").astype(float)

# ---------- 题组定义 ----------
SINGLE = {
    "A1": "A1您是否年满18周岁?",
    "A2": "A2您目前主要身份是?",
    "A3": "A3您与顺昌的关系是?",
    "A4": "A4您的年龄段是?",
    "A5": "A5您的最高学历是?",
    "A6": "A6您是否听说过“顺昌大圣信俗”或顺昌大圣文化?",
    "A9": "A9您对顺昌大圣信俗的历史来源、相关传说或民俗活动了解程度如何?",
    "A11": "A11您此前是否了解顺昌大圣信俗与两岸大圣文化交流或共同文化记忆之间的联系?",
    "A14": "A14如果有相关文化展览、讲座或交流活动，您是否愿意参加?",
}

MULTI = {
    "A7": ("您主要通过哪些渠道接触过相关信息?（可多选）", 10),
    "A8": ("您认为顺昌大圣信俗主要属于哪些文化内容?（可多选）", 7),
    "A10": ("您认为了解顺昌大圣信俗最需要补充哪方面信息?（可多选）", 7),
    "A12": ("您认为研究和传播顺昌大圣信俗的两岸文化联系，可能具有哪些意义?（可多选）", 7),
    "A13": ("您认为呈现两岸文化联系时，最应注意什么?（可多选）", 6),
    "A15": ("您认为当前顺昌大圣信俗保护与传播最需要加强的方面是什么?（最多选3项）", 9),
}

DIMS = {
    "认知水平": ["CA1", "CA2"],
    "文化认同": ["CI1", "CI2", "CI3", "CI4"],
    "数字技术态度": ["DA1", "DA2", "DA3"],
    "旅游意向": ["TI1", "TI2"],
    "参与意向": ["HI1", "HI2"],
    "发展支持": ["DS1", "DS2", "DS3"],
}
SCALE_COLS = [c for c in df.columns if re.match(r"^(CA|CI|DA|TI|HI|DS)\d", str(c))]
CODE2COL = {re.match(r"^(CA|CI|DA|TI|HI|DS)\d+", str(c)).group(0): c for c in SCALE_COLS}
COL2CODE = {v: k for k, v in CODE2COL.items()}
DIM_OF = {c: d for d, cols in DIMS.items() for c in cols if c in CODE2COL}


def col_of(prefix):
    """按题号前缀取列名（量表题列名以题号开头）"""
    for c in df.columns:
        if str(c).startswith(prefix + " ") or str(c) == prefix:
            return c
    return None


def multi_cols(prefix):
    return [c for c in df.columns if str(c).startswith(prefix + "(") or str(c).startswith(prefix + "（")]


res = {"n": N, "meta": {}, "single": {}, "multi": {}, "scale": {}, "dims": {}, "quality": {}}

# ---------- 1. 样本与作答质量 ----------
t = df["答题秒数"].dropna()
res["meta"] = {
    "n": int(N),
    "fields": int(df.shape[1]),
    "submit_start": str(df["提交答卷时间"].min()),
    "submit_end": str(df["提交答卷时间"].max()),
    "src": df["来源"].value_counts().to_dict(),
    "time_median": float(t.median()),
    "time_mean": float(t.mean()),
    "time_min": float(t.min()),
    "time_max": float(t.max()),
    "time_p25": float(t.quantile(0.25)),
    "time_p75": float(t.quantile(0.75)),
    "time_lt60": int((t < 60).sum()),
    "time_lt90": int((t < 90).sum()),
    "ip_provinces": pd.Series(
        [re.search(r"\(([^)-]+)", str(v)).group(1) if re.search(r"\(([^)-]+)", str(v)) else "未知" for v in df["来自IP"]]
    ).value_counts().to_dict(),
}

# 量表作答质量：直线作答（16 题全同）、标准差为 0 的行
sc = df[SCALE_COLS].apply(pd.to_numeric, errors="coerce")
straight = int((sc.std(axis=1, ddof=0) == 0).sum())
res["quality"] = {
    "straight_lining": straight,
    "scale_missing": int(sc.isna().sum().sum()),
    "dup_rows": int(df.drop(columns=["序号"]).duplicated().sum()),
    "dup_ip": int(df["来自IP"].duplicated().sum()),
    "open_text_vals": df["A16您对顺昌大圣信俗保护、传播或文旅融合还有哪些建议?"].value_counts().head(5).to_dict(),
    "total_score_min": int(df["总分"].min()),
    "total_score_max": int(df["总分"].max()),
    "total_score_mean": float(df["总分"].mean()),
    "scale_sum_min": float(sc.sum(axis=1).min()),
    "scale_sum_max": float(sc.sum(axis=1).max()),
}

# ---------- 2. 单选题频数 ----------
for k, c in SINGLE.items():
    s = pd.to_numeric(df[c], errors="coerce")
    vc = s.value_counts().sort_index()
    res["single"][k] = {
        "title": c,
        "n_option": int(s.nunique()),
        "freq": {str(int(i)): int(v) for i, v in vc.items()},
        "pct": {str(int(i)): round(v / N * 100, 2) for i, v in vc.items()},
        "missing": int(s.isna().sum()),
        "mean": round(float(s.mean()), 3) if s.notna().any() else None,
        "median": float(s.median()) if s.notna().any() else None,
    }

# ---------- 3. 多选题 ----------
for k, (title, _n) in MULTI.items():
    cols = multi_cols(k)
    opts = []
    for c in cols:
        label = re.sub(rf"^{k}[\(（]", "", str(c)).rstrip(")）")
        cnt = int(pd.to_numeric(df[c], errors="coerce").fillna(0).sum())
        opts.append({"label": label, "n": cnt, "pct": round(cnt / N * 100, 1)})
    per_person = df[cols].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
    res["multi"][k] = {
        "title": title,
        "options": sorted(opts, key=lambda x: -x["n"]),
        "avg_selected": round(float(per_person.mean()), 2),
        "max_selected": int(per_person.max()),
        "min_selected": int(per_person.min()),
        "zero_person": int((per_person == 0).sum()),
    }

# ---------- 4. 量表题 ----------
def alpha(frame):
    """Cronbach's α"""
    x = frame.dropna()
    k = x.shape[1]
    if k < 2 or len(x) < 2:
        return None
    var_items = x.var(axis=0, ddof=1).sum()
    var_total = x.sum(axis=1).var(ddof=1)
    if var_total == 0:
        return None
    return round((k / (k - 1)) * (1 - var_items / var_total), 3)


for c in SCALE_COLS:
    v = pd.to_numeric(df[c], errors="coerce")
    vc = v.value_counts().sort_index()
    res["scale"][COL2CODE[c]] = {
        "title": str(c),
        "dim": DIM_OF.get(COL2CODE[c], ""),
        "mean": round(float(v.mean()), 2),
        "sd": round(float(v.std(ddof=1)), 2),
        "median": float(v.median()),
        "min": float(v.min()),
        "max": float(v.max()),
        "freq": {str(int(i)): int(n) for i, n in vc.items()},
        "pct": {str(int(i)): round(n / N * 100, 1) for i, n in vc.items()},
        "agree_pct": round(float((v >= 4).mean() * 100), 1),   # 4+5 = 同意
        "disagree_pct": round(float((v <= 2).mean() * 100), 1),
    }

for d, cols in DIMS.items():
    exist = [CODE2COL[c] for c in cols if c in CODE2COL]
    sub = df[exist].apply(pd.to_numeric, errors="coerce")
    mean_per = sub.mean(axis=1)
    res["dims"][d] = {
        "items": [c for c in cols if c in CODE2COL],
        "n_items": len(exist),
        "mean": round(float(mean_per.mean()), 2),
        "sd": round(float(mean_per.std(ddof=1)), 2),
        "alpha": alpha(sub),
        "agree_pct": round(float((mean_per >= 4).mean() * 100), 1),
    }

res["scale_alpha_all"] = alpha(sc)

# ---------- 5. 交叉：身份/关系 × 维度 ----------
def cross(by, dim):
    d = DIMS[dim]
    cols = [CODE2COL[c] for c in d if c in CODE2COL]
    tmp = df[[by] + cols].copy()
    for c in cols:
        tmp[c] = pd.to_numeric(tmp[c], errors="coerce")
    tmp["score"] = tmp[cols].mean(axis=1)
    g = tmp.groupby(by)["score"].agg(["count", "mean", "std"]).round(2)
    return {str(int(i)): {"n": int(r["count"]), "mean": float(r["mean"]), "sd": float(r["std"]) if pd.notna(r["std"]) else None}
            for i, r in g.iterrows()}


res["cross"] = {
    "A2": {d: cross(SINGLE["A2"], d) for d in DIMS},
    "A3": {d: cross(SINGLE["A3"], d) for d in DIMS},
    "A5": {d: cross(SINGLE["A5"], d) for d in DIMS},
    "A6": {d: cross(SINGLE["A6"], d) for d in DIMS},
}

# ---------- 6. 维度相关 ----------
dim_scores = pd.DataFrame({
    d: df[[CODE2COL[c] for c in cols if c in CODE2COL]].apply(pd.to_numeric, errors="coerce").mean(axis=1)
    for d, cols in DIMS.items()
})
res["corr"] = {a: {b: round(float(dim_scores[a].corr(dim_scores[b])), 3) for b in dim_scores.columns} for a in dim_scores.columns}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)

# ---------- 屏幕摘要 ----------
print(f"样本 n={N} | 字段 {df.shape[1]} | 时间 {res['meta']['submit_start']} ~ {res['meta']['submit_end']}")
print(f"答题时长 中位 {res['meta']['time_median']:.0f}s | 均值 {res['meta']['time_mean']:.0f}s | 区间 {res['meta']['time_min']:.0f}~{res['meta']['time_max']:.0f}s | <60s {res['meta']['time_lt60']} 份")
print(f"IP 省份分布: {res['meta']['ip_provinces']}")
print(f"质量: 直线作答 {straight} 行 | 量表缺失 {res['quality']['scale_missing']} 格 | 重复行 {res['quality']['dup_rows']} | 重复IP {res['quality']['dup_ip']}")
print(f"总分: {res['quality']['total_score_min']}~{res['quality']['total_score_max']} 均值 {res['quality']['total_score_mean']:.1f} | 量表合计 {res['quality']['scale_sum_min']:.0f}~{res['quality']['scale_sum_max']:.0f}")
print()
for k, v in res["single"].items():
    print(f"{k} 选项数={v['n_option']} 缺失={v['missing']} 均值={v['mean']} | {v['freq']}")
print()
for k, v in res["multi"].items():
    print(f"{k} 人均选 {v['avg_selected']} 项 | 0选 {v['zero_person']} 人 | 前三: " +
          "、".join(f"{o['label']} {o['n']}({o['pct']}%)" for o in v["options"][:3]))
print()
print(f"量表整体 Cronbach α = {res['scale_alpha_all']}")
for d, v in res["dims"].items():
    print(f"  {d}: 均值 {v['mean']} SD {v['sd']} α={v['alpha']} 同意率(≥4) {v['agree_pct']}%  题目 {len(v['items'])}")
print()
print("维度相关矩阵:")
print(dim_scores.corr().round(2).to_string())
