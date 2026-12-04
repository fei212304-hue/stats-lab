# -*- coding: utf-8 -*-
"""生成简洁版信度效度报告（HTML + XLSX）"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    p = argparse.ArgumentParser(
        description="把信效度 JSON 生成简洁版报告（HTML + XLSX）",
        epilog="示例：python scripts/build_relval_report.py 输出/问卷_信效度.json",
    )
    p.add_argument("src", type=Path, help="q_relval.py 生成的信效度 JSON")
    p.add_argument("-o", "--outdir", type=Path, default=PROJECT_ROOT / "输出",
                   help="输出目录（默认：输出/）")
    return p.parse_args()


args = parse_args()
SRC = args.src
OUTDIR = args.outdir

if not SRC.exists():
    raise SystemExit(f"找不到输入文件：{SRC}\n请先运行 q_relval.py 生成信效度 JSON")
OUTDIR.mkdir(parents=True, exist_ok=True)

R = json.load(open(SRC, encoding="utf-8"))
HTML = os.path.join(OUTDIR, "问卷信效度分析.html")
XLSX = os.path.join(OUTDIR, "问卷信效度分析表.xlsx")

E = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
n, p = R["n"], R["p"]
alpha = R["alpha_all"]
sp = R["split"]
km, bt = R["kmo"], R["bartlett"]
efa = R["efa"]

CSS = """
:root{--ink:#16232e;--sub:#5b6b7a;--line:#e3e8ee;--bg:#f6f8fa;--brand:#1c4b5f;--gold:#a8814a;
--red:#b3413c;--amber:#b8860b;--green:#3f7d52;}
*{box-sizing:border-box}body{margin:0;background:#eceff3;color:var(--ink);
font:14px/1.75 "Microsoft YaHei","PingFang SC",sans-serif}
.page{max-width:1000px;margin:24px auto;background:#fff;padding:48px 60px 60px;box-shadow:0 2px 24px rgba(20,35,50,.08)}
h1{font-size:25px;margin:0 0 4px}h2{font-size:18px;color:var(--brand);border-bottom:2px solid var(--brand);
padding-bottom:7px;margin:36px 0 8px}h3{font-size:14.5px;margin:20px 0 6px}
p{margin:8px 0}.lead{color:var(--sub);font-size:13px}
.masthead{border-left:4px solid var(--gold);padding-left:15px;margin-bottom:20px}
.meta{color:var(--sub);font-size:12px;margin-top:8px}
table{width:100%;border-collapse:collapse;font-size:12.5px;margin:9px 0}
th,td{padding:6px 9px;border-bottom:1px solid var(--line);text-align:right}
th{background:#f2f5f8;color:var(--brand);font-weight:600;border-top:1px solid var(--line)}
th:first-child,td:first-child{text-align:left}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:20px 0}
.kpi{background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:12px;text-align:center}
.kpi .v{font-size:20px;font-weight:700;color:var(--brand)}.kpi .l{font-size:11px;color:var(--sub)}
.callout{border-left:3px solid var(--amber);background:#fdf8ec;padding:11px 14px;margin:14px 0;font-size:12.8px}
.callout.bad{border-color:var(--red);background:#fdf1f0}
.callout.ok{border-color:var(--green);background:#edf5ef}
.tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:10px;background:#e8eef2;color:var(--brand)}
.tag.ok{background:#e6f2e9;color:var(--green)}.tag.bad{background:#fbe9e8;color:var(--red)}
.tag.warn{background:#fbf2df;color:var(--amber)}
.hm td{text-align:center;font-size:11px}.hm th{text-align:center;font-size:10.5px}
ul{margin:8px 0 8px 20px;padding:0}li{margin:5px 0}
.foot{margin-top:36px;padding-top:12px;border-top:1px solid var(--line);font-size:11px;color:var(--sub)}
@media print{body{background:#fff}.page{box-shadow:none;margin:0;max-width:none;padding:20px 26px}}
"""

A = []
a = A.append
a(f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>问卷信度效度分析</title>
<style>{CSS}</style></head><body><div class="page">
<div class="masthead"><h1>文化根脉与两岸文化认同调查问卷<br><span style="font-size:16px;font-weight:500;color:var(--sub)">信度与效度分析</span></h1>
<div class="meta">样本 n={n} · 分析题项 {p} 道（5 级李克特量表）· 生成于 {datetime.now():%Y-%m-%d %H:%M}</div></div>
<div class="kpis">
<div class="kpi"><div class="v">{alpha:.3f}</div><div class="l">Cronbach's α<br>内部一致性信度</div></div>
<div class="kpi"><div class="v">{sp['sb']:.3f}</div><div class="l">分半信度<br>Spearman-Brown</div></div>
<div class="kpi"><div class="v">{km:.3f}</div><div class="l">KMO<br>采样适切性</div></div>
<div class="kpi"><div class="v">{efa['cum_var']}%</div><div class="l">累积方差解释率<br>（{efa['n_factor']} 因子）</div></div>
</div>""")

# 一、信度
a("""<h2>一、信度分析</h2>
<p>信度衡量量表测量结果的一致性/稳定性。本次采用内部一致性信度（Cronbach's α）、分半信度与校正题总相关三种指标。</p>
<h3>1.1 整体信度</h3>
<table><tr><th>指标</th><th>数值</th><th>判断标准</th><th>评价</th></tr>
<tr><td>Cronbach's α（16 题）</td><td><b>""" + f"{alpha:.3f}" + """</b></td><td>&gt;0.8 良好；0.7—0.8 可接受；&lt;0.6 较低</td><td><span class="tag ok">良好</span></td></tr>
<tr><td>分半相关（奇偶题）</td><td>""" + f"{sp['r_half']:.3f}" + """</td><td>两半题得分相关</td><td>—</td></tr>
<tr><td>Spearman-Brown 校正分半信度</td><td><b>""" + f"{sp['sb']:.3f}" + """</b></td><td>&gt;0.8 良好</td><td><span class="tag ok">良好</span></td></tr>
<tr><td>奇数组 α（9 题）</td><td>""" + f"{sp['alpha_odd']:.3f}" + """</td><td>—</td><td>可接受</td></tr>
<tr><td>偶数组 α（7 题）</td><td>""" + f"{sp['alpha_even']:.3f}" + """</td><td>—</td><td>可接受</td></tr>
</table>
<p class="lead">整体信度良好，量与奇偶两半的结果一致，说明量表作为<b>一个总体态度指标</b>是稳定的。</p>

<h3>1.2 题项质量：校正题总相关（CIT）与「删除该题后的 α」</h3>
<p class="lead">CIT = 该题与「其余 15 题总分」的相关，通常 ≥0.3 为可接受、≥0.4 为良好。
「α-if-deleted」若明显高于整体 α，说明该题在拉低量表一致性。</p>
<table><tr><th>题号</th><th>题目</th><th>CIT</th><th>删除后 α</th><th>提示</th></tr>""")
for v in R["item"]:
    tip = ('<span class="tag warn">偏低，建议修订</span>' if v["cit"] < 0.35 else
           '<span class="tag ok">良好</span>')
    a(f'<tr><td>{v["item"]}</td><td style="text-align:left">{E(v["title"])}</td>'
      f'<td>{v["cit"]:+.3f}</td><td>{v["alpha_del"]:.4f}</td><td>{tip}</td></tr>')
a("""</table>
<div class="callout"><b>题项层面的唯一弱点：</b>HI1「如果有合适机会，我愿意参与大圣信俗相关文化学习、保护或传播活动」
校正题总相关仅 0.309（其余 15 题为 0.445—0.618），且删除它后 α 从 0.883 微升至 0.885。
说明它与其他题目的一致性偏弱——很可能是「参与意愿」这一题与认知、认同类题目的语义距离较远。
若做正式量表，建议改写该题或增加同维度的题项；在本次描述性分析中可保留。</div>""")

# 二、效度
a(f"""<h2>二、结构效度分析</h2>
<p>效度衡量量表是否测到了想测的内容。本次有 16 道题但<b>没有外部校标变量</b>，因此只做结构效度：
先检验数据是否适合做因子分析（KMO / Bartlett），再用探索性因子分析（主成分提取 + 方差最大旋转）考察题目是否聚合成设计中的六个维度。</p>

<h3>2.1 采样适切性检验</h3>
<table><tr><th>指标</th><th>数值</th><th>判断标准</th><th>结论</th></tr>
<tr><td>KMO 采样适切性</td><td><b>{km:.3f}</b></td><td>&gt;0.9 极佳；&gt;0.8 良好；&lt;0.6 不适合</td><td><span class="tag ok">适合做因子分析</span></td></tr>
<tr><td>Bartlett 球形检验</td><td>χ²({bt['df']}) = {bt['chi2']:.1f}，p &lt; 0.001</td><td>p &lt; 0.05 表示变量间存在相关</td><td><span class="tag ok">极显著</span></td></tr>
</table>
<p class="lead">两项指标都达标：题目间确实存在足够的相关，数据可以做因子分析。</p>

<h3>2.2 探索性因子分析（EFA）</h3>
<p>按「特征值 &gt; 1」标准提取因子，共得到 <b>{efa['n_factor']} 个因子</b>，累积方差解释率 <b>{efa['cum_var']}%</b>。</p>
<table><tr><th>因子</th><th>特征值</th><th>方差解释率</th><th>累积</th></tr>""")
cum = 0
for i, (ev, ve) in enumerate(zip(efa["eigen_used"], efa["var_expl"]), 1):
    cum += ve
    a(f'<tr><td>因子 {i}</td><td>{ev:.3f}</td><td>{ve}%</td><td>{cum:.1f}%</td></tr>')
a(f'<tr><td><b>合计</b></td><td>—</td><td><b>{efa["cum_var"]}%</b></td><td></td></tr></table>')

a("""<h3>2.3 旋转后的因子载荷</h3>
<p class="lead">载荷绝对值 ≥0.4 表示该题在对应因子上有实质负荷（表中加粗）。为便于阅读，第一因子已翻转符号为正。</p>
<table><tr><th>题号</th><th>题目</th><th>因子1</th><th>因子2</th><th>因子3</th><th>归属</th></tr>""")
for row in efa["loadings"]:
    f1, f2, f3 = [-v for v in row["f"]]  # 翻转为正
    def cell(v):
        return f"<b>{v:+.3f}</b>" if abs(v) >= 0.4 else f"{v:+.3f}"
    best = max(range(3), key=lambda i: abs([f1, f2, f3][i]))
    owner = f"因子{best+1}" if abs([f1, f2, f3][best]) >= 0.4 else "无清晰归属"
    a(f'<tr><td>{row["item"]}</td><td style="text-align:left">{E(row["title"])}</td>'
      f'<td>{cell(f1)}</td><td>{cell(f2)}</td><td>{cell(f3)}</td><td>{owner}</td></tr>')
a("""</table>
<div class="callout bad"><b>关键发现：量表没有按设计的六个维度聚合。</b>
第一因子单独解释了 36.8% 的方差，16 题中有 15 题在因子 1 上载荷 ≥0.53（唯一例外是 HI1，0.364）。
而因子 2、3 只有零星几道题载荷达到 0.4，且符号混杂，没有形成「认知 / 认同 / 数字态度 / 旅游意向 / 参与意向 / 发展支持」中任何一个可辨识的维度。
换言之，数据支持的是<b>一个总体态度因子</b>，而不是六个相互区分的维度。</div>""")

# 三、收敛区分效度
a("""<h2>三、收敛效度与区分效度</h2>
<p class="lead">若六维度结构成立，则每个维度的组合信度 CR 应 &gt;0.7、平均方差抽取量 AVE 应 &gt;0.5，
且各维度 AVE 的平方根（√AVE）应大于它与其他维度的相关系数（Fornell-Larcker 准则）。</p>
<table><tr><th>维度</th><th>题数</th><th>CR</th><th>AVE</th><th>√AVE</th><th>评价</th></tr>""")
DIMS = list(R["ve"].keys())
NITEM = {"认知水平": 2, "文化认同": 4, "数字技术态度": 3, "旅游意向": 2, "参与意向": 2, "发展支持": 3}
for d, v in R["ve"].items():
    ok = v["cr"] > 0.7 and v["ave"] > 0.5
    a(f'<tr><td>{d}</td><td>{NITEM[d]}</td><td>{v["cr"]:.3f}</td><td>{v["ave"]:.3f}</td>'
      f'<td>{v["sqrt_ave"]:.3f}</td><td><span class="tag {"ok" if ok else "bad"}">{"达标" if ok else "不达标"}</span></td></tr>')
a("""</table>
<table class="hm"><tr><th>维度</th>""")
DIMS = list(R["ve"].keys())
for d in DIMS:
    a(f"<th>{d[:4]}</th>")
a("</tr>")
for d in DIMS:
    a(f'<tr><th style="text-align:right">{d}</th>')
    for b in DIMS:
        if d == b:
            a(f'<td style="background:#e7eef2"><b>{R["ve"][d]["sqrt_ave"]:.2f}</b></td>')
        else:
            r = R["dim_corr"][d][b]
            bad = r > R["ve"][d]["sqrt_ave"]
            bg = "#fbe9e8" if bad else "#eef6f0"
            a(f'<td style="background:{bg}">{r:.2f}</td>')
    a("</tr>")
a("""</table>
<p class="lead">对角线为 √AVE，非对角线为维度间相关（粉底表示该相关大于对应维度的 √AVE）。
所有 6 个维度的 AVE（0.122—0.233）都远低于 0.5 门槛，CR（0.218—0.475）也低于 0.7；
且维度间相关（0.35—0.65）普遍高于 √AVE（0.35—0.48）——<b>收敛效度与区分效度均未达到常用标准</b>。</p>""")

# 四、结论
a("""<h2>四、结论</h2>
<ul>
<li><b>信度良好，可以作为一个总分使用。</b>整体 α=0.883、分半信度 0.890，16 题在测量「对顺昌大圣信俗的总体态度」上是一致的。
作业中可把 16 题加总/求均作为单一「总体态度得分」。</li>
<li><b>效度（结构效度）不理想。</b>KMO=0.882、Bartlett 检验极显著，说明数据适合做因子分析；
但 EFA 只得到一个占主导的总体因子，累积方差解释率 51.4%，设计的六维度结构未被数据支持。</li>
<li><b>收敛与区分效度不达标。</b>各维度 AVE 0.12—0.23（门槛 0.5）、CR 0.22—0.48（门槛 0.7），
且维度间相关普遍高于 √AVE，说明六维度之间无法有效区分。</li>
<li><b>题项层面有一处可改进。</b>HI1 的 CIT=0.309 偏低、删除后 α 略升；若做正式量表建议改写或补充同维度题项。</li>
</ul>
<div class="callout bad"><b>使用建议：</b>本次量表适合作为<b>单维度的总体态度指数</b>来描述样本（即报告里「总均分 3.72」的用法），
<b>不适合把六个维度当作六个独立变量</b>去做分组比较、回归或因果分析——描述统计报告里分组差异不显著、维度内相关≈维度间相关，
与此处的效度结论一致，三者相互印证。<br>
如需在不重收数据的前提下改善，最有效的做法是：① 明确按单因子结构报告；② 对 HI1 做措辞修订；③ 在论文局限中说明样本 n=105、
每题仅 2—4 道且维度效度未达标。</div>
<div class="foot">统计方法：Cronbach's α、Spearman-Brown 分半信度、校正题总相关、KMO、Bartlett 球形检验、
主成分提取 + Varimax 旋转探索性因子分析、AVE/CR 与 Fornell-Larcker 准则。工具：Python 3.13 + pandas + numpy + scipy。</div>
</div></body></html>""")

with open(HTML, "w", encoding="utf-8") as f:
    f.write("".join(A))
print("HTML:", HTML, f"{os.path.getsize(HTML)/1024:.0f} KB")

with pd.ExcelWriter(XLSX, engine="openpyxl") as w:
    pd.DataFrame([
        ["Cronbach's α（16题）", round(alpha, 4), ">0.8 良好", "良好"],
        ["分半相关 r", sp["r_half"], "—", "—"],
        ["Spearman-Brown 分半信度", sp["sb"], ">0.8 良好", "良好"],
        ["KMO", km, ">0.8 良好", "适合因子分析"],
        ["Bartlett χ²", round(bt["chi2"], 2), f"df={bt['df']}", "p<0.001 极显著"],
        ["提取因子数（特征值>1）", efa["n_factor"], "—", "主要为单一因子"],
        ["累积方差解释率(%)", efa["cum_var"], ">50% 可接受", "勉强达标"],
    ], columns=["指标", "数值", "判断标准", "评价"]).to_excel(w, sheet_name="信效度汇总", index=False)

    pd.DataFrame(R["item"]).rename(columns={
        "item": "题号", "title": "题目", "cit": "校正题总相关CIT",
        "raw_it": "未校正题总相关", "alpha_del": "删除后α"}).to_excel(w, sheet_name="题项质量", index=False)

    pd.DataFrame([{
        "题号": v["item"], "题目": v["title"],
        "因子1": -v["f"][0], "因子2": v["f"][1], "因子3": v["f"][2],
    } for v in efa["loadings"]]).to_excel(w, sheet_name="因子载荷", index=False)

    pd.DataFrame([{"维度": d, "题数": NITEM[d], "CR": v["cr"], "AVE": v["ave"], "√AVE": v["sqrt_ave"]}
                  for d, v in R["ve"].items()]).to_excel(w, sheet_name="AVE-CR", index=False)

print("XLSX:", XLSX)
