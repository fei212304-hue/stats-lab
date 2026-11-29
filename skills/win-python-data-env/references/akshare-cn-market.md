# A 股行情取数与出图规范（akshare）

## 一、取数接口

### 指数（本项目实测验证过的两个）

```python
import akshare as ak

# ① 东方财富，字段规范，可指定区间 —— 首选
df = ak.index_zh_a_hist(
    symbol="000001",          # 上证指数；深证成指 399001；创业板指 399006
    period="daily",
    start_date="20260901",
    end_date="20260918",
)
# 返回列：日期 开盘 收盘 最高 最低 成交量 成交额 振幅 涨跌幅 涨跌额 换手率

# ② 新浪，返回全历史，无区间参数 —— 备用
df = ak.stock_zh_index_daily(symbol="sh000001")   # 注意带 sh/sz 前缀
# 返回列：date open high low close volume
```

### 个股 / ETF（常用，使用前先打印 columns 确认字段）

```python
ak.stock_zh_a_hist(symbol="600519", period="daily",
                   start_date="20260101", end_date="20260918", adjust="qfq")
ak.fund_etf_hist_em(symbol="510300", period="daily", adjust="qfq")
```

**字段名会随 akshare 版本变化。** 不要凭记忆写 `df["close"]`，
先 `print(df.columns.tolist())` 再取。中文列名要显式 rename 成英文，避免后续代码到处是中文键。

---

## 二、双数据源降级（必须做）

单一数据源不可靠：接口改版、反爬、公司网络策略、地域限制都会导致失败。
**取数函数必须写成"主源失败自动切备源"**，否则交付物会因为一次网络抖动而拿不出来。

```python
def fetch_index(code="000001", symbol="sh000001", n_days=10):
    try:
        df = fetch_by_eastmoney(code, n_days)
        src = "东方财富 · akshare.index_zh_a_hist"
    except Exception as exc:
        print(f"[提示] 东财接口失败（{exc}），改用新浪接口重试…")
        df = fetch_by_sina(symbol)
        src = "新浪财经 · akshare.stock_zh_index_daily"
    return df, src
```

实测遇到过：`80.push2.eastmoney.com` 在某些网络环境下被代理直接断开
（`RemoteDisconnected`），此时新浪接口仍然可用。

**降级后要告知用户数据来源**，不要悄悄换源——不同源的口径、复权方式可能不同。

---

## 三、"最近 N 天"的正确算法

**交易日 ≠ 自然日。** 周末和法定节假日没有数据。

错误做法：`start = today - timedelta(days=10)` → 可能只拿到 6~7 个交易日。

正确做法：预留缓冲区间，取回后再 `tail(n)`：

```python
start = end - timedelta(days=n_days * 3 + 20)
df = df.sort_values("date").tail(n_days).reset_index(drop=True)
```

`*3` 覆盖"周末 + 小长假"，`+20` 再兜一层。取多了再截，比取少了重抓好。

节假日清单不要自己写死——A 股调休每年都变，写死必出错。

---

## 四、单位陷阱

- `stock_zh_index_daily` 的 `volume` 单位是**股**，上证指数量级在 10^10 左右
- 东财接口的 `成交量` 常以**手**为单位（1 手 = 100 股）
- 画图时统一换算成"亿股"，并在轴标签写明单位

```python
ax2.bar(dates, df["volume"] / 1e8)
ax2.set_ylabel("成交量（亿股）")
```

**成交量是不是同一口径，直接比不同数据源的数字会得出错误结论。**

---

## 五、出图规范（A 股场景）

| 项目 | 规范 |
|---|---|
| 涨跌配色 | **涨 = 红，跌 = 绿**（与欧美相反，不要用默认主题色） |
| 中文字体 | 必须显式设置，否则标题和轴标签全是方框 |
| 负号 | 关闭 unicode 负号，否则 `-1.2` 可能显示成方块 |
| 图形类型 | 收盘价折线 + 成交量柱状，上下双子图共享 x 轴 |
| 数值标注 | 折线图每个点标注数值，学习场景下便于对照数据表 |

```python
import matplotlib
matplotlib.use("Agg")                       # 不弹窗，直接存文件
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

RED, GREEN = "#E24B4A", "#639922"           # A 股习惯：涨红跌绿
```

配色要点：
- 点位按当日涨跌染色（`close >= 前一日 close` → 红，否则绿），比单一颜色更能传达信息
- 折线本身用中性蓝（`#185FA5`），避免和涨跌色混淆
- 只保留必要边框：去掉 top/right spine，网格只留 y 轴虚线

---

## 六、输出与留痕

交付时同时给三样：

1. **PNG 图** —— `dpi=150`、`bbox_inches="tight"`、`facecolor="white"`
2. **CSV 数据** —— `encoding="utf-8-sig"`（带 BOM，Excel 打开不乱码）
3. **图脚注** —— 数据来源 + 生成时间，方便日后核对

```python
csv = "shanghai_index.csv"
df.to_csv(csv, index=False, encoding="utf-8-sig")
```

脚注写法：

```python
fig.text(0.01, 0.005,
         f"数据来源：{source}　|　生成时间：{datetime.now():%Y-%m-%d %H:%M}",
         fontsize=8, color="#888780")
```

数据类交付物**没有来源标注就等于没有可复现性**，尤其当数据源会随降级策略变化时。

---

## 七、已知限制

- akshare 是网页接口的封装，**依赖对方页面结构**，升级 akshare 才能跟上对方改版
- 免费接口有频率限制，批量抓多只标的要加 `time.sleep`
- 不做复权的话，个股除权日会出现价格跳空，长周期分析必须用 `adjust="qfq"`
- 指数不复权；个股比较时要注意复权口径一致
