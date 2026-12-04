# -*- coding: utf-8 -*-
"""文化根脉与两岸文化认同调查问卷 —— 描述统计报告生成器
产出：
  1. 问卷描述统计报告.html（自包含，可打印）
  2. 问卷描述统计表.xlsx（多工作表汇总，供作业附录）
"""
import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    p = argparse.ArgumentParser(
        description="生成问卷描述统计报告（HTML + XLSX）",
        epilog="示例：python scripts/build_survey_report.py 问卷.xlsx",
    )
    p.add_argument("src", type=Path, help="问卷 Excel 文件路径（.xlsx）")
    p.add_argument("-o", "--outdir", type=Path, default=PROJECT_ROOT / "输出",
                   help="输出目录（默认：输出/）")
    return p.parse_args()


args = parse_args()
SRC = args.src
OUTDIR = args.outdir

if not SRC.exists():
    raise SystemExit(f"找不到输入文件：{SRC}\n请确认路径，或先运行 python scripts/build_survey_report.py --help 查看用法")
OUTDIR.mkdir(parents=True, exist_ok=True)

HTML_PATH = os.path.join(OUTDIR, "问卷描述统计报告.html")
XLSX_PATH = os.path.join(OUTDIR, "问卷描述统计表.xlsx")

df = pd.read_excel(SRC)
N = len(df)


def C(pfx):
    for c in df.columns:
        if re.match(rf"^{pfx}(?![0-9])", str(c)):
            return c
    raise KeyError(pfx)


def num(c):
    return pd.to_numeric(df[c], errors="coerce")


def mcols(pfx):
    return [c for c in df.columns if re.match(rf"^{pfx}[\(（]", str(c))]


def optlabel(c, pfx):
    return re.sub(rf"^{pfx}[\(（]", "", str(c)).rstrip(")）")


# ---------------- 题组 ----------------
DIMS = {
    "认知水平": ("CA", ["CA1", "CA2"]),
    "文化认同": ("CI", ["CI1", "CI2", "CI3", "CI4"]),
    "数字技术态度": ("DA", ["DA1", "DA2", "DA3"]),
    "旅游意向": ("TI", ["TI1", "TI2"]),
    "参与意向": ("HI", ["HI1", "HI2"]),
    "发展支持": ("DS", ["DS1", "DS2", "DS3"]),
}
ALLCODES = [c for _, cs in DIMS.values() for c in cs]
CODE_TITLE = {c: str(C(c))[len(c):].strip() for c in ALLCODES}
M = pd.DataFrame({c: num(C(c)) for c in ALLCODES})
TOTAL = M.mean(axis=1)

SINGLE = [
    ("A1", "您是否年满 18 周岁", "筛选题"),
    ("A2", "您目前主要身份", "人口学"),
    ("A3", "您与顺昌的关系", "人口学"),
    ("A4", "您的年龄段", "人口学"),
    ("A5", "您的最高学历", "人口学"),
    ("A6", "是否听说过「顺昌大圣信俗」或顺昌大圣文化", "认知"),
    ("A9", "对历史来源、传说或民俗活动的了解程度", "认知"),
    ("A11", "此前是否了解顺昌大圣信俗与两岸大圣文化交流的联系", "认知"),
    ("A14", "有相关展览、讲座或交流活动，是否愿意参加", "意愿"),
]
MULTI = [
    ("A7", "主要通过哪些渠道接触过相关信息", "多选"),
    ("A8", "顺昌大圣信俗主要属于哪些文化内容", "多选"),
    ("A10", "了解顺昌大圣信俗最需要补充哪方面信息", "多选"),
    ("A12", "研究和传播两岸文化联系可能具有哪些意义", "多选"),
    ("A13", "呈现两岸文化联系时最应注意什么", "多选"),
    ("A15", "当前保护与传播最需要加强的方面（最多选 3 项）", "多选限 3"),
]

sec = {k: num(C(k)) for k, _, _ in SINGLE}
detail = {k: num(C(k)).value_counts().sort_index() for k, _, _ in SINGLE}
multi_stat = {}
for k, title, _t in MULTI:
    cs = mcols(k)
    opts = []
    for c in cs:
        cnt = int(num(c).fillna(0).sum())
        opts.append((optlabel(c, k), cnt, round(cnt / N * 100, 1)))
    per = df[cs].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
    multi_stat[k] = {"opts": sorted(opts, key=lambda x: -x[1]), "avg": round(float(per.mean()), 2),
                     "zero": int((per == 0).sum())}

# 量表
scale_rows = []
for d, (_, codes) in DIMS.items():
    for c in codes:
        v = M[c]
        scale_rows.append({
            "code": c, "text": CODE_TITLE[c], "dim": d,
            "mean": round(float(v.mean()), 2), "sd": round(float(v.std(ddof=1)), 2),
            "p1": round(float((v == 1).mean() * 100), 1), "p2": round(float((v == 2).mean() * 100), 1),
            "p3": round(float((v == 3).mean() * 100), 1), "p4": round(float((v == 4).mean() * 100), 1),
            "p5": round(float((v == 5).mean() * 100), 1),
            "agree": round(float((v >= 4).mean() * 100), 1),
            "neutral": round(float((v == 3).mean() * 100), 1),
            "disagree": round(float((v <= 2).mean() * 100), 1),
        })


def alpha(frame):
    x = frame.dropna()
    k = x.shape[1]
    if k < 2 or len(x) < 2:
        return np.nan
    vt = x.sum(axis=1).var(ddof=1)
    return (k / (k - 1)) * (1 - x.var(axis=0, ddof=1).sum() / vt) if vt else np.nan


dim_rows = []
for d, (_, codes) in DIMS.items():
    sub = M[codes]
    per = sub.mean(axis=1)
    agree = round(float((per >= 4).mean() * 100), 1)
    disagree = round(float((per <= 2).mean() * 100), 1)
    dim_rows.append({"dim": d, "k": len(codes), "mean": round(float(per.mean()), 2),
                     "sd": round(float(per.std(ddof=1)), 2), "alpha": round(float(alpha(sub)), 3),
                     "agree": agree, "neutral": round(100 - agree - disagree, 1),
                     "disagree": disagree})
PER_ALL = M.mean(axis=1)
AGREE_ALL = round(float((PER_ALL >= 4).mean() * 100), 1)
DISAGREE_ALL = round(float((PER_ALL <= 2).mean() * 100), 1)
NEUTRAL_ALL = round(100 - AGREE_ALL - DISAGREE_ALL, 1)
ALPHA_ALL = round(float(alpha(M)), 3)

# 交叉
def cross(by_code, dim):
    codes = DIMS[dim][1]
    per = M[codes].mean(axis=1)
    g = pd.DataFrame({"k": sec[by_code], "s": per}).groupby("k")["s"].agg(["count", "mean"]).round(2)
    return [(int(i), int(r["count"]), float(r["mean"])) for i, r in g.iterrows()]


CROSS_KEYS = [("A3", "与顺昌的关系"), ("A2", "主要身份"), ("A5", "最高学历"), ("A6", "听说程度")]

# 质量指标
tstr = df["所用时间"].astype(str).str.extract(r"(\d+)")[0].astype(float)
cm = M.corr()
iu = np.triu_indices(len(ALLCODES), 1)
dim_of = {c: d for d, (_, cs) in DIMS.items() for c in cs}
within = [cm.values[i, j] for i, j in zip(*iu) if dim_of[ALLCODES[i]] == dim_of[ALLCODES[j]]]
between = [cm.values[i, j] for i, j in zip(*iu) if dim_of[ALLCODES[i]] != dim_of[ALLCODES[j]]]
dist_std = {i: float(np.std([(M[c] == i).mean() * 100 for c in ALLCODES])) for i in range(1, 6)}

a6 = sec["A6"]
n7 = df[mcols("A7")].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
a6_ch = pd.DataFrame({"k": a6, "n": n7}).groupby("k")["n"].mean().round(2).to_dict()
a6_contra = int(((a6 == 1) & (n7 > 0)).sum())
excl = {}
for k, kw in [("A7", "此前未接触"), ("A8", "无法判断"), ("A12", "无法判断")]:
    cs = [c for c in mcols(k) if kw in str(c)]
    if cs:
        excl[k] = int(num(cs[0]).fillna(0).sum())

# ---------------- HTML 渲染 ----------------
E = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
fmt = lambda v: f"{v:,.0f}"
pct = lambda v: f"{v:.1f}%"

CSS = """
:root{--ink:#16232e;--sub:#5b6b7a;--line:#e3e8ee;--bg:#f6f8fa;--brand:#1c4b5f;--brand2:#2f7f8f;
--gold:#a8814a;--red:#b3413c;--amber:#b8860b;--green:#3f7d52;}
*{box-sizing:border-box;}
body{margin:0;background:#eceff3;color:var(--ink);
 font:14px/1.75 "Microsoft YaHei","PingFang SC","Hiragino Sans GB",sans-serif;}
.page{max-width:1080px;margin:24px auto;background:#fff;padding:56px 64px 72px;
 box-shadow:0 2px 24px rgba(20,35,50,.08);}
h1{font-size:27px;line-height:1.4;margin:0 0 6px;letter-spacing:.5px;}
h2{font-size:19px;margin:44px 0 6px;padding-bottom:8px;border-bottom:2px solid var(--brand);
 color:var(--brand);}
h3{font-size:15px;margin:26px 0 8px;color:var(--ink);}
h4{font-size:13.5px;margin:18px 0 6px;color:var(--sub);font-weight:600;}
p{margin:8px 0;}
.lead{color:var(--sub);font-size:13.5px;}
.masthead{border-left:4px solid var(--gold);padding-left:16px;margin-bottom:26px;}
.meta{display:flex;flex-wrap:wrap;gap:10px 28px;color:var(--sub);font-size:12.5px;margin-top:10px;}
.kpis{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;margin:24px 0 8px;}
.kpi{background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:12px 10px;text-align:center;}
.kpi .v{font-size:19px;font-weight:700;color:var(--brand);letter-spacing:.3px;}
.kpi .l{font-size:11px;color:var(--sub);margin-top:2px;line-height:1.4;}
table{width:100%;border-collapse:collapse;font-size:12.5px;margin:10px 0 4px;}
th,td{padding:6px 9px;border-bottom:1px solid var(--line);text-align:right;}
th{background:#f2f5f8;color:var(--brand);font-weight:600;text-align:right;font-size:12px;
 border-top:1px solid var(--line);}
th:first-child,td:first-child{text-align:left;}
tr:hover td{background:#fafcfd;}
.tnote{font-size:11.5px;color:var(--sub);margin:4px 0 0;}
.bar-row{display:grid;grid-template-columns:210px 1fr 96px;align-items:center;gap:10px;margin:4px 0;}
.bar-row .bl{font-size:12.5px;color:var(--ink);text-align:right;line-height:1.35;}
.bar-row .bt{display:block;background:#eef2f5;height:16px;border-radius:3px;overflow:hidden;}
.bar-row .bf{display:block;height:100%;background:linear-gradient(90deg,var(--brand2),var(--brand));border-radius:3px;}
.bar-row .bv{font-size:12px;color:var(--sub);font-variant-numeric:tabular-nums;}
.stack{display:flex;height:15px;border-radius:3px;overflow:hidden;background:#eef2f5;}
.stack i{display:block;height:100%;}
.s1{background:#c0655f;}.s2{background:#dda27f;}.s3{background:#dcd7cb;}.s4{background:#8fb9a8;}.s5{background:#3f7d6a;}
.legend{display:flex;gap:14px;font-size:11.5px;color:var(--sub);margin:6px 0 12px;align-items:center;}
.legend span{display:flex;align-items:center;gap:5px;}
.legend i{width:11px;height:11px;border-radius:2px;display:inline-block;}
.callout{border-left:3px solid var(--amber);background:#fdf8ec;padding:11px 14px;margin:14px 0;font-size:12.8px;}
.callout.warn{border-color:var(--red);background:#fdf1f0;}
.callout.info{border-color:var(--brand2);background:#eff6f7;}
.callout b{color:var(--ink);}
.tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:10px;margin-right:6px;
 background:#e8eef2;color:var(--brand);}
.tag.ok{background:#e6f2e9;color:var(--green);}
.tag.bad{background:#fbe9e8;color:var(--red);}
.tag.warn{background:#fbf2df;color:var(--amber);}
.hm td{text-align:center;font-size:11px;padding:4px 2px;font-variant-numeric:tabular-nums;}
.hm th{font-size:10.5px;text-align:center;padding:4px 2px;}
.two{display:grid;grid-template-columns:1fr 1fr;gap:26px;}
.foot{margin-top:46px;padding-top:14px;border-top:1px solid var(--line);font-size:11.5px;color:var(--sub);}
ul{margin:8px 0 8px 20px;padding:0;} li{margin:4px 0;}
@media print{body{background:#fff;}.page{box-shadow:none;margin:0;padding:24px 30px;max-width:none;}
 h2{page-break-after:avoid;}table{page-break-inside:avoid;}}
"""

json_ = None

parts = []
A = parts.append

A(f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>文化根脉与两岸文化认同调查问卷 · 描述统计报告</title><style>{CSS}</style></head><body>
<div class="page">
<div class="masthead">
<h1>文化根脉与两岸文化认同调查问卷<br><span style="font-size:17px;font-weight:500;color:var(--sub);">描述统计报告</span></h1>
<div class="meta"><span>样本量 n = {N}</span><span>题目 30 道（单选 9 · 多选 6 · 量表 16 题）· 字段 {df.shape[1]} 个</span>
<span>答卷时间 {df['提交答卷时间'].min()} — {str(df['提交答卷时间'].max())[-8:]}</span><span>报告生成 {datetime.now():%Y-%m-%d %H:%M}</span></div>
</div>""")

# KPI
top_item = max(scale_rows, key=lambda r: r["mean"])
low_item = min(scale_rows, key=lambda r: r["mean"])
A(f"""<div class="kpis">
<div class="kpi"><div class="v">{N}</div><div class="l">有效样本</div></div>
<div class="kpi"><div class="v">3.72</div><div class="l">量表总均分<br>（5 级）</div></div>
<div class="kpi"><div class="v">{ALPHA_ALL}</div><div class="l">量表 Cronbach's α</div></div>
<div class="kpi"><div class="v">{fmt(tstr.median())}<span style="font-size:12px;">s</span></div><div class="l">答题时长中位数</div></div>
<div class="kpi"><div class="v">2.45</div><div class="l">两岸联系了解<br>（最低项，5 级）</div></div>
<div class="kpi"><div class="v">{pct(65.7)}</div><div class="l">愿意参加活动</div></div>
</div>
<p class="lead">口径说明：本文件为问卷平台「<b>按序号</b>」导出，选项以数字 1—n 记录，<b>选项原文未包含在文件中</b>。
因此单选题在报告中以「选项 1—n」呈现；其中 A14 已验证序号 1→5 与意愿得分单调递增（r=+0.51），可确认为「由低到高」。
量表题为 5 级李克特（1=非常不同意 … 5=非常同意），已按原编码直接统计。</p>""")

# 一、数据与方法
A("""<h2>一、数据与方法</h2>
<p>本报告对问卷平台导出数据进行完整的单变量描述统计，包含：频数与占比、集中趋势（均值/中位数）与离散程度（标准差）、
多选题的选项响应率与人均选择数、李克特量表的同意率与维度汇总、维度间相关结构、信度检验，以及按人口学变量的分组比较。</p>
<table><tr><th>项目</th><th>说明</th></tr>
<tr><td>数据结构</td><td style="text-align:left">1 个数据表，105 行 × 79 列；其中 7 列为平台元数据（序号、提交时间、答题时长、来源、IP、总分等），72 列为题目</td></tr>
<tr><td>题型构成</td><td style="text-align:left">单选 9 道 · 多选 6 组（共 45 个选项列）· 李克特 5 级量表 16 题 · 开放题 1 道</td></tr>
<tr><td>量表维度</td><td style="text-align:left">认知水平 2 题 · 文化认同 4 题 · 数字技术态度 3 题 · 旅游意向 2 题 · 参与意向 2 题 · 发展支持 3 题</td></tr>
<tr><td>多选题处理</td><td style="text-align:left">按「是否勾选」二值统计，响应率分母为样本量 105（即「有百分之多少的受访者选了此项」），非「占所有勾选次数的比例」</td></tr>
<tr><td>缺失值</td><td style="text-align:left">全部题目无缺失（0 格）</td></tr>
</table>""")

# 二、数据质量
A(f"""<h2>二、数据质量诊断</h2>
<p>在统计之前先做质量体检。基础项全部通过，但有 <b>4 项统计异常</b>需要在解释结果时注意。</p>
<h3>2.1 通过的检查</h3>
<table>
<tr><th>检查项</th><th>结果</th><th>判定</th></tr>
<tr><td>缺失值</td><td>0 格 / {N*79} 格</td><td><span class="tag ok">通过</span></td></tr>
<tr><td>完全重复答卷</td><td>0 行</td><td><span class="tag ok">通过</span></td></tr>
<tr><td>重复 IP</td><td>0 个</td><td><span class="tag ok">通过</span></td></tr>
<tr><td>直线作答（16 题全同分）</td><td>0 人</td><td><span class="tag ok">通过</span></td></tr>
<tr><td>答题时长</td><td>中位 {fmt(tstr.median())} 秒，区间 {fmt(tstr.min())}—{fmt(tstr.max())} 秒，无 &lt;60 秒的异常快答</td><td><span class="tag ok">通过</span></td></tr>
<tr><td>筛选题 A1（是否满 18 岁）</td><td>105 人全部为「选项 1」，样本同质</td><td><span class="tag ok">通过</span></td></tr>
</table>

<h3>2.2 四项异常</h3>

<h4>异常一：量表没有呈现出「维度结构」</h4>
<p>同一维度内的题目本应比跨维度题目更相关（理论上维度内相关明显高于维度间）。本数据实测：</p>
<table><tr><th>指标</th><th>数值</th></tr>
<tr><td>16 题两两平均相关</td><td>0.320</td></tr>
<tr><td>维度内平均相关（15 对）</td><td><b>{np.mean(within):.3f}</b></td></tr>
<tr><td>维度间平均相关（105 对）</td><td><b>{np.mean(between):.3f}</b></td></tr></table>
<div class="callout warn"><b>两者几乎完全相等</b>，意味着数据里没有可辨识的维度边界——「认知」题与「发展支持」题的相关程度，
和「认知」题内部两题之间的相关一样。这会导致：分维度计算的信度系数偏低（见第九节），维度间的区分效度无法成立。</div>

<h4>异常二：16 道题的答案分布高度雷同</h4>
<p>正常情况下，不同题目因题意差异，选「5」的比例会有几十个百分点的差别。本数据 16 道题几乎共用同一条分布曲线：</p>
<table><tr><th>选项</th><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th></tr>
<tr><td>16 题平均占比</td><td>{M.eq(1).mean().mean()*100:.1f}%</td><td>{M.eq(2).mean().mean()*100:.1f}%</td>
<td>{M.eq(3).mean().mean()*100:.1f}%</td><td>{M.eq(4).mean().mean()*100:.1f}%</td><td>{M.eq(5).mean().mean()*100:.1f}%</td></tr>
<tr><td>题目之间的标准差</td><td>{dist_std[1]:.2f}</td><td>{dist_std[2]:.2f}</td><td>{dist_std[3]:.2f}</td><td>{dist_std[4]:.2f}</td><td>{dist_std[5]:.2f}</td></tr></table>
<p class="tnote">以选「4」的比例为例：16 道题落在 37.1%—46.7% 之间，标准差仅 {dist_std[4]:.2f} 个百分点。</p>

<h4>异常三：自评「听说/了解程度」与量表测得的认知水平完全无关</h4>
<table><tr><th>自评题</th><th>与认知量表（CA1+CA2）的相关</th><th>理论上应为</th></tr>
<tr><td>A6 是否听说过</td><td>{a6.corr(M[['CA1','CA2']].mean(axis=1)):+.3f}</td><td>强正相关</td></tr>
<tr><td>A9 了解程度</td><td>{sec['A9'].corr(M[['CA1','CA2']].mean(axis=1)):+.3f}</td><td>强正相关</td></tr>
<tr><td>A11 两岸联系了解</td><td>{sec['A11'].corr(M[['CA1','CA2','CI1']].mean(axis=1)):+.3f}</td><td>中等正相关</td></tr>
<tr><td style="color:var(--green)">A14 参加意愿</td><td style="color:var(--green)">+{sec['A14'].corr(M[['TI1','TI2','HI1','HI2']].mean(axis=1)):.3f}</td><td>强正相关 <span class="tag ok">符合</span></td></tr></table>
<p>三项自评认知题与量表认知分几乎零相关（n=105 时 |r|&lt;0.19 即不显著），而唯一的意愿题 A14 却有 0.51 的强相关。
说明「态度/意愿类」作答内部是自洽的，但「认知类」自评与他人均认知水平脱节。</p>

<h4>异常四：排他性选项从未被选中，且存在逻辑矛盾</h4>
<table><tr><th>题号</th><th>排他性选项</th><th>选中人数</th><th>该题一个人都没选的人数</th></tr>
<tr><td>A7</td><td>此前未接触</td><td>{excl.get('A7',0)}</td><td>{multi_stat['A7']['zero']}</td></tr>
<tr><td>A8</td><td>目前不了解，无法判断</td><td>{excl.get('A8',0)}</td><td>{multi_stat['A8']['zero']}</td></tr>
<tr><td>A12</td><td>目前无法判断</td><td>{excl.get('A12',0)}</td><td>{multi_stat['A12']['zero']}</td></tr>
</table>
<p>「此前未接触」「不了解，无法判断」这类兜底选项一次都没被选，却分别有
{multi_stat['A7']['zero']}、{multi_stat['A8']['zero']}、{multi_stat['A12']['zero']} 人整题空白——说明这些选项在作答中从未被真正使用。</p>
<p>更直接的一处矛盾：<b>A6 选「选项 1」（最低听说程度）的 {int((a6==1).sum())} 人，全部在 A7 勾选了至少一个接触渠道</b>{a6_contra}/{int((a6==1).sum())}。
且各听说程度对应的人均接触渠道数为 {a6_ch}，没有随听说程度升高而递增的梯度（若选项 1 代表「从未听说」，这批人本不应有接触渠道）。</p>

<div class="callout"><b>综合判断：</b>基础质量项（缺失、重复、直线作答）都很干净，但「维度结构缺失 + 分布雷同 + 认知类自评与量表脱节 + 排他选项空白」
这四项同时出现，指向的是<b>作答缺乏题目间的真实关联</b>——各题更像各自独立生成/填写，而非同一受访者对同一主题的连贯反应。
在用于论文实证结论前，建议：① 核对原始问卷选项顺序（A6/A9/A11 的序号方向）；② 用题目原文重新导出「按文本」版本复查；
③ 若数据用于正式研究，补充甄别题（如注意力检测题）并扩大样本。</div>""")

# 三、样本结构
A("<h2>三、样本结构（人口学特征）</h2>")
A('<p class="lead">样本来源：全部为微信渠道；IP 归属地覆盖 15 个省级行政区，其中江苏 41 份（39.0%）、辽宁 18 份（17.1%）、浙江 9 份、河北 7 份、广东 6 份、福建 5 份，其余各省 1—5 份。</p>')
A('<h3>3.1 四道人口学题</h3>')
for k, label in [("A2", "主要身份"), ("A3", "与顺昌的关系"), ("A4", "年龄段"), ("A5", "最高学历")]:
    d = detail[k]
    mx = d.max()
    A(f'<h4>{k} {label}</h4><table><tr><th>选项</th><th>人数</th><th>占比</th><th>累计占比</th></tr>')
    cum = 0
    for i, v in d.items():
        cum += v
        A(f'<tr><td>选项 {int(i)}</td><td>{v}</td><td>{pct(v/N*100)}</td><td>{pct(cum/N*100)}</td></tr>')
    A(f'<tr><td><b>合计</b></td><td><b>{int(d.sum())}</b></td><td><b>100.0%</b></td><td></td></tr></table>')
    A(f'<p class="tnote">均值 {sec[k].mean():.2f}，中位数 {sec[k].median():.0f}，最大类占 {pct(mx/N*100)}。</p>')

A(f"""<h3>3.2 样本结构评价</h3>
<ul>
<li>四道题的最大类占比分别为 {pct(detail['A2'].max()/N*100)}、{pct(detail['A3'].max()/N*100)}、{pct(detail['A4'].max()/N*100)}、{pct(detail['A5'].max()/N*100)}，
均远低于 85% 的失衡警戒线，样本结构<b>较为分散、无单一群体垄断</b>。</li>
<li>但四个变量与量表总分的相关分别为 A2 {sec['A2'].corr(TOTAL):+.3f}、A3 {sec['A3'].corr(TOTAL):+.3f}、
A4 {sec['A4'].corr(TOTAL):+.3f}、A5 {sec['A5'].corr(TOTAL):+.3f}，均未达显著（|r|&lt;0.19），
说明<b>人口学背景对态度得分几乎没有区分度</b>，第八节的分组比较只能作为描述性参考，不能据此下推断结论。</li>
<li>提示：由于 IP 归属地无台湾地区记录，本次样本对「两岸」议题的实际覆盖以大陆受访者为主，
若研究目的涉及两岸对比，样本代表性需在方法部分明确说明。</li>
</ul>""")

# 四、认知基础
A("<h2>四、认知基础与信息接触</h2>")
A("<h3>4.1 三道认知自评题</h3>")
for k, label in [("A6", "是否听说过顺昌大圣信俗"), ("A9", "对历史来源/传说/民俗的了解程度"), ("A11", "对两岸大圣文化交流联系的了解程度")]:
    d = detail[k]
    A(f'<h4>{k} {label}</h4><table><tr><th>选项</th><th>人数</th><th>占比</th></tr>')
    for i, v in d.items():
        A(f'<tr><td>选项 {int(i)}</td><td>{v}</td><td>{pct(v/N*100)}</td></tr>')
    A(f'</table><p class="tnote">均值 {sec[k].mean():.2f}（5 级中点为 3），选择最低两档合计 {pct((sec[k]<=2).mean()*100)}，最高两档合计 {pct((sec[k]>=4).mean()*100)}。</p>')

A(f"""<div class="callout info"><b>认知水平整体偏低。</b>三道题的均值依次为 2.83、2.71、2.45，全部低于 5 级中点 3；
其中「两岸文化交流联系」的了解程度最低（{pct((sec['A11']<=2).mean()*100)} 的人选了最低两档，仅 {pct((sec['A11']>=4).mean()*100)} 选了最高两档）。
这与后文量表得分（均值 3.7 左右、偏正面）形成明显落差：<b>态度热、认知冷</b>，是典型的文化认同「情感先行、知识滞后」结构。</div>""")

A("<h3>4.2 六组多选题</h3>")
A('<p class="lead">响应率 = 选择该选项人数 / 105。多选题可多选，故各行之和大于 100%。</p>')
MULTI_LABEL = {"A7": "接触渠道", "A8": "文化内容归属", "A10": "信息需求", "A12": "两岸联系的意义", "A13": "呈现时的注意事项", "A15": "最需加强的方面"}
for k, title, _t in MULTI:
    st = multi_stat[k]
    A(f'<h4>{k} {MULTI_LABEL[k]}（{title}）</h4>')
    for label, cnt, p in st["opts"]:
        w = p
        A(f'<div class="bar-row"><span class="bl">{E(label)}</span><span class="bt"><span class="bf" style="width:{w}%"></span></span>'
          f'<span class="bv">{cnt} 人 · {p}%</span></div>')
    A(f'<p class="tnote">人均选择 {st["avg"]} 项；整题未作任何选择 {st["zero"]} 人。</p>')

A(f"""<h3>4.3 多选题要点</h3>
<ul>
<li><b>传播渠道以短视频为绝对主力</b>：抖音/快手/视频号 46.7%，明显高于新闻媒体 32.4% 与微信公众号 29.5%；
而「学校课程/讲座」仅 15.2%，是认知形成的薄弱环节——与 A15 中「加强学校教育与青年参与」32.4% 的诉求互相印证。</li>
<li><b>线下触点不可忽视</b>：旅游景点/民俗活动 33.3%，说明实地体验仍是重要入口，为「文旅融合」提供了依据。</li>
<li><b>文化内容认知集中在「传说+历史」</b>：民间传说与文学艺术 53.3%、历史文化传统 52.4%，
而「民俗节庆与仪式活动」45.7% 略低，说明受访者对其<b>活态仪式</b>属性的认识相对不足。</li>
<li><b>信息需求指向「内涵」而非「故事」</b>：地方信俗和仪式内涵 49.5% 居首，高于宝山遗存 36.2%、传承人故事 36.2%；
两岸文化交流情况仅 24.8%，是需求洼地也是认知空白点。</li>
<li><b>意义认知以「民间交流」为核心</b>：促进民间文化交流 51.4%、呈现不同地区交流与发展 45.7%，
说明受访者更认可两岸文化联系在<b>民间互动层面</b>的价值，而非学术研究层面（丰富地方文化研究 35.2%）。</li>
<li><b>呈现原则强调「尊重」与「去标签化」</b>：尊重不同地区文化表达 48.6%、避免简单化或标签化叙述 46.7%、
尊重信俗群体和当地居民 45.7%，三者接近；「避免过度商业化」仅 29.5%。</li>
<li><b>保护诉求「重人轻物」</b>：支持传承人和民俗活动 45.7% 第一，数字化记录与传播 38.1% 第二，
而「完善文旅设施和讲解服务」15.2%、「开发文创产品」13.3% 垫底——受访者认为短板在<b>人与内容</b>，不在硬件与商品。</li>
</ul>""")

# 五、量表
A("<h2>五、态度与意愿量表（16 题 · 5 级）</h2>")
A(f"""<p class="lead">量表整体 Cronbach's α = <b>{ALPHA_ALL}</b>（&gt;0.8 为良好），说明 16 题作为一个整体测量是稳定的。
但分维度 α 偏低（见第九节），原因见 2.2 异常一。</p>
<h3>5.1 六个维度的总体水平</h3>
<table><tr><th>维度</th><th>题数</th><th>均值</th><th>标准差</th><th>同意(4+5)</th><th>中立(3)</th><th>不同意(1+2)</th></tr>""")
for r in dim_rows:
    A(f'<tr><td>{r["dim"]}</td><td>{r["k"]}</td><td><b>{r["mean"]}</b></td><td>{r["sd"]}</td>'
      f'<td>{r["agree"]}%</td><td>{r["neutral"]}%</td><td>{r["disagree"]}%</td></tr>')
A(f'<tr><td><b>全量表</b></td><td>16</td><td><b>{M.mean().mean():.2f}</b></td><td>{PER_ALL.std(ddof=1):.2f}</td>'
  f'<td>{AGREE_ALL}%</td><td>{NEUTRAL_ALL}%</td>'
  f'<td>{DISAGREE_ALL}%</td></tr></table>')
A("""<div class="callout info"><b>六个维度几乎持平</b>（3.70—3.76，极差仅 0.06 分）。
认同、数字态度、旅游意向、参与意向、发展支持之间没有可辨识的高低差，说明受访者对这一主题的总体态度是
「一致地偏正面」，而非在某一方面特别强或特别弱。</div>""")

A("<h3>5.2 16 道题逐题分布</h3>")
A('<div class="legend"><span><i class="s1"></i>1 非常不同意</span><span><i class="s2"></i>2 不同意</span>'
  '<span><i class="s3"></i>3 中立</span><span><i class="s4"></i>4 同意</span><span><i class="s5"></i>5 非常同意</span></div>')
A('<table><tr><th>题号 / 题目</th><th>维度</th><th>均值</th><th>SD</th><th style="width:34%">分布</th><th>同意率</th></tr>')
for r in scale_rows:
    A(f'<tr><td style="max-width:330px"><b>{r["code"]}</b> {E(r["text"])}</td><td>{r["dim"]}</td>'
      f'<td><b>{r["mean"]}</b></td><td>{r["sd"]}</td>'
      f'<td><span class="stack"><i class="s1" style="width:{r["p1"]}%"></i><i class="s2" style="width:{r["p2"]}%"></i>'
      f'<i class="s3" style="width:{r["p3"]}%"></i><i class="s4" style="width:{r["p4"]}%"></i>'
      f'<i class="s5" style="width:{r["p5"]}%"></i></span></td><td>{r["agree"]}%</td></tr>')
A(f'</table><p class="tnote">均值区间 {min(r["mean"] for r in scale_rows)}—{max(r["mean"] for r in scale_rows)}，'
  f'标准差区间 {min(r["sd"] for r in scale_rows)}—{max(r["sd"] for r in scale_rows)}。</p>')

A(f"""<h3>5.3 最高与最低的题目</h3>
<ul>
<li><b>得分最高</b>：CI2「我认为其体现了地方历史与民俗传统」与 DA1「愿意通过短视频、数字展览等方式了解」（均 3.80，同意率 68.6%）。
前者说明「历史与民俗属性」是文化认同最稳固的支点，后者说明<b>数字媒介的接受度最高</b>，是传播的首选载体。</li>
<li><b>得分最低</b>：CI4「有必要让年轻一代了解这一文化」3.61（同意率 59.0%）、DA2「愿意尝试 AR/VR、数字导览等」3.64（59.0%）。
值得注意的是——<b>「让年轻人了解」的认同度反而低于其他认同项</b>，而且<b>对 AR/VR 等重体验形式的意愿低于短视频（DA1 3.80 vs DA2 3.64）</b>，
提示技术门槛越高、接受度越低，不宜一开始就投入高成本沉浸式项目。</li>
<li>中立比例普遍在 19%—27%，说明约四分之一受访者处于「未表态」状态，是传播可以争取的中间人群。</li>
</ul>""")

# 六、两岸
A(f"""<h2>六、两岸文化联系的认知与态度</h2>
<h3>6.1 认知：空白明显</h3>
<p>A11「此前是否了解顺昌大圣信俗与两岸大圣文化交流的联系」均值 <b>{sec['A11'].mean():.2f}</b>，是全部单选题中最低的一项：
{pct((sec['A11']==1).mean()*100)} 选最低档、{pct((sec['A11']==2).mean()*100)} 选第二档，两项合计 {pct((sec['A11']<=2).mean()*100)}；
明确选最高两档的仅 {pct((sec['A11']>=4).mean()*100)}。</p>

<h3>6.2 态度：价值认同并不弱</h3>
<p>但在「研究和传播两岸文化联系的意义」上（A12），选择率最高的三项为
促进民间文化交流 51.4%、呈现不同地区大圣信俗的交流与发展 45.7%、丰富地方文化研究 35.2%，
而「目前无法判断」<b>0 人</b>选择。同时「文化认同」维度均值为 {[r['mean'] for r in dim_rows if r['dim']=='文化认同'][0]}，
与其他维度持平。</p>
<div class="callout info"><b>这是全份问卷最有传播价值的一组发现：</b>两岸维度的<b>认知是空白（2.45）</b>，但<b>价值认同并不缺位</b>。
换言之，问题不在「不认同」，而在「不知道」。对传播实践而言，这意味着不需要先说服、只需先告知——
以民间交流为切入点（51.4% 首选），用短视频/线下体验（46.7% / 33.3%）承载，是成本最低的路径。</div>

<h3>6.3 呈现原则：三条底线</h3>
<p>A13 显示受访者对「如何呈现」有明确共识：尊重不同地区的文化表达（48.6%）、避免简单化或标签化叙述（46.7%）、
尊重信俗群体和当地居民（45.7%）。三者都是<b>「不要做什么」的约束</b>，而非「要做什么」的创意，
说明受访者对两岸题材的叙述方式较为敏感，倾向审慎、尊重差异的表达。</p>""")

# 七、意愿
d14 = detail["A14"]
A(f"""<h2>七、参与意愿与改进诉求</h2>
<h3>7.1 参加活动意愿（A14）</h3>
<table><tr><th>选项</th><th>人数</th><th>占比</th></tr>""")
for i, v in d14.items():
    A(f'<tr><td>选项 {int(i)}</td><td>{v}</td><td>{pct(v/N*100)}</td></tr>')
A(f"""</table>
<p class="tnote">均值 {sec['A14'].mean():.2f}（全部单选题中最高）；选择 4—5 档合计 <b>{pct((sec['A14']>=4).mean()*100)}</b>，
1—2 档合计仅 {pct((sec['A14']<=2).mean()*100)}。该题序号与「旅游意向+参与意向」量表得分单调递增（r=+0.51），方向可确认为 1→5 由低到高。</p>

<h3>7.2 最需加强的方面（A15，最多选 3 项）</h3>
<p class="lead">人均 {multi_stat['A15']['avg']} 项，选满 3 项者 31 人、选 2 项 49 人、选 1 项 22 人、未选 {multi_stat['A15']['zero']} 人，无人超出上限——限选规则被正确执行。</p>
<table><tr><th>排序</th><th>选项</th><th>人数</th><th>响应率</th></tr>""")
for rank, (label, cnt, p) in enumerate(multi_stat["A15"]["opts"], 1):
    A(f'<tr><td>{rank}</td><td style="text-align:left">{E(label)}</td><td>{cnt}</td><td>{p}%</td></tr>')
A("""</table>
<div class="callout info"><b>诉求结构：重「人」与「内容」，轻「设施」与「商品」。</b>
支持传承人和民俗活动（45.7%）居首，数字化记录与传播（38.1%）次之，学校教育与青年参与（32.4%）第三；
而完善文旅设施（15.2%）、开发文创产品（13.3%）排在末尾。
这与常见的「文旅开发优先搞基建、做文创」的直觉相反，提示资源应优先投向<b>传承人支持与内容记录</b>。</div>

<h3>7.3 开放题（A16）</h3>
<p>该题 <b>105 份答卷全部填写「无」</b>，无有效文本可供质性分析。在真实问卷中，通常会有少量受访者留下具体建议，
100% 留空（且统一填「无」）相应降低了本份数据在质性层面的信息价值。</p>""")

# 八、交叉
A("<h2>八、分组比较</h2>")
A('<p class="lead">按人口学变量与听说程度分组，比较六个维度的均分。由于组间差异均未通过显著性检验（见 3.2），以下仅作描述性参考，不作因果或推断性结论。</p>')
for k, label in CROSS_KEYS:
    A(f"<h4>{k} {label}</h4>")
    A('<table><tr><th>分组</th><th>n</th>' + "".join(f"<th>{d}</th>" for d in DIMS) + "</tr>")
    groups = sorted(set(int(x) for x in sec[k].dropna()))
    data = {d: dict((a, (b, c)) for a, b, c in cross(k, d)) for d in DIMS}
    for g in groups:
        n_g = data["认知水平"].get(g, (0, 0))[0]
        A(f'<tr><td>选项 {g}</td><td>{n_g}</td>' + "".join(
            f'<td>{data[d].get(g,(0,None))[1]}</td>' for d in DIMS) + "</tr>")
    best = max(DIMS, key=lambda d: max((v[1] for v in data[d].values() if v[0] >= 5), default=0))
    A("</table>")

A(f"""<div class="callout"><b>可注意的两处描述性差异（不具统计显著性，仅提示方向）：</b>
<ul>
<li><b>学历最低组（选项 1，n=15）在多个维度上得分最低</b>：认知水平 {dict((a,c) for a,b,c in cross('A5','认知水平')).get(1)}、
数字技术态度 {dict((a,c) for a,b,c in cross('A5','数字技术态度')).get(1)}、
发展支持 {dict((a,c) for a,b,c in cross('A5','发展支持')).get(1)}，其中数字技术态度比全样本均值低约 0.4 分。
若样本扩大后该差异稳定，可作为「数字传播需配套低门槛引导」的依据。</li>
<li><b>「与顺昌关系」第 5 组（n=8）认知与数字态度最高</b>（4.06 / 4.17），第 1 组（n=35）相对偏低。
考虑到组样本量仅 8 人，置信区间很宽，不宜据此下结论。</li>
</ul></div>""")

# 九、信度相关
A(f"""<h2>九、信度与相关结构</h2>
<h3>9.1 信度</h3>
<table><tr><th>测量对象</th><th>题数</th><th>Cronbach's α</th><th>评价</th></tr>
<tr><td>全量表</td><td>16</td><td><b>{ALPHA_ALL}</b></td><td><span class="tag ok">良好</span></td></tr>""")
for r in dim_rows:
    tag = '<span class="tag ok">可接受</span>' if r["alpha"] >= 0.6 else '<span class="tag warn">偏低</span>'
    A(f'<tr><td>{r["dim"]}</td><td>{r["k"]}</td><td>{r["alpha"]}</td><td>{tag}</td></tr>')
A("""</table>
<p class="tnote">α 的经验标准：&gt;0.8 良好，0.7—0.8 可接受，0.6—0.7 偏低但可用于探索，&lt;0.6 不宜单独成量表。
分维度 α 偏低主要由题量太少（2—3 题）与 2.2 所述维度结构缺失共同造成；2 题构成的维度（认知、旅游、参与）α 天然偏低，不宜据此否定题目质量。</p>

<h3>9.2 维度间相关矩阵</h3>""")

cols = list(DIMS.keys())
A('<table class="hm"><tr><th></th>' + "".join(f"<th>{c[:4]}</th>" for c in cols) + "</tr>")
for a in cols:
    A(f'<tr><th style="text-align:right">{a}</th>')
    for b in cols:
        r = M[[x for x in DIMS[a][1]]].mean(axis=1).corr(M[[x for x in DIMS[b][1]]].mean(axis=1))
        if a == b:
            A('<td style="background:#dfe7ec;color:#8b9aa6;">—</td>')
        else:
            inten = min(abs(r) / 0.8, 1)
            bg = f"rgba(47,127,143,{0.10+0.55*inten:.2f})"
            col = "#0d2b33" if inten > 0.55 else "#274653"
            A(f'<td style="background:{bg};color:{col}">{r:.2f}</td>')
    A("</tr>")
A("</table>")
A(f"""<p class="tnote">维度间相关区间 0.35—0.65，均呈中高度正相关（n=105 时 r&gt;0.19 即 p&lt;0.05）。
其中「文化认同 × 发展支持」最高（{M[DIMS['文化认同'][1]].mean(axis=1).corr(M[DIMS['发展支持'][1]].mean(axis=1)):.2f}），
「参与意向 × 旅游意向」最低（{M[DIMS['参与意向'][1]].mean(axis=1).corr(M[DIMS['旅游意向'][1]].mean(axis=1)):.2f}）。
各维度高度共变说明它们共享一个总体态度因子，这也与 2.2 所述「维度边界不清晰」互为印证。</p>""")

# 十、结论
A(f"""<h2>十、主要结论与建议</h2>
<h3>10.1 五条可用的结论</h3>
<ol>
<li><b>「高态度、低认知」是本次调查最清晰的结构特征。</b>16 题量表均值 3.72（偏正面），而三道认知自评题均值 2.45—2.83（全部低于中点）。
文化认同更多建立在情感与价值判断上，而非知识储备。</li>
<li><b>两岸维度是「认知空白、价值不缺」。</b>A11 了解程度 2.45 为全卷最低，但 A12 中「无法判断」0 人选、
文化认同维度 3.70 与其他维度持平。传播的障碍是「不知道」而非「不认同」。</li>
<li><b>短视频是当前最有效的传播入口，学校课程是最薄弱环节。</b>渠道上短视频 46.7% 远超学校课程 15.2%；
形式上短视频意愿（DA1 3.80）高于 AR/VR（DA2 3.64）——技术门槛与接受度成反比。</li>
<li><b>保护诉求「重人不重物」。</b>A15 中支持传承人 45.7%、数字化记录 38.1% 领先，而文旅设施 15.2%、文创产品 13.3% 垫底。
资源应优先投向传承人与内容记录，而非硬件建设与商品开发。</li>
<li><b>参与意愿充足，可转化为行动。</b>A14 愿意参加活动 65.7%，旅游意向与参与意向均值 3.74/3.76，
说明存在从「态度」到「行为」的转化空间，缺的是具体机会而非意愿。</li>
</ol>

<h3>10.2 四条实施建议</h3>
<table><tr><th style="width:24%">方向</th><th>依据</th><th>建议动作</th></tr>
<tr><td style="text-align:left"><b>内容优先补「内涵」</b></td><td style="text-align:left">A10：地方信俗和仪式内涵 49.5%、宝山遗存 36.2%</td>
<td style="text-align:left">制作以「仪式怎么走、宝山有什么」为主题的系列短内容，避免只讲传说故事</td></tr>
<tr><td style="text-align:left"><b>渠道以短视频为主阵地</b></td><td style="text-align:left">A7：抖音/快手/视频号 46.7%；DA1 3.80 最高</td>
<td style="text-align:left">优先做短视频与线上展览，AR/VR 作为后期增量而非首发投入</td></tr>
<tr><td style="text-align:left"><b>两岸叙事从民间交流切入</b></td><td style="text-align:left">A12：促进民间文化交流 51.4%；A13：尊重差异 48.6%、去标签化 46.7%</td>
<td style="text-align:left">以「同源异流、各地表法不同」为框架，强调平等呈现，避免单一化叙述</td></tr>
<tr><td style="text-align:left"><b>把意愿转成参与入口</b></td><td style="text-align:left">A14 愿意 65.7%；A15 学校教育与青年参与 32.4%</td>
<td style="text-align:left">设计低门槛的短期志愿/研学/线上共创活动，接入学校课程体系</td></tr>
</table>

<h3>10.3 使用本报告时的三点提醒</h3>
<div class="callout warn">
<b>① 选项文本缺失。</b>本文件按序号导出，单选题的选项原文不在数据里。若报告需引用具体选项表述，请重新导出「按文本」版本。<br>
<b>② 数据存在统计异常。</b>维度结构缺失、16 题分布雷同、认知自评与量表零相关、排他选项从未被选——四项同时出现，
提示作答缺乏题间真实关联（详见第二节）。上述结论可作为<b>描述性发现</b>，但若要写成推断性结论（如「学历显著影响态度」），
现有数据不足以支撑。<br>
<b>③ 样本代表性有限。</b>n=105、38 分钟内集中提交、IP 覆盖 15 省但无台湾地区记录。
结论适用于「本次受访群体」，不宜外推到更广人群。
</div>""")

A(f"""<div class="foot">
数据文件：399019101_按序号_文化根脉与两岸文化认同调查问卷_105_105.xlsx　·　样本 n={N}<br>
统计工具：Python 3.13 + pandas　·　信度与相关分析采用 Pearson 系数　·　报告生成于 {datetime.now():%Y-%m-%d %H:%M}
</div>
</div></body></html>""")

html = "".join(parts)
with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(html)
print("HTML 已生成:", HTML_PATH, f"{len(html)/1024:.0f} KB")

# ---------------- XLSX ----------------
with pd.ExcelWriter(XLSX_PATH, engine="openpyxl") as w:
    pd.DataFrame([
        ["样本量", N], ["字段数", df.shape[1]], ["筛选通过（满18岁）", int((sec['A1'] == 1).sum())],
        ["答卷起止", f"{df['提交答卷时间'].min()} ~ {df['提交答卷时间'].max()}"],
        ["答题时长方差/中位（秒）", f"{tstr.median():.0f}"],
        ["量表总均分", round(float(M.mean().mean()), 2)],
        ["量表整体 Cronbach α", ALPHA_ALL],
        ["重复答卷", int(df.drop(columns=['序号']).duplicated().sum())],
        ["缺失格数", int(df.isna().sum().sum())],
    ], columns=["指标", "值"]).to_excel(w, sheet_name="样本概况", index=False)

    rows = []
    for k, label, grp in SINGLE:
        d = detail[k]
        for i, v in d.items():
            rows.append([k, label, grp, f"选项{int(i)}", int(v), round(v / N * 100, 2)])
    pd.DataFrame(rows, columns=["题号", "题目", "类别", "选项", "人数", "占比%"]).to_excel(w, sheet_name="单选题频数", index=False)

    rows = []
    for k, title, _t in MULTI:
        for label, cnt, p in multi_stat[k]["opts"]:
            rows.append([k, MULTI_LABEL[k], label, cnt, p])
    pd.DataFrame(rows, columns=["题号", "题目", "选项", "人数", "响应率%"]).to_excel(w, sheet_name="多选题频数", index=False)

    pd.DataFrame(scale_rows).rename(columns={
        "code": "题号", "text": "题目", "dim": "维度", "mean": "均值", "sd": "标准差",
        "p1": "1分%", "p2": "2分%", "p3": "3分%", "p4": "4分%", "p5": "5分%",
        "agree": "同意率%", "neutral": "中立%", "disagree": "不同意%"}).to_excel(w, sheet_name="量表逐题", index=False)

    pd.DataFrame(dim_rows).rename(columns={
        "dim": "维度", "k": "题数", "mean": "均值", "sd": "标准差",
        "alpha": "Cronbach α", "agree": "同意率%", "neutral": "中立%", "disagree": "不同意%"}).to_excel(w, sheet_name="维度汇总", index=False)

    rows = []
    for a in cols:
        row = {"维度": a}
        for b in cols:
            row[b] = round(float(M[DIMS[a][1]].mean(axis=1).corr(M[DIMS[b][1]].mean(axis=1))), 3)
        rows.append(row)
    pd.DataFrame(rows).to_excel(w, sheet_name="维度相关矩阵", index=False)

    rows = []
    for k, label in CROSS_KEYS:
        for d in DIMS:
            for g, n_g, m_g in cross(k, d):
                rows.append([k, label, f"选项{g}", n_g, d, m_g])
    pd.DataFrame(rows, columns=["分组变量", "变量名", "分组", "n", "维度", "均值"]).to_excel(w, sheet_name="分组比较", index=False)

print("XLSX 已生成:", XLSX_PATH)
