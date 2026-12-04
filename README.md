# stats-lab · 数据分析工作台

一套可复现的 Windows Python 数据分析环境，包含：

- 独立的虚拟环境（不污染机器上已有的 Python）
- 两个联网即可运行的行情示例（单指数、多指数对比）
- 一套问卷描述统计与信效度分析脚本
- Windows 上装包踩坑的记录，以及沉淀出来的可复用技能

![上证指数示例](docs/images/shanghai_index.png)

> 下文出现的 `D:\workbuddy\stats-lab` 是本机示例路径。克隆到别的盘或目录时，按实际位置替换即可，代码里没有写死任何绝对路径。

---

## 目录

- [1. 这个仓库是什么](#1-这个仓库是什么)
- [2. 三分钟上手](#2-三分钟上手)
- [3. 目录结构](#3-目录结构)
- [4. 四种运行方式](#4-四种运行方式)
- [5. 装了哪些库](#5-装了哪些库)
- [6. 示例：上证指数最近 10 个交易日](#6-示例上证指数最近-10-个交易日)
- [7. 脚本清单：哪些能直接跑](#7-脚本清单哪些能直接跑)
- [8. 新手必踩的坑](#8-新手必踩的坑)
- [9. 换一台电脑复现](#9-换一台电脑复现)
- [10. 备份到 GitHub](#10-备份到-github)
- [11. 数据源与规模边界](#11-数据源与规模边界)
- [12. 许可证](#12-许可证)

---

## 1. 这个仓库是什么

一个**本科阶段做统计分析的工作台**，不是教程，也不是数据集。

它解决的是这样一类问题：想用 Python 做数据分析，但机器上装了三四个 Python，`pip install` 报 `WinError 5`，装完 `import pandas` 又说找不到。

现在的做法是：所有库都装进项目内的 `.venv`，用哪个解释器、装了什么版本，都由 `requirements.txt` 锁定，换机器照着重装一遍即可。

**能直接用的部分**：环境重建流程、两个行情示例、环境自检脚本。

**需要你提供数据的部分**：`scripts/` 下的问卷和清洗脚本，它们要读你本地的 Excel / CSV，不附带数据文件。

---

## 2. 三分钟上手

### 如果就在这台已经配好的电脑上

双击 **`运行示例.bat`**。窗口会自己激活环境、联网取数、生成图片和 CSV，最后停住等你看完。

### 如果换了一台电脑

```bash
git clone https://github.com/fei212304-hue/stats-lab.git
cd stats-lab
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python scripts/check_env.py
```

最后一条输出 `合计: 8/8 个库可用` 才算装好。

---

## 3. 目录结构

```text
stats-lab/
├── README.md
├── LICENSE
├── requirements.txt          实测锁定的依赖版本
├── .gitignore
│
├── 运行示例.bat              双击：激活环境 + 跑示例
├── 一键备份.bat              双击：提交并推送到 GitHub
├── 怎么用.txt                一页纸说明
│
├── shanghai_index.py         示例：单指数日线 + 折线图
├── index_compare.py          示例：多指数走势对比
│
├── data/
│   └── 淘宝用户行为数据（数据清洗练习）_清洗后.csv   清洗脚本的产物
│
├── scripts/
│   ├── check_env.py          环境自检
│   ├── clean_taobao.py       淘宝数据清洗
│   ├── q_survey_stats.py     问卷描述统计
│   ├── q_survey_extra.py     问卷补充分析
│   ├── q_survey_quality.py   问卷质量深查
│   ├── q_relval.py           信度与效度
│   ├── build_survey_report.py    生成描述统计报告
│   ├── build_relval_tables.py    生成信效度三线表
│   └── build_relval_report.py    生成信效度报告
│
├── 输出/                     报告与 JSON 的默认输出位置
├── docs/
│   ├── SESSION-SUMMARY-2026-09-18.md   环境搭建的完整记录
│   └── images/                README 用的展示图
└── skills/
    └── win-python-data-env/  可复用技能（给 AI 执行的操作卡，自包含）
```

`.venv/` 和 `_logs/` 不进仓库，原因见第 9 节。

---

## 4. 四种运行方式

### 方式 1：双击 `运行示例.bat`

最省事。自动 `cd` 到项目目录、激活虚拟环境、运行 `shanghai_index.py`，结束后停住窗口。

### 方式 2：双击 `activate.bat`

只激活环境，不跑东西。窗口里可以自己敲：

```bash
python 任意脚本名.py
jupyter lab
deactivate
```

### 方式 3：手动激活（推荐记住，通用）

```bash
cd /d D:\workbuddy\stats-lab
.venv\Scripts\activate
python shanghai_index.py
```

命令行前面出现 `(.venv)` 就说明激活成功。

### 方式 4：不激活，直接用绝对路径

```bash
D:\workbuddy\stats-lab\.venv\Scripts\python.exe shanghai_index.py
```

写定时任务、被其他程序调用时最稳，不会因为忘了激活而用错解释器。

---

## 5. 装了哪些库

| 库 | 作用 | 在这个仓库里的角色 |
|---|---|---|
| `pandas` | 表格数据结构 DataFrame | 行情与问卷数据的主要载体 |
| `numpy` | 数值计算底座 | pandas 的依赖，统计计算 |
| `matplotlib` | 绘图基础库 | 折线图、柱状图 |
| `seaborn` | 统计可视化 | 分布图、热力图更省事 |
| `scipy` | 科学计算 | 统计检验、插值 |
| `openpyxl` | 读写 Excel | 导出 .xlsx 报告 |
| `python-docx` | 读写 Word | 生成三线表 .docx |
| `akshare` | 免费的中国金融数据接口 | 取上证指数等行情 |
| `jupyterlab` | 交互式笔记本 | 边写边看结果 |

装新库前先激活环境，然后：

```bash
pip install 库名
pip freeze > requirements.txt     # 别忘了把新版本锁进去
```

---

## 6. 示例：上证指数最近 10 个交易日

```bash
python shanghai_index.py
```

输出两个文件（每次运行都会覆盖）：

- `shanghai_index.csv` —— 日期、开盘、最高、最低、收盘、成交量
- `shanghai_index.png` —— 收盘价折线 + 成交量柱状图，红涨绿跌

改标的只需要动脚本顶部两行：

```python
INDEX_CODE = "000001"   # 000001 上证指数 / 399001 深证成指 / 399006 创业板指
N_DAYS = 10             # 取最近 N 个交易日
```

**起止日期不用手填**。脚本会按 `N_DAYS` 自动往前推自然日（`N_DAYS * 3 + 20` 天），拿到足够的交易日再截取最后 N 条。

两个值得记住的细节：

**① 取数做了双源降级。** 先试东方财富，失败自动切新浪财经；两个都不通才报错。国内网络环境下这一步很常见。

**② 中文字体必须显式设置**，否则标题会变成方框：

```python
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
```

### 多指数对比

```bash
python index_compare.py                          # 上证 vs 深证，60 个交易日
python index_compare.py 000001 399006 --days 250 # 上证 vs 创业板，一年
python index_compare.py 000300 000905 000852     # 三个指数一起
```

不同指数点位差一个数量级（上证 3600、深证 10800），直接画会挤成一高一低。脚本统一换算成**起点 = 100** 的相对涨跌：

![多指数对比](docs/images/index_compare.png)

---

## 7. 脚本清单：哪些能直接跑

**只有下面这两个不需要任何输入**，其余脚本都要传入数据文件：

| 脚本 | 作用 | 命令 | 需要的数据 |
|---|---|---|---|
| `shanghai_index.py` | 单指数日线 | `python shanghai_index.py` | 联网即可 |
| `index_compare.py` | 多指数对比 | `python index_compare.py 000001 399001` | 联网即可 |
| `scripts/check_env.py` | 环境自检 | `python scripts/check_env.py` | 无 |

`scripts/` 下的业务脚本**全部改成命令行参数**，不传参数会直接提示用法：

| 脚本 | 作用 | 命令 | 输出 |
|---|---|---|---|
| `clean_taobao.py` | 淘宝订单数据清洗 | `python scripts/clean_taobao.py 原始.csv` | `data/原始_清洗后.csv` |
| `q_survey_stats.py` | 描述统计 | `python scripts/q_survey_stats.py 问卷.xlsx` | `输出/问卷_描述统计.json` |
| `q_survey_extra.py` | 补充分析 | `python scripts/q_survey_extra.py 问卷.xlsx` | 控制台 |
| `q_survey_quality.py` | 质量深查 | `python scripts/q_survey_quality.py 问卷.xlsx` | 控制台 |
| `q_relval.py` | 信度与效度 | `python scripts/q_relval.py 问卷.xlsx` | `输出/问卷_信效度.json` |
| `build_survey_report.py` | 描述统计报告 | `python scripts/build_survey_report.py 问卷.xlsx` | `输出/*.html` + `*.xlsx` |
| `build_relval_tables.py` | 信效度三线表 | `python scripts/build_relval_tables.py 输出/问卷_信效度.json` | `输出/*.docx` + `*.html` |
| `build_relval_report.py` | 信效度报告 | `python scripts/build_relval_report.py 输出/问卷_信效度.json` | `输出/*.html` + `*.xlsx` |

所有脚本都支持 `--help` 和 `-o` 指定输出位置：

```bash
python scripts/clean_taobao.py --help
python scripts/clean_taobao.py 原始.csv -o 我的清洗结果.csv
```

### 问卷分析的依赖关系

```text
问卷.xlsx
├── q_survey_stats.py      → 输出/xxx_描述统计.json
├── q_survey_extra.py      → 控制台
├── q_survey_quality.py    → 控制台
├── build_survey_report.py → 输出/问卷描述统计报告.html + 表.xlsx
└── q_relval.py            → 输出/xxx_信效度.json
        ├── build_relval_tables.py → 三线表 .docx / .html
        └── build_relval_report.py → 信效度分析 .html + .xlsx
```

先跑 `q_relval.py`，才能跑最后两个。

> 注意：问卷脚本按题目编号（`A1`–`A16`、`CA1`–`DS3`）识别列名，只适用于同结构问卷。换问卷需要改脚本里的题组定义。

---

## 8. 新手必踩的坑

| 症状 | 原因 | 解决 |
|---|---|---|
| `No module named 'pandas'` | 忘了激活虚拟环境，用到了别的 Python | 运行前先 `.venv\Scripts\activate` |
| 装在环境里却 import 不到 | 机器上有多个 Python，装 A 用 B | 认准 `.venv\Scripts\python.exe` |
| 下载库极慢 / 超时 | 用了国外源 | 执行 `pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple` |
| 图表标题是方框 | matplotlib 没中文字体 | 设 `font.sans-serif` 为 `Microsoft YaHei` |
| 报错含乱码路径 | 路径里有中文 | 项目目录用纯英文，如 `D:\workbuddy\stats-lab` |
| 装包失败，无报错 | 被安全软件拦截 | 查看杀毒软件的拦截记录 |
| `WinError 5 拒绝访问` | 杀毒软件锁住了正在解压的文件 | 加 `--no-cache-dir --no-compile` 重试，或换镜像源 |
| 镜像源说"找不到包" | 某个镜像对特定包同步异常 | 换一个源，如阿里云 `https://mirrors.aliyun.com/pypi/simple/` |

---

## 9. 换一台电脑复现

`.venv/` 和 `_logs/` 都**不进仓库**：

- `.venv/` 有 600MB+，里面是编译好的二进制文件，和操作系统、CPU 架构绑定。Windows 上装的拷到 Mac 上直接崩
- `_logs/` 是一次安装过程的日志和失败残留，没有复用价值

所以仓库只记录"装什么、装哪个版本"，由每台机器自己装：

```bash
# 1. 建虚拟环境（用本机任意 Python 3.10+）
python -m venv .venv
.venv\Scripts\activate

# 2. 按锁定版本装库
pip install -r requirements.txt

# 3. 验证
python scripts/check_env.py
```

`requirements.txt` 里是实测过的版本号，不是"最新版"——避免某天某个库升级把代码跑崩。想升级到最新：

```bash
pip install -U -r requirements.txt
```

---

## 10. 备份到 GitHub

改完代码、跑出新图之后，双击 **`一键备份.bat`**。它会自动完成：

1. 检查有哪些改动
2. 生成一句能看懂的提交说明（含改动文件名）
3. 上传到 GitHub

没有改动时会提示「不需要备份」，不会产生空记录。也可以传一句自己的说明：

```bash
一键备份.bat "完成第三章数据清洗"
```

### 它背后的四条命令

看懂这四行，就理解了所有代码仓库在做什么：

```bash
git status                        # 照镜子：现在改了什么（只读）
git add -A                        # 把改动放进待提交的篮子
git commit -m "说明这次改了什么"    # 正式记一笔，产生一个存档点
git push                          # 把存档点送到 GitHub
```

### 两个细节

- `user.email` 用的是 GitHub 的 `users.noreply.github.com` 地址，不是真实邮箱，提交记录里不会泄露私人邮箱
- 凭据由 Windows 凭据管理器保存（`git credential.helper=manager`），推送时不会反复要求输密码

---

## 11. 数据源与规模边界

### 行情数据源

- **akshare** —— 免费、开源、免注册，覆盖 A 股/港股/美股/基金/期货/宏观。学习阶段首选
- **tushare** —— 数据更规范，需注册拿 token，部分接口要积分
- **直连网页接口** —— 用 `requests` 抓新浪/东财，灵活但对方改版就失效

**指数数据只有交易日有**，周末和法定节假日缺失。"最近 10 天"要按交易日取，不是自然日减 10。

### 数据规模

| 数据量 | 该用什么 |
|---|---|
| 十万行以内 | pandas 足够 |
| 百万行级 | polars / DuckDB |
| 千万行以上、要分布式 | Spark（pyspark）、Hadoop |

本科阶段做课程作业、小论文，pandas 覆盖绝大多数场景，不需要碰 Hadoop。

---

## 12. 许可证

[MIT](LICENSE)。可自由使用、修改、分发，保留版权声明即可。

---

## 附：关于 `skills/` 目录

`skills/win-python-data-env/` 是一份写给 AI 执行的技能卡（体检 → 建 venv → 配镜像 → 分批装 → 验证），和本文档是两种东西：

- **README**：给人看，讲"是什么、怎么用"
- **SKILL.md**：给 AI 看，只有可操作步骤和排查表

技能目录里的 `scripts/check_env.py` 与仓库 `scripts/check_env.py` 内容相同，是为了让技能单独安装时也能自包含运行。**修改时以 `scripts/` 那份为准，再同步过去。**
