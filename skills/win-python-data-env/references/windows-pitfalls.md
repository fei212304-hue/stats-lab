# Windows 上 pip 装包失败 · 排查表

按现象对号入座。不要从零猜，六类覆盖了绝大多数情况。

---

## 1. `[WinError 5] 拒绝访问` / Permission denied

**现象**
```
ERROR: Could not install packages due to an OSError: [WinError 5] 拒绝访问。: '...\site-packages\pandas\tests\scalar\interval'
Check the permissions.
```
或 `[Errno 13] Permission denied`。

**根因**（按概率排序）
1. 杀毒软件 / Windows Defender 实时保护正在扫描刚解压出的成千上万个小文件，把文件锁住了
2. 该 Python 正被另一个进程占用（IDE、Jupyter、另一个终端）
3. 目录确实没有写权限（少见，除非装在 Program Files）

**处置**
```bash
# 1) 先重试一次——杀毒扫描是一次性的，第二次往往就过
pip install --no-cache-dir --no-compile pandas

# 2) 仍失败：确认没有进程占用
#    关闭 IDE / Jupyter / 其他终端后再试

# 3) 还失败：把杀毒软件的实时保护临时关掉，或把项目目录加入排除项

# 4) 加 --user 走用户目录（仅当装在系统 Python 且无管理员权限时）
```

**关键：失败后一定要检查残留。** 安装中断会在 site-packages 留下**残缺的包目录**
（有目录、无 dist-info），此时 import 会报
`ImportError: C extension: xxx not built`——看起来像版本问题，实际是半成品。
必须先把这个残缺目录移走，再重装。

**不要**用 `Remove-Item -Recurse` 直接删（大量文件会触发安全防护）。
改用**移动**：
```powershell
Move-Item "$sp\pandas" "D:\backup\pandas_broken" -Force
```
移走后再 `pip install`。

---

## 2. `No matching distribution found` / `Could not find a version that satisfies`

**现象**
```
WARNING: Skipping page https://pypi.tuna.tsinghua.edu.cn/simple/akshare/ because
the GET request got Content-Type: Unknown.
ERROR: Could not find a version that satisfies the requirement akshare (from versions: none)
```

**根因**
镜像站对某个包的索引页返回了非标准 `Content-Type`，pip 无法解析。
新版 pip 对此检查更严格，所以**同一个包旧版 pip 能装、新版 pip 却装不上**。
清华源对少数包（如 akshare）会偶发这个问题。

**处置**
换镜像源，不要死磕：
```bash
pip install -i https://mirrors.aliyun.com/pypi/simple/ akshare
# 其他备选：
#   https://pypi.org/simple/                                  （官方，慢但全）
#   https://mirrors.cloud.tencent.com/pypi/simple/
#   https://mirrors.ustc.edu.cn/pypi/simple/
```

若换源仍失败，加 `-v` 看具体是哪个 URL 出错，再判断是网络还是包名问题。

---

## 3. `pip install` 长时间卡住 / 下载几百 KB/s

**根因**：没用国内镜像，或在用官方源的 CDN。

**处置**：配置镜像到 venv 局部的 `pip.ini`（不污染全局）：
```ini
[global]
index-url = https://pypi.tuna.tsinghua.edu.cn/simple
trusted-host = pypi.tuna.tsinghua.edu.cn
timeout = 60
```

验证是否生效：pip 输出第一行会打印 `Looking in indexes: ...`。

---

## 4. `ModuleNotFoundError: No module named 'xxx'`，但明明装过

**根因**：机器上有多个 Python，装和跑用的不是同一个。这是 Windows 上最高频的困惑。

**处置**
```bash
# 1) 列出所有已注册的 Python
py -0p
where python

# 2) 确认"装到了哪"
<python路径> -m pip show pandas     # 看 Location

# 3) 确认"跑的是哪个"
python -c "import sys;print(sys.executable)"

# 4) 统一：后续全部用绝对路径
D:\workbuddy\stats-lab\.venv\Scripts\python.exe -m pip install pandas
D:\workbuddy\stats-lab\.venv\Scripts\python.exe your_script.py
```

判断是否在虚拟环境内：
```python
import sys
print(sys.prefix != sys.base_prefix)   # True 表示在 venv 内
```

---

## 5. 路径含中文导致的各种怪错

**现象**：编码错误、文件找不到、临时文件写入失败、编译缓存异常——
报错信息五花八门，但根因都是路径。

**根因**：中文用户名（`C:\Users\张三`）、中文项目名、中文文件名。
部分旧工具、C 扩展编译、matplotlib 字体缓存对非 ASCII 路径处理不健壮。

**处置**
- 项目目录一律纯 ASCII：`D:\workbuddy\stats-lab`
- 已在中文目录下的项目，**新建**到英文路径，不要就地改名（虚拟环境里的绝对路径会失效）
- 检查：`echo %USERPROFILE%`

---

## 6. 控制台中文输出乱码（`锟斤拷` / `鎷掔粷璁块棶`）

**现象**：脚本把输出重定向到文件后，中文全变成乱码；直接打印却正常。

**根因**：Python 3 在 Windows 上默认按 locale 编码（GBK/cp936）写 stdout，
重定向时与读取方（UTF-8）不匹配。

**处置**：脚本入口加一行
```python
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
```

或设置环境变量 `PYTHONIOENCODING=utf-8`。

**注意**：这只会影响输出显示，不影响数据本身和图片。

---

## 附：判断"真装好了"的三个层次

| 层次 | 检查 | 能说明什么 |
|---|---|---|
| 1. 包管理器认为装了 | `pip show pandas` 有输出 | pip 的元数据存在 |
| 2. 能 import | `python -c "import pandas"` | 依赖与 C 扩展完整 |
| 3. 能真干活 | 跑一个真实数据分析脚本 | 端到端可用 |

**只做到第 1 层就宣布成功，是这类任务最常见的自我欺骗。** 至少做到第 2 层，
关键交付要做到第 3 层。
