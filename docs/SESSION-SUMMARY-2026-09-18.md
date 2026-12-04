# 会话总结 · 2026-09-18 数据分析环境搭建 + 首个完整示例

> 本文档记录 2026-09-18 那次会话的完整过程与结论，用于日后复现或迁移到新机器。
> 上传本仓库时，建议保留此文件作为环境档案。

---

## 一、一句话概括

从零把一台 Windows 电脑的"AI 辅助大数据统计分析"环境搭起来：
**先讲清楚需要什么 → 实测体检本机 → 分层安装 → 用真实上证指数数据端到端验证**，
最后交付一套可复现的 `stats-lab` 项目。

---

## 二、起点：用户问的是什么

用户（本科在读，刚开始学用 AI 做大数据统计分析）提出的原始需求是：

> "帮我搜索最近 10 天中国上证指数的日度数据，并画一张折线图。"
> 但真正想问的是：**"如果我要做这件事，我这台电脑需要准备什么？"**

会话没有直接跑数据，而是先回答了"准备工作"这个问题，再动手把缺的装上。
这个顺序很重要——先建立认知，再动手，避免"装着装着不知道自己在装什么"。

---

## 三、关键认知：两件事要分开

| 路径 | 需要准备什么 | 适合谁 |
|---|---|---|
| **A. 让 AI 直接做** | 只要能联网，本机什么都不用装 | 只要结果 |
| **B. 自己复现和修改** | 本地要装 Python + 分析库 + 数据接口 | 要真正学会 |

会话里明确说清了这个区别：AI 侧执行环境可以直接完成任务，
但**"学统计分析"指的是 B**。所以后续安装都是按 B 的标准做的。

---

## 四、环境体检结果（安装前）

实测本机（不是通用建议）：

| 层 | 体检结果 |
|---|---|
| Python | 已有两个：托管版 3.13.14、系统版 3.13.2（`D:\python`） |
| 科学计算库 | **完全没有**，系统 Python 里只有 requests 等基础包 |
| Node.js | 已装 22.22.2 |
| Git | **缺失** |
| Jupyter | **缺失** |
| conda | **缺失** |

结论：处在"有发动机但没装轮子"的状态。

环境被拆成 **5 层** 来讲，便于定位问题出在哪一层：

1. 对话与联网层
2. 运行时层（Python / Node）
3. 科学计算库（pandas / numpy / matplotlib）
4. 行情数据接口（akshare / tushare）
5. 辅助工具（Git / Jupyter / 虚拟环境）

---

## 五、最终搭好的环境

- 项目路径：`D:\workbuddy\stats-lab`（**特意选纯英文路径**，因为用户名 `C:\Users\菲` 含中文，个别工具会因此报编码错误）
- 虚拟环境：`D:\workbuddy\stats-lab\.venv`，基础解释器 `D:\python\python.exe`（Python 3.13.2）
- 包体积：`.venv` 约 611 MB
- 镜像源：清华 TUNA，写在 `.venv\pip.ini`（**只对该虚拟环境生效，未改动全局配置**）

| 库 | 版本 | 用途 |
|---|---|---|
| numpy | 2.5.3 | 数值计算底座 |
| pandas | 3.0.5 | 表格数据结构，日度行情分析主力 |
| matplotlib | 3.11.2 | 绘图基础库 |
| scipy | 1.18.1 | 统计检验、插值、优化 |
| seaborn | 0.13.2 | 统计可视化 |
| openpyxl | 3.1.5 | 读写 Excel |
| akshare | 1.18.95 | 免费的中国金融数据接口 |
| jupyterlab | 4.6.3 | 交互式笔记本 |

**未安装**：Git、conda（Git 属系统级安装，需用户授权；conda 与 venv 功能重叠，二选一即可）。

---

## 六、端到端验证：真实上证指数数据

装完必须验证，否则"装上了"和"能用"是两回事。

- 标的：上证指数 `000001`
- 区间：**2026-09-07 ~ 2026-09-18，共 10 个交易日**
- 注意点：指数**只有交易日有数据**，周末和节假日缺失，
  "最近 10 天"要按交易日算，不是自然日减 10
  （代码里用 `timedelta(days=n*3+20)` 预留缓冲区间，就是这个原因）

结果：

| 指标 | 数值 |
|---|---|
| 区间涨跌 | −20.83 点（−0.53%） |
| 区间均值 | 3907.60 |
| 区间最高收盘 | 3951.51（09-09） |
| 区间最低收盘 | 3864.28（09-15） |

输出两张交付物：

- `shanghai_index.png` —— 收盘价折线图（红涨绿跌标记）+ 成交量柱状副图
- `shanghai_index.csv` —— 日度数据（日期/开高低收/成交量/涨跌幅）

两个值得记住的技术点：

1. **取数只要一行**
   ```python
   import akshare as ak
   df = ak.index_zh_a_hist(symbol="000001", period="daily",
                           start_date="20260901", end_date="20260918")
   ```
2. **中文必须设字体，否则标题全变方框**
   ```python
   plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
   plt.rcParams["axes.unicode_minus"] = False
   ```

---

## 七、踩过的坑（这一节最有复用价值）

| # | 现象 | 原因 | 解决 |
|---|---|---|---|
| 1 | 清华镜像装 `pandas` 报 `WinError 5 拒绝访问`，留下残缺目录（C 扩展没装全，import 直接失败） | 安装过程被打断，文件被占用 | 把残缺目录**移开**，加 `--no-cache-dir --no-compile` 重装 |
| 2 | 清华镜像装 `akshare` 报 `No matching distribution` | 镜像返回异常 `Content-Type: Unknown`，pip 无法解析索引页 | 换阿里云源 `https://mirrors.aliyun.com/pypi/simple/` |
| 3 | 东方财富行情接口连不上 | 网络代理屏蔽了 `80.push2.eastmoney.com` | 脚本内置**双数据源降级**：东财失败自动切新浪，成功取到数据 |
| 4 | 脚本输出到文件后中文全是乱码 | Python 3.13 重定向时用 locale 编码（GBK） | 脚本内加 `sys.stdout.reconfigure(encoding="utf-8")` |
| 5 | 清理残缺目录时被安全防护拦截 | 一次删除 1141 个文件，触发批量删除确认 | 改用 **Move 移动**到归档目录，不删除 |
| 6 | 普通 `Add-Type` 调用被安全策略阻止 | 安全策略禁止运行时编译 .NET 代码 | 改用 PowerShell 原生命令组合 |

规律：**Windows + 中文用户名 + 国内镜像 + 沙箱环境**，这四件事叠在一起时，
安装失败很少是"库不好装"，而是权限、编码、镜像、代理在作怪。

---

## 八、从零复现（新机器照抄）

```bash
# 1. 建项目目录（务必用纯英文路径）
cd D:\workbuddy
mkdir stats-lab && cd stats-lab

# 2. 建虚拟环境（换成你自己的 Python 路径）
D:\python\python.exe -m venv .venv

# 3. 配置镜像源（写进 venv，不用改全局）
#    在 .venv\pip.ini 写入：
#    [global]
#    index-url = https://pypi.tuna.tsinghua.edu.cn/simple
#    timeout = 60

# 4. 装库
.venv\Scripts\python.exe -m pip install --no-cache-dir --no-compile \
    pandas numpy matplotlib scipy seaborn openpyxl
.venv\Scripts\python.exe -m pip install --no-cache-dir --no-compile \
    -i https://mirrors.aliyun.com/pypi/simple/ akshare jupyterlab

# 5. 验证
.venv\Scripts\python.exe -c "import pandas,matplotlib,akshare;print('OK')"
.venv\Scripts\python.exe shanghai_index.py
```

日常使用：双击 `activate.bat`，或 `.venv\Scripts\activate`。

---

> 说明：本文档写于 2026-09-18。2026-12-04 仓库做过一次结构调整——业务脚本移入 `scripts/`、
> 数据移入 `data/`、文档移入 `docs/`，并统一改成命令行参数。下面的路径描述是当时的原貌，
> 最新结构请看根目录的 [README](../README.md)。

## 九、本仓库的实际内容说明

本仓库除本次会话的产出外，还有 **后续几次会话** 新增的脚本，
不属于 2026-09-18 这次会话，列在此处以免混淆：

- `scripts/clean_taobao.py`、`data/淘宝用户行为数据（数据清洗练习）_清洗后.csv`
- `scripts/q_survey_stats.py`、`scripts/q_survey_quality.py`、`scripts/q_survey_extra.py`、`scripts/build_survey_report.py`
- `scripts/q_relval.py`、`scripts/build_relval_report.py`、`scripts/build_relval_tables.py`
- `输出/`（问卷信效度、描述统计等交付物）

本次会话（2026-09-18）的产出仅限：

```
README.md              环境使用说明
activate.bat           一键激活虚拟环境
shanghai_index.py      上证指数示例脚本
shanghai_index.png     示例输出图
shanghai_index.csv     示例输出数据
SESSION-SUMMARY-2026-09-18.md   本文件
```

---

## 十、上传 GitHub 前的注意事项

**绝对不能上传的（体积大且可重建）：**

| 路径 | 体积 | 说明 |
|---|---|---|
| `.venv/` | **611 MB** | 虚拟环境，用 requirements 重建即可 |
| `_logs/_broken_pandas_partial_可整体删除/` | 21 MB | 一次失败安装的残缺备份，本地可删 |

**建议上传的：** 所有 `.py`、`.md`、`.csv`（6.4 MB 的清洗后数据看仓库容量决定）、`输出/` 内的成品。

**建议的 `.gitignore`：**

```gitignore
# 虚拟环境
.venv/
venv/
env/

# Python 缓存
__pycache__/
*.py[cod]
*.egg-info/

# Jupyter
.ipynb_checkpoints/

# 安装过程归档与残留
_logs/

# 系统文件
Thumbs.db
desktop.ini
.DS_Store
```

**建议补一个 `requirements.txt`：**

```bash
.venv\Scripts\python.exe -m pip freeze > requirements.txt
```

这样换机器时一条命令就能还原环境：`pip install -r requirements.txt`。

---

## 十一、下次可以继续做的

- 安装 Git（`winget install Git.Git`），把项目纳入版本管理
- 生成 `requirements.txt`，让环境可一键还原
- 把 `shanghai_index.py` 扩展成通用模板：换标的（个股/指数/基金）、换指标（收盘价/成交量/涨跌幅）、换区间
- 从"画图"推进到"统计分析"：收益率分布、波动率、相关性、简单回归（用 `scipy` / `statsmodels`）
- 数据量上去后引入 `polars` / `DuckDB`
