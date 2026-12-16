# -*- coding: utf-8 -*-
"""
生成题目A要求的两张可视化图表
作者：祁舒颖  学号：202364103
图1：按质量维度的得分对比（6维度，含基准线与阈值线）
图2：按表的记录数与问题数对比（3表双口径）
规格：≥150dpi、宽≥1200px、中文字体正常、负号正常、配色避开红绿混淆
"""
import os, json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT  = os.path.join(ROOT, "03_应用")            # 应用内嵌图
REPORT_FIG = os.path.join(ROOT, "04_报告")      # 报告用图
for d in (OUT, REPORT_FIG): os.makedirs(d, exist_ok=True)
MID = os.path.join(ROOT, "02_分析", "中间结果")

# 中文字体：直接注册系统字体文件，避免依赖字体名缓存
font_paths = [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf",
              r"C:\Windows\Fonts\simsun.ttc"]
fp = next((p for p in font_paths if os.path.exists(p)), None)
if fp:
    fm.fontManager.addfont(fp)
    cname = fm.FontProperties(fname=fp).get_name()
else:
    cname = "SimHei"
plt.rcParams["font.sans-serif"] = [cname, "Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 120
plt.rcParams["savefig.dpi"] = 160

with open(os.path.join(MID, "汇总指标.json"), encoding="utf-8") as f:
    S = json.load(f)

dims = list(S["dim_scores"].keys())
scores = [S["dim_scores"][d] for d in dims]
weights = [S["dim_weights"][d] for d in dims]
hits = [S["dim_hits"][d] for d in dims]
total = S["score_total"]

# 统一配色（蓝—青—紫—橙—黄褐—靛，避开红绿混淆）
COLORS = ["#2E5A88", "#1F7A7A", "#5B4B8A", "#D08A2E", "#B08D3A", "#3A5BA0"]

# ------------------------------------------------------------------ 图1
fig, ax = plt.subplots(figsize=(12, 6.6))
bars = ax.bar(dims, scores, color=COLORS, edgecolor="#333333", linewidth=0.6, width=0.62)
ax.axhline(90, color="#D08A2E", ls="--", lw=1.4, label="良好线 90分")
ax.axhline(total, color="#1F7A7A", ls="-.", lw=1.6, label=f"加权总分 {total:.2f}")
for b, sc, w, h in zip(bars, scores, weights, hits):
    ax.text(b.get_x()+b.get_width()/2, sc+0.6, f"{sc:.2f}", ha="center", va="bottom", fontsize=10.5, fontweight="bold")
    ax.text(b.get_x()+b.get_width()/2, 3, f"w={w:.2f}\n命中{h}", ha="center", va="bottom", fontsize=8.5, color="#FFFFFF")
ax.set_ylim(0, 106)
ax.set_ylabel("维度得分（0—100分，越高越好）", fontsize=11)
ax.set_xlabel("质量维度", fontsize=11)
ax.set_title("图1 按质量维度的得分对比（巡检基准日 2026-12-01）", fontsize=13.5, fontweight="bold", pad=12)
ax.legend(loc="upper right", framealpha=0.9, fontsize=9)
ax.grid(axis="y", ls=":", alpha=0.4)
ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
fig.text(0.01, 0.01,
         "图注：本图支持“总体质量良好但有效性、完整性为短板”的结论。口径：维度得分=100×(1−该维度去重命中行/订单总行数25997)，"
         "按维度权重加权。局限：命中行数为规则判定，未覆盖人工抽检未命中项。",
         fontsize=8.3, color="#444444", wrap=True)
fig.tight_layout(rect=[0, 0.06, 1, 1])
for p in (os.path.join(REPORT_FIG,"图1_按质量维度的得分对比.png"),
          os.path.join(OUT,"图1_按质量维度的得分对比.png")):
    fig.savefig(p, bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------------------ 图2
ts = S["table_stats"]
tables = [t["表名"] for t in ts]
recs = [t["记录数"] for t in ts]
probs = [t["问题数(去重/近似)"] for t in ts]
rate = [round(p/r*100,2) if r else 0 for p,r in zip(probs,recs)]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 6.2))
x = range(len(tables)); w = 0.34
b1 = ax1.bar([i-w/2 for i in x], recs, width=w, color="#2E5A88", edgecolor="#333", label="记录数")
b2 = ax1.bar([i+w/2 for i in x], probs, width=w, color="#D08A2E", edgecolor="#333", label="问题数(去重/近似)")
ax1.set_xticks(list(x)); ax1.set_xticklabels(tables)
ax1.set_ylabel("记录数 / 问题数（行）")
ax1.set_title("记录数与问题数（数量对比）", fontsize=11.5)
for bars_ in (b1,b2):
    for b in bars_:
        ax1.text(b.get_x()+b.get_width()/2, b.get_height(), f"{int(b.get_height()):,}", ha="center", va="bottom", fontsize=8.5)
ax1.legend(fontsize=9); ax1.grid(axis="y", ls=":", alpha=0.4)
ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False)

bars3 = ax2.bar(tables, rate, color=["#2E5A88","#1F7A7A","#5B4B8A"], edgecolor="#333", width=0.56)
for b, r in zip(bars3, rate):
    ax2.text(b.get_x()+b.get_width()/2, r+0.15, f"{r:.2f}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
ax2.set_ylabel("问题行占比（%）")
ax2.set_title("问题行占比（问题数/记录数）", fontsize=11.5)
ax2.set_ylim(0, max(rate)*1.18+1)
ax2.grid(axis="y", ls=":", alpha=0.4)
ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False)

fig.suptitle("图2 按表的记录数与问题数对比（巡检基准日 2026-12-01）", fontsize=13.5, fontweight="bold", y=0.98)
fig.text(0.01, 0.01,
         "图注：本图支持“问题集中在订单表”的结论。口径：orders问题数=命中任一v1规则的去重行；customers=phone/email/city缺失行计数之和（未去重）；products按规则无误命中。"
         "局限：不同表检查规则集不同，占比仅作相对参考，不可直接横向排名质量高低。",
         fontsize=8.3, color="#444444", wrap=True)
fig.tight_layout(rect=[0, 0.07, 1, 0.94])
for p in (os.path.join(REPORT_FIG,"图2_按表的记录数与问题数对比.png"),
          os.path.join(OUT,"图2_按表的记录数与问题数对比.png")):
    fig.savefig(p, bbox_inches="tight")
plt.close(fig)

print("图表生成完成：")
for p in ["图1_按质量维度的得分对比.png","图2_按表的记录数与问题数对比.png"]:
    fp2 = os.path.join(REPORT_FIG,p)
    print(" ", fp2, os.path.getsize(fp2), "bytes")
