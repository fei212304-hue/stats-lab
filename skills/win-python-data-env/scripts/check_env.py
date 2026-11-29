# -*- coding: utf-8 -*-
"""
数据分析环境自检

用法：
    <venv>\\Scripts\\python.exe check_env.py
    <venv>\\Scripts\\python.exe check_env.py --json

逐个 import 目标库，报告版本与失败原因。
不要用一行 import 测试多个库——失败了定位不到。
"""

import importlib
import json
import os
import sys

# 库名 -> 说明。按需增删。
TARGETS = {
    "numpy": "数值计算底座",
    "pandas": "表格数据结构",
    "matplotlib": "绘图基础库",
    "scipy": "科学计算 / 统计检验",
    "seaborn": "统计可视化",
    "openpyxl": "读写 xlsx",
    "akshare": "中国金融数据接口",
    "jupyterlab": "交互式笔记本",
}


def check_python():
    info = {
        "version": sys.version.split()[0],
        "executable": sys.executable,
        "prefix": sys.prefix,
        "is_venv": sys.prefix != sys.base_prefix,
        "cwd": os.getcwd(),
    }
    return info


def check_libs():
    results = []
    for name, desc in TARGETS.items():
        item = {"name": name, "desc": desc}
        try:
            mod = importlib.import_module(name)
            item["ok"] = True
            item["version"] = getattr(mod, "__version__", "?")
        except Exception as exc:
            item["ok"] = False
            item["error"] = f"{type(exc).__name__}: {exc}"
        results.append(item)
    return results


def check_cjk_font():
    """matplotlib 是否能找到中文字体——找不到时标题会画成方框"""
    try:
        from matplotlib import font_manager
    except Exception as exc:
        return {"ok": False, "error": f"matplotlib 不可用: {exc}"}

    wanted = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Source Han Sans SC"]
    available = {f.name for f in font_manager.fontManager.ttflist}
    found = [w for w in wanted if w in available]
    return {"ok": bool(found), "found": found, "candidates": wanted}


def main():
    py = check_python()
    libs = check_libs()
    font = check_cjk_font()

    if "--json" in sys.argv:
        print(json.dumps({"python": py, "libs": libs, "cjk_font": font},
                         ensure_ascii=False, indent=2))
    else:
        print("=" * 52)
        print(f"Python   : {py['version']}")
        print(f"解释器   : {py['executable']}")
        print(f"环境前缀 : {py['prefix']}")
        print(f"虚拟环境 : {'是' if py['is_venv'] else '否  <-- 注意，可能装错地方了'}")
        print("=" * 52)
        for it in libs:
            if it["ok"]:
                print(f"{it['name']:<12} OK    {it['version']:<12} {it['desc']}")
            else:
                print(f"{it['name']:<12} FAIL  {it['error']}")
        print("-" * 52)
        if font["ok"]:
            print(f"中文字体 : OK    {', '.join(font['found'])}")
        else:
            print("中文字体 : FAIL  未找到可用中文字体，图表中文会显示为方框")
            print(f"           候选: {', '.join(font['candidates'])}")
        print("=" * 52)

        ok_n = sum(1 for i in libs if i["ok"])
        print(f"合计: {ok_n}/{len(libs)} 个库可用")

        if not py["is_venv"]:
            print("\n警告: 当前不在虚拟环境内。若这是你的项目环境，请改用 .venv 里的 python.exe。")

    all_ok = all(i["ok"] for i in libs) and font["ok"]
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
