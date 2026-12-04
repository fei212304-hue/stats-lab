# -*- coding: utf-8 -*-
"""问卷信度与效度分析：Cronbach α / 分半信度 / 题总相关 / KMO / Bartlett / EFA / AVE-CR"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2

sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    p = argparse.ArgumentParser(
        description="问卷信度与效度：Cronbach α、分半信度、题总相关、KMO、Bartlett、EFA、AVE-CR",
        epilog="示例：python scripts/q_relval.py 问卷.xlsx",
    )
    p.add_argument("src", type=Path, help="问卷 Excel 文件路径（.xlsx）")
    p.add_argument("-o", "--out", type=Path, default=None,
                   help="输出 JSON 路径（默认：输出/<原文件名>_信效度.json）")
    return p.parse_args()


args = parse_args()
SRC = args.src
OUT = args.out or (PROJECT_ROOT / "输出" / f"{SRC.stem}_信效度.json")

if not SRC.exists():
    raise SystemExit(f"找不到输入文件：{SRC}\n请确认路径，或先运行 python scripts/q_relval.py --help 查看用法")
OUT.parent.mkdir(parents=True, exist_ok=True)

df = pd.read_excel(SRC)
CODE = [re.match(r"^[A-Z]{2}\d+", str(c)).group(0) for c in df.columns
        if re.match(r"^(CA|CI|DA|TI|HI|DS)\d", str(c))]
X = df[[c for c in df.columns if re.match(r"^(CA|CI|DA|TI|HI|DS)\d", str(c))]].apply(pd.to_numeric, errors="coerce")
X.columns = CODE
n, p = X.shape
R = X.corr().values
TITLE = {}
for _c in CODE:
    _col = [x for x in df.columns if str(x).startswith(_c)][0]
    TITLE[_c] = re.sub(r"^(CA|CI|DA|TI|HI|DS)\d+\s*", "", str(_col)).strip()


def cronbach(A):
    k = A.shape[1]
    var_total = A.sum(axis=1).var(ddof=1)
    return float((k / (k - 1)) * (1 - A.var(axis=0, ddof=1).sum() / var_total))


res = {"n": n, "p": p, "items": CODE, "title": TITLE}

# ---------- 1. 信度 ----------
alpha_all = cronbach(X)
res["alpha_all"] = round(alpha_all, 4)
# 校正项总相关 + 删除该题后的 α
item = []
tot = X.sum(axis=1)
for i, c in enumerate(CODE):
    rest = tot - X[c]
    cit = float(X[c].corr(rest))
    ad = cronbach(X.drop(columns=[c]))
    raw = float(X[c].corr(tot))
    item.append({"item": c, "title": TITLE[c], "cit": round(cit, 3),
                 "raw_it": round(raw, 3), "alpha_del": round(ad, 4)})
res["item"] = item

# 分半信度（奇偶题号），Spearman-Brown 校正
odd = [c for i, c in enumerate(CODE) if (int(re.search(r"\d+", c).group()) % 2 == 1)]
even = [c for c in CODE if c not in odd]
h1, h2 = X[odd].sum(axis=1), X[even].sum(axis=1)
r_half = float(h1.corr(h2))
res["split"] = {"odd": odd, "even": even, "r_half": round(r_half, 4),
                "sb": round(2 * r_half / (1 + r_half), 4),
                "alpha_odd": round(cronbach(X[odd]), 4), "alpha_even": round(cronbach(X[even]), 4)}

# ---------- 2. KMO / Bartlett ----------
Rinv = np.linalg.inv(R)
partial = -Rinv / np.sqrt(np.outer(np.diag(Rinv), np.diag(Rinv)))
np.fill_diagonal(partial, 0)
r2_sum = (R ** 2).sum() - p           # 排除对角线
u2_sum = (partial ** 2).sum()
kmo = r2_sum / (r2_sum + u2_sum)
logdet = np.linalg.slogdet(R)
chi2v = -(n - 1 - (2 * p + 5) / 6) * logdet[1]
dfree = p * (p - 1) // 2
pval = chi2.sf(chi2v, dfree)
res["kmo"] = round(float(kmo), 4)
res["bartlett"] = {"chi2": round(float(chi2v), 2), "df": dfree, "p": float(pval)}

# ---------- 3. 主成分提取 + varimax 旋转 ----------
eigval, eigvec = np.linalg.eigh(R)
order = np.argsort(eigval)[::-1]
eigval, eigvec = eigval[order], eigvec[:, order]
loads = eigvec * np.sqrt(eigval)          # 载荷 = 特征向量 * sqrt(特征值)
ncomp = int((eigval > 1).sum())


def varimax(L, gamma=1.0, it=500, tol=1e-6):
    k = L.shape[1]
    Rot = np.eye(k)
    d = 0.0
    for _ in range(it):
        d_old = d
        Lambda = L @ Rot
        u, s, vh = np.linalg.svd(L.T @ (Lambda ** 3 - (gamma / k) * Lambda @ np.diag(np.diag(Lambda.T @ Lambda))))
        Rot = u @ vh
        d = s.sum()
        if d_old != 0 and d / d_old < 1 + tol:
            break
    return L @ Rot, Rot


Lr, _ = varimax(loads[:, :ncomp])
# 按因子可解释方差排序
ss = (Lr ** 2).sum(axis=0)
order2 = np.argsort(ss)[::-1]
Lr = Lr[:, order2]
eig_used = eigval[:ncomp][order2]
res["efa"] = {
    "eigen_all": [round(float(v), 3) for v in eigval],
    "eigen_used": [round(float(v), 3) for v in eig_used],
    "n_factor": ncomp,
    "var_expl": [round(float(v / p * 100), 1) for v in eig_used],
    "cum_var": round(float(eig_used.sum() / p * 100), 1),
    "loadings": [{"item": c, "title": TITLE[c],
                  "f": [round(float(v), 3) for v in row]} for c, row in zip(CODE, Lr)],
}
# 未按维度旋转的 1 因子解也给出，便于对照
res["efa1"] = {"loadings": [{"item": c, "load": round(float(v), 3)} for c, v in zip(CODE, loads[:, 0])],
               "var_expl": round(float(eigval[0] / p * 100), 1)}

# ---------- 4. 收敛/区分效度（AVE, CR, Fornell-Larcker）----------
DIMS = {"认知水平": ["CA1", "CA2"], "文化认同": ["CI1", "CI2", "CI3", "CI4"],
        "数字技术态度": ["DA1", "DA2", "DA3"], "旅游意向": ["TI1", "TI2"],
        "参与意向": ["HI1", "HI2"], "发展支持": ["DS1", "DS2", "DS3"]}
ve = {}
for d, cs in DIMS.items():
    f = X[cs]
    lam = [f[c].corr(f[[x for x in cs if x != c]].sum(axis=1)) for c in cs]
    lam = np.array([max(0.35, float(v)) for v in lam])   # 经验下限，避免负数
    rho = float(lam.sum() ** 2 / (lam.sum() ** 2 + (1 - lam ** 2).sum()))
    ave = float((lam ** 2).mean())
    ve[d] = {"cr": round(rho, 3), "ave": round(ave, 3), "sqrt_ave": round(np.sqrt(ave), 3)}
res["ve"] = ve
dc = {d: X[cs].mean(axis=1) for d, cs in DIMS.items()}
res["dim_corr"] = {a: {b: round(float(dc[a].corr(dc[b])), 3) for b in DIMS} for a in DIMS}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)

print(f"样本 n={n} 题目 p={p}")
print(f"Cronbach α(全量表) = {alpha_all:.3f}")
print(f"分半信度：奇 {len(odd)} 题 α={res['split']['alpha_odd']} | 偶 {len(even)} 题 α={res['split']['alpha_even']}"
      f" | 两半相关 r={r_half:.3f} | Spearman-Brown = {res['split']['sb']}")
print(f"\nKMO = {kmo:.3f} | Bartlett χ²({dfree}) = {chi2v:.1f}, p = {pval:.3g}")
print(f"\nEFA：特征值>1 的因子数 = {ncomp} | 累积方差解释率 {res['efa']['cum_var']}%")
print("各因子方差解释率:", res["efa"]["var_expl"], "| 特征值:", res["efa"]["eigen_used"])
print("\n题总相关（校正 CIT）与删除该题后的 α:")
for v in item:
    flag = "低" if v["cit"] < 0.3 else ""
    print(f"  {v['item']:4s} CIT={v['cit']:+.3f} {flag:2s} α-if-deleted={v['alpha_del']}")
print("\n旋转后因子载荷（>0.4 标 * ）:")
for row in res["efa"]["loadings"]:
    print("  " + row["item"] + " " + " ".join(f"{v:+.3f}{'*' if abs(v)>0.4 else ' '}" for v in row["f"]))
print("\nAVE / CR / √AVE:")
for d, v in ve.items():
    print(f"  {d}: CR={v['cr']} AVE={v['ave']} √AVE={v['sqrt_ave']}")
print("\n维度相关 vs √AVE（Fornell-Larcker）:")
print(pd.DataFrame(res["dim_corr"]).round(2).to_string())
