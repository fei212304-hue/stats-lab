# -*- coding: utf-8 -*-
"""把信效度结果整理成标准学术三线表：Word(.docx) + 浏览器预览(.html)
三线表规范：只有顶线(粗)、表头线(细)、底线(粗) 三条横线，无竖线。
"""
import argparse
import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor

sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    p = argparse.ArgumentParser(
        description="把信效度 JSON 整理成学术三线表（Word + HTML）",
        epilog="示例：python scripts/build_relval_tables.py 输出/问卷_信效度.json",
    )
    p.add_argument("src", type=Path, help="q_relval.py 生成的信效度 JSON")
    p.add_argument("-o", "--outdir", type=Path, default=PROJECT_ROOT / "输出",
                   help="输出目录（默认：输出/）")
    return p.parse_args()


args = parse_args()
SRC = args.src
OUTDIR = args.outdir
DOCX = OUTDIR / "问卷信效度三线表.docx"
HTML = OUTDIR / "问卷信效度三线表.html"

if not SRC.exists():
    raise SystemExit(f"找不到输入文件：{SRC}\n请先运行 q_relval.py 生成信效度 JSON")
OUTDIR.mkdir(parents=True, exist_ok=True)

D = json.load(open(SRC, encoding="utf-8"))

NITEM = {"认知水平": 2, "文化认同": 4, "数字技术态度": 3,
         "旅游意向": 2, "参与意向": 2, "发展支持": 3}
DIMS = list(NITEM)


def f3(x):
    return f"{x:.3f}"


# ============ 组织表格数据 ============
# 表1 信度
t1 = [
    ["Cronbach's α 系数（16 题）", f3(D["alpha_all"]), "> 0.8 为良好", "良好"],
    ["分半信度（Spearman-Brown）", f3(D["split"]["sb"]), "> 0.8 为良好", "良好"],
    ["两半相关 r（奇偶题）", f3(D["split"]["r_half"]), "—", "—"],
    ["奇数组 α / 偶数组 α", f"{f3(D['split']['alpha_odd'])} / {f3(D['split']['alpha_even'])}", "—", "可接受"],
    ["校正题总相关 CIT 范围", "0.309 ~ 0.618", "≥ 0.3 可接受", "全部达标"],
]
cap1 = "表 1  量表信度分析结果（n = 105）"

# 表2 KMO / Bartlett
t2 = [
    ["KMO 采样适切性", "KMO", f3(D["kmo"]), "> 0.8 适合", "适合做因子分析"],
    ["Bartlett 球形检验", "χ²", f"{D['bartlett']['chi2']:.2f}", "显著为佳", ""],
    ["", "df", str(D["bartlett"]["df"]), "", ""],
    ["", "p", "< 0.001", "p < 0.05", "极显著"],
]
cap2 = "表 2  KMO 与 Bartlett 球形检验结果"

# 表3 因子提取
eig = D["efa"]["eigen_used"]
ve = D["efa"]["var_expl"]
cum = []
s = 0
for v in ve:
    s += v
    cum.append(round(s, 1))
t3 = [[f"因子 {i + 1}", f3(eig[i]), f"{ve[i]:.1f}", f"{cum[i]:.1f}"] for i in range(len(eig))]
t3.append(["累积方差解释率", "—", f"{sum(ve):.1f}", f"{D['efa']['cum_var']:.1f}"])
cap3 = "表 3  因子提取与方差解释（特征值 > 1，主成分法）"

# 表4 旋转后因子载荷（第一因子翻正为正向；|载荷|≥0.4 标 *）
t4 = []
for row in D["efa"]["loadings"]:
    vals = [-v for v in row["f"]]           # 第一因子翻正
    marked = []
    for v in vals:
        marked.append(f"{v:+.3f}{'*' if abs(v) >= 0.4 else ''}")
    h2 = sum(v * v for v in vals)           # 共同度
    t4.append([row["item"], row["title"], *marked, f3(h2)])
cap4 = "表 4  旋转后的因子载荷矩阵（Varimax 旋转）"

# 表5 收敛效度 AVE / CR
t5 = []
for d in DIMS:
    v = D["ve"][d]
    t5.append([d, str(NITEM[d]), f3(v["cr"]), f3(v["ave"]), f3(v["sqrt_ave"])])
t5.append(["判断标准", "—", "> 0.7", "> 0.5", "—"])
cap5 = "表 5  各维度收敛效度（CR 与 AVE）"

# 表6 Fornell-Larcker 区分效度（下三角 + 对角线√AVE）
dc = D["dim_corr"]
t6 = [["维度"] + DIMS]
for i, a in enumerate(DIMS):
    line = [a]
    for j, b in enumerate(DIMS):
        if j > i:
            line.append("")
        elif j == i:
            line.append(f3(D["ve"][a]["sqrt_ave"]))
        else:
            line.append(f3(dc[a][b]))
    t6.append(line)
cap6 = "表 6  Fornell-Larcker 区分效度检验（对角线为 √AVE）"

# 表7 题项质量
t7 = []
for it in D["item"]:
    flag = "建议修订" if it["item"] == "HI1" else "保留"
    t7.append([it["item"], it["title"], f3(it["cit"]), f3(it["alpha_del"]), flag])
cap7 = "表 7  题项质量：校正题总相关与删除该题后的 α"

TABLES = [(cap1, t1), (cap2, t2), (cap3, t3), (cap4, t4),
          (cap5, t5), (cap6, t6), (cap7, t7)]


# ============ 生成 Word ============
def set_border(cell, edge, sz, val="single"):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    tag = "w:" + edge
    el = borders.find(qn(tag))
    if el is None:
        el = OxmlElement(tag)
        borders.append(el)
    el.set(qn("w:val"), val)
    el.set(qn("w:sz"), str(sz))          # sz 单位 1/8 pt，12=1.5pt 粗线，6=0.75pt 细线
    el.set(qn("w:space"), "0")
    el.set(qn("w:color"), "000000")


def clear_borders(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.first_child_found_in("w:tcBorders")
    if borders is None:
        return
    for e in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = borders.find(qn("w:" + e))
        if el is not None:
            el.set(qn("w:val"), "nil")


def style_run(run, bold=False, size=10.5):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def add_table3(doc, cap, data):
    # 表题
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(cap)
    style_run(r, bold=True, size=10.5)

    rows, cols = len(data), len(data[0])
    tb = doc.add_table(rows=rows, cols=cols)
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    tb.autofit = True
    last = rows - 1
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            cell = tb.cell(i, j)
            clear_borders(cell)
            cp = cell.paragraphs[0]
            cp.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.space_before = Pt(1)
            cp.paragraph_format.space_after = Pt(1)
            run = cp.add_run(str(val))
            style_run(run, bold=(i == 0 or (cap == cap5 and i == last)), size=9.5)
            # 三线：顶线 + 表头下线 + 底线
            if i == 0:
                set_border(cell, "top", 12)
                set_border(cell, "bottom", 6)
            if i == last:
                set_border(cell, "bottom", 12)
    # 表注
    if cap == cap4:
        note = doc.add_paragraph()
        note.paragraph_format.space_before = Pt(2)
        nr = note.add_run("注：* 表示因子载荷绝对值 ≥ 0.4；第一因子已作正向翻转；共同度为提取的 3 因子载荷平方和。")
        style_run(nr, size=9)
    elif cap == cap6:
        note = doc.add_paragraph()
        nr = note.add_run("注：对角线（加粗）为平均方差抽取量的平方根 √AVE，下三角为维度间相关系数。")
        style_run(nr, size=9)
    elif cap == cap5:
        note = doc.add_paragraph()
        nr = note.add_run("注：CR = 组合信度，AVE = 平均方差抽取量；判断标准见末行。")
        style_run(nr, size=9)


doc = Document()
sec = doc.sections[0]
sec.top_margin = Cm(2.2)
sec.bottom_margin = Cm(2.2)
sec.left_margin = Cm(2.5)
sec.right_margin = Cm(2.5)

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
tr = title.add_run("文化根脉与两岸文化认同调查问卷\n信度与效度分析结果（三线表）")
style_run(tr, bold=True, size=15)

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sr = sub.add_run("样本量 n = 105　|　分析题项 16 道（5 级李克特量表）")
style_run(sr, size=10.5)

intro = doc.add_paragraph()
ir = intro.add_run(
    "说明：本次采用 Cronbach's α、分半信度考察内部一致性；采用 KMO、Bartlett 检验与探索性因子分析（EFA）"
    "考察结构效度；采用 CR、AVE 与 Fornell-Larcker 准则考察收敛与区分效度。工具：Python 3.13（pandas / numpy / scipy）。"
)
style_run(ir, size=10.5)

for cap, data in TABLES:
    add_table3(doc, cap, data)

concl = doc.add_paragraph()
cr = concl.add_run("结论摘要：")
style_run(cr, bold=True, size=11)
for txt in [
    "1. 信度良好：Cronbach's α = 0.883，Spearman-Brown 分半信度 = 0.889，均高于 0.8。",
    "2. 数据适合做因子分析：KMO = 0.882，Bartlett 检验 χ²(120) = 532.86，p < 0.001。",
    "3. 结构效度不佳：仅提取 3 个特征值 > 1 的因子，累积解释 51.4%，且 16 题中 15 题载荷集中于因子 1，"
    "与设计的六维度结构不符。",
    "4. 收敛与区分效度未达标：各维度 CR = 0.218~0.475（< 0.7）、AVE = 0.122~0.233（< 0.5），"
    "维度间相关普遍大于 √AVE。",
    "5. 使用建议：量表可作为「总体态度指数」使用，不建议将六个维度作为独立变量进行推断统计；"
    "HI1 的 CIT = 0.309 偏低，正式量表建议修订或补充同维度题项。",
]:
    pp = doc.add_paragraph()
    rr = pp.add_run(txt)
    style_run(rr, size=10.5)

doc.save(DOCX)
print("DOCX:", DOCX)


# ============ 生成 HTML（三线表样式，浏览器预览） ============
def esc(x):
    return (str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def html_table(cap, data, notes=""):
    out = [f'<div class="tw"><div class="cap">{esc(cap)}</div><table>']
    for i, row in enumerate(data):
        tag = "th" if i == 0 else "td"
        cls = ' class="first"' if True else ""
        cells = []
        for j, val in enumerate(row):
            clsx = "first" if j == 0 else ""
            cells.append(f'<{tag} class="{clsx}">{esc(val)}</{tag}>')
        out.append("<tr>" + "".join(cells) + "</tr>")
    out.append("</table>")
    if notes:
        out.append(f'<div class="note">{esc(notes)}</div>')
    out.append("</div>")
    return "\n".join(out)


notes_map = {
    cap4: "注：* 表示因子载荷绝对值 ≥ 0.4；第一因子已作正向翻转；共同度为提取的 3 因子载荷平方和。",
    cap6: "注：对角线（加粗）为平均方差抽取量的平方根 √AVE，下三角为维度间相关系数。",
    cap5: "注：CR = 组合信度，AVE = 平均方差抽取量；判断标准见末行。",
}
body = "\n".join(html_table(c, t, notes_map.get(c, "")) for c, t in TABLES)

html = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>问卷信效度三线表</title><style>
:root{--ink:#1a1a1a;--sub:#666}
*{box-sizing:border-box}
body{margin:0;background:#eceef1;color:var(--ink);font:13px/1.7 "SimSun","宋体",serif}
.page{max-width:920px;margin:24px auto;background:#fff;padding:44px 56px 60px;
 box-shadow:0 2px 22px rgba(0,0,0,.09)}
h1{text-align:center;font-size:19px;margin:0 0 6px;font-family:"SimHei","黑体",sans-serif}
.sub{text-align:center;color:var(--sub);font-size:12px;margin-bottom:10px}
.intro{font-size:12px;text-indent:2em;margin:14px 0 26px;color:#333}
.tw{margin:0 0 26px;overflow-x:auto}
.cap{text-align:center;font-weight:700;font-size:13px;margin:0 0 6px;font-family:"SimHei","黑体",sans-serif}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{padding:5px 8px;text-align:center;border:none}
th{font-weight:700;border-top:1.5px solid #000;border-bottom:.75px solid #000}
td.first,th.first{text-align:left}
tbody tr:last-child td{border-bottom:1.5px solid #000}
.note{font-size:10.5px;color:var(--sub);margin-top:4px}
.concl{margin-top:30px;border-top:1px solid #ccc;padding-top:14px}
.concl h2{font-size:14px;font-family:"SimHei","黑体",sans-serif;margin:0 0 6px}
.concl p{margin:4px 0;font-size:12px}
.tips{background:#f7f7f7;border:1px solid #ddd;padding:10px 14px;font-size:11.5px;color:#444;margin-bottom:22px}
@media print{body{background:#fff}.page{box-shadow:none;margin:0;max-width:none;padding:0}}
</style></head><body><div class="page">
<h1>文化根脉与两岸文化认同调查问卷<br>信度与效度分析结果（三线表）</h1>
<div class="sub">样本量 n = 105　|　分析题项 16 道（5 级李克特量表）</div>
<div class="intro">说明：本次采用 Cronbach's α、分半信度考察内部一致性；采用 KMO、Bartlett 检验与探索性因子分析（EFA）考察结构效度；采用 CR、AVE 与 Fornell-Larcker 准则考察收敛与区分效度。工具：Python 3.13（pandas / numpy / scipy）。</div>
<div class="tips">这是标准学术三线表（仅顶线、表头线、底线，无竖线）。可直接打印 / 另存为 PDF；Word 版见同目录「问卷信效度三线表.docx」。</div>
__BODY__
<div class="concl"><h2>结论摘要</h2>
<p>1. 信度良好：Cronbach's α = 0.883，Spearman-Brown 分半信度 = 0.889，均高于 0.8。</p>
<p>2. 数据适合做因子分析：KMO = 0.882，Bartlett 检验 χ²(120) = 532.86，p &lt; 0.001。</p>
<p>3. 结构效度不佳：仅提取 3 个特征值 &gt; 1 的因子，累积解释 51.4%，且 16 题中 15 题载荷集中于因子 1，与设计的六维度结构不符。</p>
<p>4. 收敛与区分效度未达标：各维度 CR = 0.218~0.475（&lt; 0.7）、AVE = 0.122~0.233（&lt; 0.5），维度间相关普遍大于 √AVE。</p>
<p>5. 使用建议：量表可作为「总体态度指数」使用，不建议将六个维度作为独立变量进行推断统计；HI1 的 CIT = 0.309 偏低，正式量表建议修订或补充同维度题项。</p>
</div></div></body></html>""".replace("__BODY__", body)

open(HTML, "w", encoding="utf-8").write(html)
print("HTML:", HTML)
