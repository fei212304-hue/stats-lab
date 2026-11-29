# stats-lab · 你的数据分析工作台

这是为你（本科阶段，用 AI 工具做大数据统计分析）准备的第一套本地环境。
全部装在一个**独立的虚拟环境**里，不会影响你电脑上原有的任何 Python。

- 位置：`D:\workbuddy\stats-lab`
- 基础 Python：`D:\python\python.exe`（3.13.2）
- 虚拟环境：`D:\workbuddy\stats-lab\.venv`
- 包镜像源：清华 TUNA（已写进 `.venv\pip.ini`，只对本项目生效）

---

## 一、怎么用（从最省事到最灵活）

### 方式 1：双击 `运行示例.bat`（推荐，什么都不用记）

双击后会弹出命令行窗口，自动激活环境、跑完脚本、显示结果，最后停住让你看清楚。
图和数据会生成在同一个文件夹里。

### 方式 2：双击 `activate.bat`

只激活环境，不跑东西。窗口里可以自己敲：

```bash
python 任意脚本名.py
jupyter lab
deactivate
```

### 方式 2：手动激活（推荐记住，通用）

```bash
cd /d D:\workbuddy\stats-lab
.venv\Scripts\activate
python shanghai_index.py
```

看到命令行前面出现 `(.venv)` 就说明激活成功了。

### 方式 3：不激活，直接用绝对路径

```bash
D:\workbuddy\stats-lab\.venv\Scripts\python.exe shanghai_index.py
```

这招在脚本、定时任务里最稳，不会因为忘了激活而出错。

---

## 二、装了哪些库，各自干什么

| 库 | 作用 | 在你这个任务里的角色 |
|---|---|---|
| `pandas` | 表格数据结构 DataFrame | 把日度行情装成表、筛选最近 10 个交易日 |
| `numpy` | 数值计算底座 | pandas 的依赖，统计计算 |
| `matplotlib` | 绘图基础库 | 画折线图、柱状图 |
| `seaborn` | 统计可视化（基于 matplotlib） | 以后画分布图、热力图更省事 |
| `scipy` | 科学计算 | 统计检验、插值、优化 |
| `openpyxl` | 读写 Excel | 数据导出成 .xlsx |
| `akshare` | **免费的中国金融数据接口** | 取上证指数日度行情 |
| `jupyterlab` | 交互式笔记本 | 边写边看结果，学习阶段的主力工具 |

想装新库时（记得先激活环境）：

```bash
pip install 库名
```

---

## 三、示例：上证指数最近 10 个交易日

```bash
python shanghai_index.py
```

输出两个文件：

- `shanghai_index.csv` —— 日度数据（日期、开盘、最高、最低、收盘、成交量、涨跌幅）
- `shanghai_index.png` —— 收盘价折线图 + 成交量柱状图

脚本里的两个关键点，值得记住：

**1. 取数只有一行**

```python
import akshare as ak
df = ak.index_zh_a_hist(symbol="000001", period="daily",
                        start_date="20260901", end_date="20260918")
```

**2. 中文必须设字体，否则标题变成方框**

```python
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
```

---

## 四、新手必踩的坑

| 症状 | 原因 | 解决 |
|---|---|---|
| `No module named 'pandas'` | 忘了激活虚拟环境，用到了别的 Python | 运行前先 `.venv\Scripts\activate` |
| 装在环境里却 import 不到 | 电脑上有 3 个 Python，装 A 用 B | 认准 `.venv\Scripts\python.exe` |
| 下载库极慢 / 超时 | 用了国外源 | 已配清华源；换环境时执行 `pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple` |
| 图表标题是方框 | matplotlib 没中文字体 | 设 `font.sans-serif` 为 `Microsoft YaHei` |
| 报错含乱码路径 | 路径里有中文 | 项目目录用纯英文，如 `D:\workbuddy\stats-lab` |
| 装包失败，无报错 | 被安全软件拦截 | 查看杀毒软件的拦截记录 |

---

## 五、关于数据源

- **akshare** —— 免费、开源、免注册，覆盖 A 股/港股/美股/基金/期货/宏观。**学习阶段首选**
- **tushare** —— 数据更规范，需注册拿 token，部分接口要积分
- **直连网页接口** —— 用 `requests` 抓新浪/东财，灵活但对方改版就失效

注意：指数数据**只有交易日有**，周末和法定节假日是缺失的。
"最近 10 天"应该按**交易日**取，不是按自然日减 10。脚本里用 `timedelta(days=n*3+20)`
预留缓冲区间就是这个原因。

---

## 六、常见概念的边界

| 数据规模 | 该用什么 |
|---|---|
| 十万行以内 | pandas 足够 |
| 百万行级 | polars / DuckDB |
| 千万行以上、要分布式 | Spark（pyspark）、Hadoop 集群 |

本科阶段做课程作业、小论文，pandas 覆盖 95% 的场景，不需要碰 Hadoop。

---

## 七、换一台电脑怎么复现

`.venv\` 和 `_logs\` 都**不进仓库**（前者 600MB+，依赖不用版本管理；后者是一次安装的临时日志）。
clone 下来之后按这三步重建：

```bash
# 1. 建虚拟环境（用你本机的 Python）
python -m venv .venv
.venv\Scripts\activate

# 2. 按锁定版本装库
pip install -r requirements.txt

# 3. 验证
python scripts/check_env.py
```

`requirements.txt` 里是实测过的版本号，不是"最新版"——避免某天某个库升级把代码跑崩。
如果想升级到最新：`pip install -U -r requirements.txt`。

> 为什么不用 `git clone` 直接跑？因为 Python 依赖里有大量编译好的二进制文件，
> 它们和操作系统、CPU 架构绑定。在 Windows 上装的 `.venv` 拷到 Mac 上直接用会炸。
> 所以这类文件从来不进版本库，而是用 `requirements.txt` 记录"要装什么"，由每台机器自己装。

## 八、目录里的其他东西

| 路径 | 说明 |
|---|---|
| `运行示例.bat` | **双击**跑上证指数示例，不用敲命令 |
| `一键备份.bat` | **双击**把改动提交并上传到 GitHub |
| `.venv\` | 虚拟环境本体，别手动改里面的文件，也**不进仓库** |
| `_logs\` | 搭建过程的安装日志。里面有个 `_broken_pandas_partial_可整体删除\` 是失败安装的残留备份，**可以直接删掉**，能省 100MB+ |
| `skills\win-python-data-env\` | 这次搭环境沉淀下来的可复用技能（给 AI 看的操作卡），换电脑时照着它走 |
| `SESSION-SUMMARY-2026-09-18.md` | 本次会话的完整记录：做了什么、踩了哪些坑、怎么解决的 |
| `输出\` | 后续问卷分析生成的报告（xlsx / html / docx） |

## 九、备份到 GitHub（双击就行）

改完代码、跑出新图之后，双击 **`一键备份.bat`**。它会自动完成三件事：

1. 检查有哪些改动
2. 记录下来（提交）
3. 上传到 GitHub

全程不需要输入任何东西。没有改动时会提示「不需要备份」，不会产生空记录。

备份地址：https://github.com/fei212304-hue/stats-lab

### 它背后的三条命令

看懂这三行，你就理解了所有代码仓库在做什么：

```bash
git status      # 照镜子：现在改了什么（只读，不改变任何东西）
git add -A      # 把改动放进待提交的篮子
git commit -m "说明这次改了什么"   # 正式记一笔，产生一个存档点
git push        # 把存档点送到 GitHub
```

`一键备份.bat` 就是把这四步打包成一次点击。**这只影响"备份"，不影响你正常使用**——
每天跑脚本、画图、改代码，都不需要碰这些命令。

### 两个细节

- `user.email` 用的是 GitHub 的 `users.noreply.github.com` 地址，不是真实邮箱，
  这样提交记录里不会泄露你的私人邮箱
- 登录凭据由 Windows 凭据管理器保存（`git credential.helper=manager`），
  所以推送时不会反复让你输密码。凭据失效时 git 会自己弹登录窗口，登一次就好

