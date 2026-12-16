# -*- coding: utf-8 -*-
"""生成带姓名/学号个性化标识的代码截图（PNG）"""
import os
from PIL import Image, ImageDraw, ImageFont
HERE=os.path.dirname(os.path.abspath(__file__))
ROOT=os.path.abspath(os.path.join(HERE,"..",".."))
OUT=os.path.join(ROOT,"04_报告","代码截图")
os.makedirs(OUT,exist_ok=True)

font_paths=[r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttc"]
fp=next((p for p in font_paths if os.path.exists(p)),None)
mono=ImageFont.truetype(fp,15) if fp else ImageFont.load_default()
small=ImageFont.truetype(r"C:\Windows\Fonts\simhei.ttf",14) if os.path.exists(r"C:\Windows\Fonts\simhei.ttf") else mono

def shot(title, code, filename):
    lines=code.strip("\n").split("\n")
    W=1000; pad=22; lh=23; top=64
    H=top+len(lines)*lh+30
    img=Image.new("RGB",(W,H),(30,34,40)); d=ImageDraw.Draw(img)
    # 标题栏
    d.rectangle([0,0,W,top-8],fill=(46,90,136))
    d.text((pad,14),title,font=small,fill=(255,255,255))
    # 行号与代码
    y=top
    for i,ln in enumerate(lines,1):
        d.text((pad,y),f"{i:>3}",font=mono,fill=(110,125,140))
        col=(200,220,190) if ln.strip().startswith("#") else ((120,190,220) if any(k in ln for k in ["def ","import ","print("]) else (225,230,235))
        d.text((pad+42,y),ln,font=mono,fill=col)
        y+=lh
    p=os.path.join(OUT,filename)
    img.save(p)
    print("截图:",p)

shot("读取环境准备与中文配置 · 祁舒颖 202364103", r'''
# 姓名：祁舒颖  学号：202364103  随机种子：20261015
import pandas as pd, numpy as np
orders = pd.read_csv("orders.csv", dtype=str, keep_default_na=False)
products = pd.read_csv("products.csv", dtype=str, keep_default_na=False)
customers = pd.read_csv("customers.csv", dtype=str, keep_default_na=False)
print(orders.shape, products.shape, customers.shape)  # (25997,14) (400,8) (2500,9)
''', "截图1_读取环境.py.png")

shot("40行人工基准抽样 · 祁舒颖 202364103", r'''
# 姓名：祁舒颖  学号：202364103
sample = orders.sample(n=40, random_state=20261015).sort_index()
for i, (_, r) in enumerate(sample.iterrows(), 1):
    probs, ev = judge(r)   # 空值/重复/孤儿外键/格式/金额/时间 六类判定
    ledger.append({"样本序号": i, "源行号": r["源行号"], **probs})
# 重复与时间倒挂样本未命中时，全表另定位实例计入台账
''', "截图2_人工抽样.py.png")

shot("质量规则实现示例 · 祁舒颖 202364103", r'''
# 姓名：祁舒颖  学号：202364103
# R08 金额勾稽一致性（命中 395 行）
o["_expect"] = o["_qty"] * o["_up"] * (1 - o["_dr"])
o["_amt_diff"] = (o["_pay"] - o["_expect"]).abs()
r08 = o.loc[o["_amt_diff"] > 0.01]
# R04 渠道有效性（v1 命中 1587 行，v2 映射后 0 行）
r04 = o.loc[~o["channel"].isin({"线上","线下","小程序","电商"})]
''', "截图3_质量规则.py.png")

shot("质量分与权重敏感性 · 祁舒颖 202364103", r'''
# 姓名：祁舒颖  学号：202364103
DIM_W = {"完整性":0.15,"唯一性":0.20,"有效性":0.15,
         "一致性":0.20,"参照完整性":0.20,"及时性":0.10}
dim_score = {d: 100*(1 - hits[d]/len(o)) for d in DIM_W}
total = sum(DIM_W[d]*dim_score[d] for d in DIM_W)   # 95.40
# 单一维度权重 ±10 个百分点，其余按比例反向分摊
''', "截图4_质量分.py.png")

shot("v2变更响应规则 · 祁舒颖 202364103", r'''
# 姓名：祁舒颖  学号：202364103  变更单 CR-A-01
ref["订单行键"] = ref["order_id"] + "|" + ref["line_no"]
ref["_orphan"] = ~ref["订单行键"].isin(set(o["订单行键"]))  # R13 命中 15
ref["_over"] = (~ref["_orphan"]) & (ref["_refund"] > ref["_pay"])  # R14 命中 10
o["channel_v2"] = o["channel"].map(CHANNEL_MAP)  # 7种 -> 4种
''', "截图5_变更响应.py.png")
print("代码截图生成完成")
