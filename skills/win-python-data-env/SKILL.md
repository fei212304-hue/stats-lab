---
name: win-python-data-env
description: 在 Windows 机器上从零搭建或修复 Python 数据分析环境——建虚拟环境、配置国内镜像源、安装 pandas/numpy/matplotlib/scipy/akshare 等库、排查 pip 装包失败，并用真实数据端到端验证。当出现以下情况时使用：给新电脑配置数据分析环境、pip install 报 WinError 5 或"找不到包"或长时间卡住、同一台机器上有多个 Python 导致 import 失败、需要装 akshare 取 A 股行情、或不确定做数据分析到底该装哪些库。
agent_created: true
---

# Windows Python 数据分析环境搭建

## 用途

把一台（通常还比较干净的）Windows 机器，变成能跑 pandas 分析 + akshare 取数 + matplotlib 出图的工作环境。
重点不是"该装哪些库"，而是**避开 Windows 上会让 `pip install` 莫名其妙失败的几类问题**：
中文路径、多个 Python 互相干扰、国内镜像源异常、权限与杀毒软件拦截。

## 何时使用

适用：
- 用户问"做数据分析需要装什么""我这台电脑要准备什么"
- `pip install` 失败：`WinError 5 拒绝访问`、`No matching distribution found`、长时间卡住
- `import pandas` 报错，但用户坚信自己装过了（多半装到了另一个 Python）
- 要装 akshare / tushare 取中国金融数据

不适用：
- 只需运行不依赖第三方库的脚本
- 环境已就绪，只需写分析代码

## 核心原则

1. **先体检，再动手。** 盲装是这类任务最常见的浪费。先确认机器上有几个 Python、各自装了什么。
2. **绝不动全局环境。** 一律建虚拟环境，镜像源写进 venv 内部的 `pip.ini`，不改用户的全局 pip 配置。
3. **项目路径必须纯 ASCII。** 中文路径会在编码、临时文件、编译缓存等环节零散地炸。
4. **分批装，便于定位。** 先轻量核心库，再重依赖库。一次装 9 个包失败了，不知道该怪谁。
5. **装完必须端到端验证。** "装上"和"能用"是两件事，用真实数据跑一遍才算完成。

## 步骤

### 1. 体检

先摸清现状，记下结果再决定装什么。

```bash
# 机器上有几个 Python
py -0p                      # Windows launcher，列出所有已注册版本
where python
where python3

# 每个 Python 装了什么（对每个找到的路径都跑一次）
<python路径> -m pip list
```

同时确认 `git`、`node`、`conda`、`jupyter` 是否已存在。

若发现多个 Python（很常见：系统版 + 某工具自带 + Anaconda），**选定一个作基础解释器**，
后续所有命令写绝对路径，不要依赖裸 `python` 命令。

### 2. 选项目路径

```
良好：D:\workbuddy\stats-lab
避免：含中文（C:\Users\张三\...）、含空格、路径过深
```

检查用户目录：`echo %USERPROFILE%`。若含中文，**不要**把项目建在用户目录下，改到 `D:\` 根目录旁。

### 3. 建虚拟环境

```bash
<基础python> -m venv D:\workbuddy\stats-lab\.venv
```

验证：
```bash
D:\workbuddy\stats-lab\.venv\Scripts\python.exe -c "import sys;print(sys.version)"
```

之后所有安装、运行都用 venv 内 `python.exe` 的绝对路径，**不要**先 `activate` 再跑——
脚本和自动化任务里忘记激活是最常见的错误来源。

### 4. 配置镜像源（只作用于该 venv）

在 `<venv>\pip.ini` 写入：

```ini
[global]
index-url = https://pypi.tuna.tsinghua.edu.cn/simple
trusted-host = pypi.tuna.tsinghua.edu.cn
timeout = 60
```

venv 内的 `pip.ini` 只对该环境生效，不污染全局配置，删 venv 即彻底清除。

### 5. 分批安装

第一批（核心，依赖清晰）：

```bash
<venv>\Scripts\python.exe -m pip install --no-cache-dir --no-compile ^
    pandas numpy matplotlib scipy seaborn openpyxl
```

第二批（重依赖，单独装以便定位失败）：

```bash
<venv>\Scripts\python.exe -m pip install --no-cache-dir --no-compile ^
    -i https://mirrors.aliyun.com/pypi/simple/ akshare jupyterlab
```

`--no-compile` 明显减少安装时的文件写入量，能规避一部分杀毒软件实时扫描造成的 `WinError 5`。
`--no-cache-dir` 避免复用已损坏的缓存包。

### 6. 逐库验证

运行 `scripts/check_env.py`，逐个 import 并报告版本与失败原因：

```bash
<venv>\Scripts\python.exe scripts/check_env.py
```

不要写成一行 `import pandas, matplotlib` —— 失败了看不出是哪个出问题、也看不到原因。

### 7. 端到端验证

用真实数据跑通完整链路，而不是只验证 import。
取数 + 出图的现成模板见 `assets/index_line_chart.py`（A 股指数日线，双数据源降级，红涨绿跌，中文正常）。

## 装不上时

按 `references/windows-pitfalls.md` 的排查表逐条对照。
那一节是这类任务真正省时间的地方：六类高频失败的**现象 → 根因 → 处置**已经对应好，不要从零猜。

## 库的选型边界

| 场景 | 选择 |
|---|---|
| 十万行以内的表格分析 | pandas |
| 百万行级 | polars / DuckDB |
| 千万行以上、要分布式 | Spark（pyspark）—— 本科课程作业用不到 |
| A 股 / 港股 / 基金 / 期货 / 宏观数据 | akshare（免费免注册）；需更规范数据用 tushare（要 token） |
| 假设检验、回归 | scipy / statsmodels |
| 交互式边写边看 | jupyterlab |

不必同时装 conda 和 venv，二选一即可。

## 完成标准

- [ ] venv 内 `check_env.py` 全部通过
- [ ] 能跑通一个取真实数据 + 出图的脚本
- [ ] 用户知道怎么启动环境（`activate.bat` 或 venv 内 python 绝对路径）
- [ ] 全局 pip 配置未被修改，用户原有 Python 未受影响
