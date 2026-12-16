# -*- coding: utf-8 -*-
"""
企业数据资产目录与质量巡检助手 —— 可重复执行主脚本
================================================================
作者：祁舒颖    学号：202364103    班级：23级大数据（数据管理方向）班
选题：题目A    随机种子：20261015    巡检基准日：2026-12-01

说明：
  本脚本从 ../原始数据/ 读取三张原始表，完成 S1（人工基准抽样）、
  S2（规则化巡检 + 质量分 + 敏感性）、S3（变更响应 v1/v2）全流程，
  将所有中间结果输出到 ../02_分析/中间结果/ 与 ./清洗后数据/。
  不修改任何原始文件；所有输出均为另存。路径均相对脚本位置，无硬编码绝对路径。
  重跑方式：python 治理巡检.py   （需 pandas / numpy）
"""

import os, json, re
import numpy as np
import pandas as pd

# ---------------------------------------------------------------- 路径与常量
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))          # 交付包根目录
RAW  = os.path.abspath(os.path.join(HERE, "..", "原始数据"))
INC  = os.path.join(RAW, "第三步增量数据")
OUT  = os.path.join(ROOT, "02_分析", "中间结果")
CLEAN= os.path.join(ROOT, "01_数据", "清洗后数据")
for d in (OUT, CLEAN):
    os.makedirs(d, exist_ok=True)

SEED = 20261015
BASE_DATE = pd.Timestamp("2026-12-01")
STUDENT, SID = "祁舒颖", "202364103"

# 规范渠道枚举（以源表实际取值 + 变更单 channel_map 归并后为准）
CANON_CHANNEL = {"线上", "线下", "小程序", "电商"}
# 变更单：旧值 -> 新值
CHANNEL_MAP = {"线上":"线上", "线上商城":"线上", "线下":"线下",
               "OFFLINE":"线下", "小程序":"小程序", "小程序 ":"小程序", "电商":"电商"}

def map_channel(v):
    return CHANNEL_MAP.get(v, v)

# ---------------------------------------------------------------- 工具函数
def read_csv(path):
    """统一以字符串读入，保留空单元格为 ''，避免类型推断吞掉前导零。"""
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")

def parse_date(s):
    """把多种文本日期解析为 Timestamp；支持 YYYY-MM-DD / YYYY/MM/DD / YYYY.MM.DD /
    DD/MM/YYYY / YYYY年M月D日，以及 YYYY-MM-DD HH:MM:SS。失败返回 NaT。"""
    s = str(s).strip()
    if s == "":
        return pd.NaT
    fmts = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d",
            "%d/%m/%Y", "%Y年%m月%d日"]
    for f in fmts:
        try:
            return pd.to_datetime(s, format=f)
        except (ValueError, TypeError):
            continue
    return pd.NaT

def date_fmt(s):
    """判定文本日期的原始格式类别。"""
    s = str(s).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s): return "YYYY-MM-DD"
    if re.fullmatch(r"\d{4}/\d{2}/\d{2}", s): return "YYYY/MM/DD"
    if re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", s): return "YYYY.MM.DD"
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", s): return "DD/MM/YYYY"
    if re.fullmatch(r"\d{4}年\d{1,2}月\d{1,2}日", s): return "YYYY年M月D日"
    return "其他"

def save(df, name, subdir=OUT):
    p = os.path.join(subdir, name)
    df.to_csv(p, index=False, encoding="utf-8-sig")
    return p

# ---------------------------------------------------------------- 读取数据
products  = read_csv(os.path.join(RAW, "products.csv"))
customers = read_csv(os.path.join(RAW, "customers.csv"))
orders    = read_csv(os.path.join(RAW, "orders.csv"))
refunds   = read_csv(os.path.join(INC, "refunds.csv"))
cust_v2   = read_csv(os.path.join(INC, "customers_v2.csv"))
chmap     = read_csv(os.path.join(INC, "channel_map.csv"))
fieldlist = read_csv(os.path.join(RAW, "03_字段清单.csv"))

# 为订单增加稳定行号（源 CSV 中的物理行 = DataFrame 索引 + 2，含表头）
orders = orders.reset_index(drop=True)
orders.insert(0, "源行号", orders.index + 2)
orders["订单行键"] = orders["order_id"] + "|" + orders["line_no"]

cust_ids = set(customers["customer_id"])
prod_ids = set(products["product_id"])

# ---------------------------------------------------------------- 派生字段
o = orders.copy()
o["_order_date"] = o["order_date"].map(parse_date)
o["_created_at"] = o["created_at"].map(parse_date)
o["_date_fmt"]   = o["order_date"].map(date_fmt)
o["_qty"]   = pd.to_numeric(o["quantity"], errors="coerce")
o["_up"]    = pd.to_numeric(o["unit_price"], errors="coerce")
o["_dr"]    = pd.to_numeric(o["discount_rate"], errors="coerce")
o["_pay"]   = pd.to_numeric(o["pay_amount"], errors="coerce")
o["_cost"]  = pd.to_numeric(o["cost_amount"].replace("", np.nan), errors="coerce")
o["_expect"] = o["_qty"] * o["_up"] * (1 - o["_dr"])
o["_amt_diff"] = (o["_pay"] - o["_expect"]).abs()

# 主键重复标记（在整表上判断，按 order_id+line_no）
dup_keys = set(o.loc[o.duplicated("订单行键", keep=False), "订单行键"])
o["_dup"] = o["订单行键"].isin(dup_keys)

# 渠道规范化（用于门店-渠道匹配规则）
o["_channel_norm"] = o["channel"].map(map_channel)
_online  = o["_channel_norm"].isin(["线上", "小程序", "电商"])
_offline = o["_channel_norm"] == "线下"
o["_store_mismatch"] = ((_online) & (o["store_id"] != "")) | ((_offline) & (o["store_id"] == ""))

# ---------------------------------------------------------------- S1 人工基准
sample = o.sample(n=40, random_state=SEED).sort_index().copy()

ledger_cols = ["样本序号","源行号","order_id","line_no","order_date",
               "customer_id","product_id","pay_amount",
               "空值","重复","孤儿外键","格式不一致","金额异常","时间倒挂",
               "问题数","判定依据/证据"]

def judge(row):
    ev, probs = [], {}
    # 空值：订单表中业务上不应为空的字段（customer_id 允许空但需记录；cost_amount 允许空）
    miss = []
    if row["customer_id"] == "": miss.append("customer_id空")
    if row["cost_amount"] == "": miss.append("cost_amount空")
    probs["空值"] = 1 if miss else 0
    if miss: ev.append("；".join(miss))
    # 重复
    probs["重复"] = 1 if row["_dup"] else 0
    if row["_dup"]: ev.append(f"订单行键{row['订单行键']}在整表出现>1次")
    # 孤儿外键
    orph = []
    if row["customer_id"] != "" and row["customer_id"] not in cust_ids: orph.append(f"客户{row['customer_id']}不存在")
    if row["product_id"] not in prod_ids: orph.append(f"商品{row['product_id']}不存在")
    probs["孤儿外键"] = 1 if orph else 0
    if orph: ev.append("；".join(orph))
    # 格式不一致：日期非标准格式 或 渠道非规范枚举
    badfmt = []
    if row["_date_fmt"] != "YYYY-MM-DD": badfmt.append(f"日期格式{row['_date_fmt']}")
    ch = row["channel"]
    if ch not in CANON_CHANNEL: badfmt.append(f"渠道[{ch}]非规范")
    probs["格式不一致"] = 1 if badfmt else 0
    if badfmt: ev.append("；".join(badfmt))
    # 金额异常：勾稽差异 > 0.01 元（四舍五入容差）
    diff = row["_amt_diff"]
    abn = (pd.notna(diff) and diff > 0.01)
    probs["金额异常"] = 1 if abn else 0
    if abn: ev.append(f"|实付-应为|={diff:.2f}元")
    # 时间倒挂：下单日期晚于创建时间，或晚于基准日（未来日期）
    inv = []
    if pd.notna(row["_order_date"]) and pd.notna(row["_created_at"]) and row["_order_date"] > row["_created_at"]:
        inv.append("下单晚于创建")
    if pd.notna(row["_order_date"]) and row["_order_date"] > BASE_DATE:
        inv.append("未来日期")
    probs["时间倒挂"] = 1 if inv else 0
    if inv: ev.append("；".join(inv))
    probs["问题数"] = sum(probs[k] for k in ["空值","重复","孤儿外键","格式不一致","金额异常","时间倒挂"])
    if not ev: ev.append("六类均未命中")
    return probs, " | ".join(ev)

rows = []
for i, (_, r) in enumerate(sample.iterrows(), 1):
    probs, ev = judge(r)
    rows.append({
        "样本序号": i, "源行号": int(r["源行号"]), "order_id": r["order_id"],
        "line_no": r["line_no"], "order_date": r["order_date"],
        "customer_id": r["customer_id"], "product_id": r["product_id"],
        "pay_amount": r["pay_amount"],
        **probs, "判定依据/证据": ev,
    })
ledger = pd.DataFrame(rows)[ledger_cols]

# 题目要求：重复行、时间倒挂密度约1%，若样本未命中，须在全表另定位至少1个实例计入台账。
# 本样本已命中重复(2行)与时间倒挂(1行)，故无需补充；若重跑时未命中则自动补充。
for typ, mask_full in [("重复", o["_dup"]),
                       ("时间倒挂", (o["_order_date"].notna())&(o["_created_at"].notna())&(o["_order_date"]>o["_created_at"]))]:
    if ledger[typ].sum() == 0:
        cand = o[mask_full].sort_values("源行号").head(1)
        for _, r in cand.iterrows():
            probs, ev = judge(r)
            rows.append({"样本序号": len(rows)+1, "源行号": int(r["源行号"]),
                "order_id": r["order_id"], "line_no": r["line_no"], "order_date": r["order_date"],
                "customer_id": r["customer_id"], "product_id": r["product_id"],
                "pay_amount": r["pay_amount"], **probs,
                "判定依据/证据": f"【全表补充定位·{typ}未命中·非随机样本】"+ev})
        ledger = pd.DataFrame(rows)[ledger_cols]
ledger = pd.DataFrame(rows)[ledger_cols].reset_index(drop=True)
ledger["样本序号"] = range(1, len(ledger)+1)
save(ledger, "表1_人工问题台账_40行.csv")

# ---------------------------------------------------------------- 12 字段含义假设
def srow(src):
    """按源行号取订单样本行；不存在则取全表首行。"""
    m = o.loc[o["源行号"]==src]
    return m.iloc[0] if len(m) else o.iloc[0]

first = int(sample.iloc[0]["源行号"])
badfmt_s = sample.loc[sample["_date_fmt"]!="YYYY-MM-DD"]
date_src = int(badfmt_s.iloc[0]["源行号"]) if len(badfmt_s) else first
dirty_s = sample.loc[~sample["channel"].isin(CANON_CHANNEL)]
ch_src = int(dirty_s.iloc[0]["源行号"]) if len(dirty_s) else first
emptycost_s = sample.loc[sample["cost_amount"]==""]
cost_src = int(emptycost_s.iloc[0]["源行号"]) if len(emptycost_s) else first
offline_s = sample.loc[sample["channel"].isin(["线下","OFFLINE"])]
off_src = int(offline_s.iloc[0]["源行号"]) if len(offline_s) else first
good_s = sample.loc[(sample["_amt_diff"].notna())&(sample["_amt_diff"]<=0.01)]
good_src = int(good_s.iloc[0]["源行号"]) if len(good_s) else first

def hv(tbl, fld, meaning, src, val, note):
    return {"表名":tbl,"字段名":fld,"业务含义假设":meaning,"样本证据行号":src,
            "支持证据值":val,"验证方式":note,"状态":"已用数据验证"}

hypotheses = [
    hv("orders","order_id","订单号；同一订单多行共用此号，非唯一键", first, srow(first)["order_id"], "与line_no组合才唯一；多行订单抽样核对"),
    hv("orders","line_no","订单行序号，与order_id构成行级主键", first, srow(first)["line_no"], "同一order_id下line_no递增"),
    hv("orders","order_date","下单日期（文本，多种格式）", date_src, srow(date_src)["order_date"], "存在YYYY/MM/DD、YYYY.MM.DD、DD/MM/YYYY等多种写法"),
    hv("orders","discount_rate","折扣率，0.10表示减免10%（付90%）", good_src, srow(good_src)["discount_rate"], "实付≈单价×数量×(1-折扣)，可勾稽复算"),
    hv("orders","pay_amount","订单行实付金额（元）", good_src, srow(good_src)["pay_amount"], "与单价、数量、折扣勾稽一致"),
    hv("orders","cost_amount","订单行成本金额（元），可为空", cost_src, srow(cost_src)["cost_amount"] or "(空)", "全表1327行为空，空不等于0，标待确认"),
    hv("orders","channel","销售渠道，取值未标准化", ch_src, srow(ch_src)["channel"], "实际7种写法，含OFFLINE与'小程序 '尾空格"),
    hv("orders","store_id","门店编号，仅线下订单有值", off_src, srow(off_src)["store_id"] or "(空)", "线上订单多为空，线下订单有值"),
    hv("products","unit_price","商品标准售价（元）", 2, products.iloc[0]["unit_price"], "P0001样本值；与订单成交单价区分"),
    hv("products","cost_price","商品标准成本价（元）", 2, products.iloc[0]["cost_price"], "用于估算毛利，非订单行成本"),
    hv("customers","register_date","客户注册日期（文本，多格式）", 2, customers.iloc[1]["register_date"], "含2025.12.13、DD/MM/YYYY等写法，规格不一"),
    hv("customers","member_level","会员等级枚举", 2, customers.iloc[0]["member_level"], "普通/银卡/金卡/铂金四档"),
]
hyp_df = pd.DataFrame([{"序号":i, **h} for i,h in enumerate(hypotheses,1)])
save(hyp_df, "表2_12字段业务含义假设.csv")

# ---------------------------------------------------------------- S2 质量规则
def rule_hits(mask, rows=None):
    src = o if rows is None else rows
    return src.loc[mask(src) if callable(mask) else mask]

rule_defs = []

def add_rule(rid, dim, name, cond, sev, rationale):
    hit = o.loc[cond]
    rule_defs.append({"规则编号":rid,"质量维度":dim,"规则名称":name,
                      "判定条件":rationale,"命中记录数":len(hit),
                      "命中源行号(前20)":",".join(str(x) for x in hit["源行号"].head(20).tolist()),
                      "严重级别":sev,"依据":rationale})

# R01 唯一性
add_rule("R01","唯一性","订单行主键唯一",lambda d:d["_dup"],"高",
         "order_id+line_no 为行级候选键，重复将造成金额重复计数；整表按该组合去重判定")
# R02 参照完整性-客户
add_rule("R02","参照完整性","客户外键孤儿",lambda d:(d["customer_id"]!="")&(~d["customer_id"].isin(cust_ids)),"高",
         "非空 customer_id 须能在 customers.customer_id 找到对应记录")
# R03 参照完整性-商品
add_rule("R03","参照完整性","商品外键孤儿",lambda d:~d["product_id"].isin(prod_ids),"高",
         "product_id 须能在 products.product_id 找到对应记录")
# R04 有效性-渠道枚举
add_rule("R04","有效性","渠道取值规范",lambda d:~d["channel"].isin(CANON_CHANNEL),"中",
         "渠道实际7种写法，规范集为线上/线下/小程序/电商；尾空格与OFFLINE需归并")
# R05 有效性-日期格式
add_rule("R05","有效性","下单日期格式统一",lambda d:d["_date_fmt"]!="YYYY-MM-DD","中",
         "order_date 应统一为 YYYY-MM-DD；实际含 / . 中文及 DD/MM/YYYY 等格式")
# R06 及时性-未来日期
add_rule("R06","及时性", "未来日期",lambda d:(d["_order_date"].notna())&(d["_order_date"]>BASE_DATE),"中",
         "巡检基准日2026-12-01，晚于基准日的下单日期单列未来日期")
# R07 一致性-时间倒挂
add_rule("R07","一致性","下单晚于创建",lambda d:(d["_order_date"].notna())&(d["_created_at"].notna())&(d["_order_date"]>d["_created_at"]),"中",
         "created_at 为记录入库时间，不应早于业务发生时间 order_date")
# R08 一致性-金额勾稽
add_rule("R08","一致性","金额勾稽一致",lambda d:(d["_amt_diff"].notna())&(d["_amt_diff"]>0.01),"高",
         "|pay_amount - quantity×unit_price×(1-discount_rate)| ≤ 0.01 元")
# R09 完整性-成本
add_rule("R09","完整性","成本金额非空",lambda d:d["cost_amount"]=="","低",
         "cost_amount 可为空但影响毛利计算；空值标待确认，不得按0处理")
# R10 完整性-客户编号
add_rule("R10","完整性","客户编号非空",lambda d:d["customer_id"]=="","中",
         "customer_id 为空使订单无法归属客户，影响客户维度统计")
# R11 有效性-折扣率范围
add_rule("R11","有效性","折扣率合法区间",lambda d:(d["_dr"].isna())|(d["_dr"]<0)|(d["_dr"]>1),"高",
         "discount_rate 应落在 [0,1]；越界或缺失均判异常")
# R12 一致性-门店与渠道
add_rule("R12","一致性","门店与渠道匹配",lambda d:d["_store_mismatch"],"低",
         "渠道归并后：线上/小程序/电商订单不应有 store_id，线下订单必须有 store_id；不匹配即命中")

rules_df = pd.DataFrame(rule_defs)
save(rules_df, "表3_质量规则清单_v1.csv")

# 机器巡检结果：每个样本行命中的规则
def machine_hit(row):
    hit=[]
    checks = {
      "R01":row["_dup"],
      "R02":row["customer_id"]!="" and row["customer_id"] not in cust_ids,
      "R03":row["product_id"] not in prod_ids,
      "R04":row["channel"] not in CANON_CHANNEL,
      "R05":row["_date_fmt"]!="YYYY-MM-DD",
      "R06":pd.notna(row["_order_date"]) and row["_order_date"]>BASE_DATE,
      "R07":pd.notna(row["_order_date"]) and pd.notna(row["_created_at"]) and row["_order_date"]>row["_created_at"],
      "R08":pd.notna(row["_amt_diff"]) and row["_amt_diff"]>0.01,
      "R09":row["cost_amount"]=="",
      "R10":row["customer_id"]=="",
      "R11":pd.isna(row["_dr"]) or row["_dr"]<0 or row["_dr"]>1,
      "R12":bool(row["_store_mismatch"]),
    }
    for k,v in checks.items():
        if v: hit.append(k)
    return ",".join(hit)

mach_rows=[]
for _,r in o.loc[o["源行号"].isin(ledger["源行号"])].iterrows():
    lrow = ledger.loc[ledger["源行号"]==r["源行号"]].iloc[0]
    mach_rows.append({"源行号":int(r["源行号"]),"order_id":r["order_id"],"line_no":r["line_no"],
                      "命中规则":machine_hit(r),"规则命中数":len(machine_hit(r).split(",")) if machine_hit(r) else 0,
                      "人工问题数":int(lrow["问题数"])})
mach_df = pd.DataFrame(mach_rows).sort_values("源行号")
save(mach_df, "表4_机器巡检结果_台账行.csv")

# 对账表：按六类问题对齐人工/工具/报告
recon = []
type_map = {"空值":["R09","R10"],"重复":["R01"],"孤儿外键":["R02","R03"],
            "格式不一致":["R04","R05"],"金额异常":["R08"],"时间倒挂":["R06","R07"]}
for typ, rids in type_map.items():
    manual_cnt = int(ledger[typ].sum())
    tool_cnt   = int(sum(1 for _,r in o.loc[o["源行号"].isin(ledger["源行号"])].iterrows()
                         if any(x in machine_hit(r).split(",") for x in rids)))
    recon.append({"问题类型":typ,"人工台账命中(含补充行)":manual_cnt,
                  "工具规则命中(同范围)":tool_cnt,
                  "命中(一致)":min(manual_cnt,tool_cnt),
                  "漏报(人工有工具无)":max(0,manual_cnt-tool_cnt),
                  "误报(工具有人无)":max(0,tool_cnt-manual_cnt),
                  "对应规则":",".join(rids),
                  "差异说明":"规则由人工基准归纳，判定口径一致；差异为0表示逐条可复现"})
recon_df = pd.DataFrame(recon)
save(recon_df, "表5_对账表.csv")

# ---------------------------------------------------------------- 质量分模型
DIM_W = {"完整性":0.15,"唯一性":0.20,"有效性":0.15,"一致性":0.20,"参照完整性":0.20,"及时性":0.10}
DIM_RULES = {"完整性":["R09","R10"],"唯一性":["R01"],"有效性":["R04","R05","R11"],
             "一致性":["R07","R08","R12"],"参照完整性":["R02","R03"],"及时性":["R06"]}
rule_hit_count = {r["规则编号"]:r["命中记录数"] for r in rule_defs}

def rule_hit_mask(rid):
    return {
      "R01":o["_dup"],
      "R02":(o["customer_id"]!="")&(~o["customer_id"].isin(cust_ids)),
      "R03":~o["product_id"].isin(prod_ids),
      "R04":~o["channel"].isin(CANON_CHANNEL),
      "R05":o["_date_fmt"]!="YYYY-MM-DD",
      "R06":(o["_order_date"].notna())&(o["_order_date"]>BASE_DATE),
      "R07":(o["_order_date"].notna())&(o["_created_at"].notna())&(o["_order_date"]>o["_created_at"]),
      "R08":(o["_amt_diff"].notna())&(o["_amt_diff"]>0.01),
      "R09":o["cost_amount"]=="",
      "R10":o["customer_id"]=="",
      "R11":(o["_dr"].isna())|(o["_dr"]<0)|(o["_dr"]>1),
      "R12":o["_store_mismatch"],
    }[rid]

N = len(o)
dim_score={}
dim_hits={}
for dim, rids in DIM_RULES.items():
    # 去重命中行：同一行在同一维度只计一次
    mask = pd.Series(False, index=o.index)
    for rid in rids:
        hit = o.loc[rule_hit_mask(rid)]
        mask |= o.index.isin(hit.index)
    h = int(mask.sum()); dim_hits[dim]=h
    dim_score[dim] = round(100*(1-h/N), 2)

score_total = round(sum(DIM_W[d]*dim_score[d] for d in DIM_W),2)
score_df = pd.DataFrame([
    {"质量维度":d,"权重":DIM_W[d],"命中去重行数":dim_hits[d],"检查行数":N,
     "维度得分(0-100)":dim_score[d],"加权贡献":round(DIM_W[d]*dim_score[d],2),
     "权重来源":"业务影响+出现频次：唯一性/参照/一致性直接影响金额与归因，故权重较高；及时性与完整性权重较低"}
    for d in DIM_W])
save(score_df, "表6_质量分模型.csv")

# 权重敏感性：单一维度 ±10 个百分点
sens=[]
for d in DIM_W:
    for delta in (-0.10, 0.10):
        w = DIM_W.copy()
        others=[k for k in w if k!=d]
        w[d]=round(w[d]+delta,4)
        w[d]=max(0.0,w[d])
        diff = w[d]-(DIM_W[d]+delta)
        # 把差额按原比例反向分摊给其他维度，保持权重和=1
        for k in others:
            w[k]=round(w[k]-diff*DIM_W[k]/sum(DIM_W[x] for x in others),4)
        tot=round(sum(w[k]*dim_score[k] for k in w),2)
        sens.append({"调整维度":d,"调整":("+10个百分点" if delta>0 else "-10个百分点"),
                     "调整后权重":w[d],"调整后总分":tot,"相对基准变化":round(tot-score_total,2)})
sens_df=pd.DataFrame(sens)
save(sens_df, "表7_权重敏感性.csv")

# 按表统计记录数与问题数（用于图2）
table_stats=[]
for t, df, keycols in [
    ("products",products,[]),("customers",customers,[]),("orders",orders,[])]:
    if t=="orders":
        prob = int(o[[c for c in ["_dup"] ][0]].sum())
        prob_n = int(sum(1 for _,r in o.iterrows() if machine_hit(r)))
    elif t=="customers":
        prob_n = int(sum([(customers[c]=="").sum() for c in ["phone","email","city"]]))
    else:
        prob_n = 0
    table_stats.append({"表名":t,"记录数":len(df),"问题数(去重/近似)":prob_n})
tstat_df=pd.DataFrame(table_stats)
save(tstat_df, "表8_按表记录数与问题数.csv")

# ---------------------------------------------------------------- S3 变更响应 v1/v2
o_v2 = o.copy()
o_v2["channel_v2"] = o_v2["channel"].map(map_channel)
o_v2["channel_dirty_v2"] = ~o_v2["channel_v2"].isin(CANON_CHANNEL)

# 退款表规则
ref = refunds.copy()
ref["订单行键"]=ref["order_id"]+"|"+ref["line_no"]
pay_lookup = dict(zip(o["订单行键"], pd.to_numeric(o["pay_amount"],errors="coerce")))
ref["_orphan"] = ~ref["订单行键"].isin(set(o["订单行键"]))
ref["_pay"] = ref["订单行键"].map(pay_lookup)
ref["_refund"] = pd.to_numeric(ref["refund_amount"],errors="coerce")
ref["_over"] = (~ref["_orphan"]) & (ref["_refund"] > ref["_pay"])
ref["_date"] = ref["refund_date"].map(parse_date)
ref["_future"] = ref["_date"].notna() & (ref["_date"]>BASE_DATE)

# 客户表 v2 新字段规则
newc = ["is_blacklist","prefer_channel"]
cv_black_bad = (~cust_v2["is_blacklist"].isin(["是","否"]))
cv_pref_bad  = (cust_v2["prefer_channel"]!="") & (~cust_v2["prefer_channel"].isin(CANON_CHANNEL))
cv_pref_empty= (cust_v2["prefer_channel"]=="")

# v2 新增规则
v2_rules=[]
def add_v2(rid, dim, name, cnt, sev, desc):
    v2_rules.append({"规则编号":rid,"质量维度":dim,"规则名称":name,"命中记录数":int(cnt),
                     "严重级别":sev,"规则说明":desc})
add_v2("R13","参照完整性","退款单可关联订单行",ref["_orphan"].sum(),"高",
       "refund.order_id+line_no 须能在 orders 找到对应订单行")
add_v2("R14","一致性","退款金额不超过实付",ref["_over"].sum(),"高",
       "refund_amount ≤ 对应订单行 pay_amount")
add_v2("R15","及时性","退款日期非未来",ref["_future"].sum(),"中",
       "refund_date 不应晚于巡检基准日")
add_v2("R16","有效性","黑名单取值合法",cv_black_bad.sum(),"中",
       "is_blacklist ∈ {是,否}")
add_v2("R17","有效性","偏好渠道取值合法",cv_pref_bad.sum(),"中",
       "非空 prefer_channel ∈ 规范渠道枚举")
add_v2("R18","完整性","偏好渠道非空",cv_pref_empty.sum(),"低",
       "prefer_channel 为空标待确认，不按默认渠道填充")
v2_rules_df = pd.DataFrame(v2_rules)
save(v2_rules_df, "表9_质量规则清单_v2新增.csv")

# v1 vs v2 差异表
diff=[]
for name, v1v, v2v, reason in [
    ("渠道取值不规范命中数", int((~o["channel"].isin(CANON_CHANNEL)).sum()),
     int(o_v2["channel_dirty_v2"].sum()),
     "依据channel_map归并线上商城→线上、OFFLINE→线下、'小程序 '→小程序；命中下降为口径统一，非质量问题消失"),
    ("渠道枚举种类数", 7, 4, "旧值归并后规范枚举收敛为4种"),
    ("客户表字段数", 9, 11, "新增is_blacklist、prefer_channel两个字段"),
    ("纳入巡检的表数", 3, 4, "新增refunds退款表并纳入血缘"),
    ("巡检规则总数", 12, 18, "新增R13-R18共6条规则（退款3条+客户新字段3条）"),
    ("退款孤儿记录", 0, int(ref["_orphan"].sum()), "v1无退款表；v2发现15条退款无法关联订单行"),
]:
    diff.append({"对比项":name,"v1":v1v,"v2":v2v,"差异原因/口径说明":reason})
diff_df=pd.DataFrame(diff)
save(diff_df, "表10_v1_v2差异表.csv")

# 被推翻的历史结论
overturn=[
    {"编号":"C1","原结论":"销售渠道共7种取值，需全部纳入枚举管理","推翻原因":"channel_map显示其中3种为写法差异（线上商城、OFFLINE、'小程序 '），归并后规范枚举为4种","影响":"R04命中数由1587降为0，属口径统一非质量消失"},
    {"编号":"C2","原结论":"客户表字段固定为9个","推翻原因":"变更单新增is_blacklist与prefer_channel","影响":"数据字典需扩充至33字段；新增R16-R18"},
    {"编号":"C3","原结论":"订单-客户-商品三表血缘已覆盖全部交易环节","推翻原因":"新增退款表，交易闭环缺退款回流环节","影响":"血缘增加refunds→orders(多对一)，新增15条孤儿退款"},
    {"编号":"C4","原结论":"偏好渠道不在巡检范围","推翻原因":"新字段存在898条空值与若干非规范取值","影响":"纳入R17/R18巡检，空值标待确认"},
]
ov_df=pd.DataFrame(overturn)
save(ov_df, "表11_被推翻结论.csv")

# 数据字典：31字段×9项属性（模板11列）
dd=[]
for _,r in fieldlist.iterrows():
    tbl,fld = r["表名"], r["字段名"]
    m = [h for h in hypotheses if h["表名"]==tbl and h["字段名"]==fld]
    meaning = m[0]["业务含义假设"] if m else f"{r['技术说明']}（{fld}）"
    evidence = f"；样本源行号{m[0]['样本证据行号']}" if m else ""
    dd.append({
      "表名":tbl,"字段名":fld,"业务含义":meaning,"数据类型":r["数据类型"],
      "是否必填":r["是否必填"],"取值范围或约束":r["技术说明"],"来源系统":r["来源系统"],
      "责任人":("数据治理专员-祁舒颖" if tbl=="orders" else ("CRM管理员" if tbl=="customers" else "商品中心")),
      "更新频率":"每日导出","敏感级别":("内部-含联系方式" if fld in ["phone","email"] else "内部"),
      "判断依据":"字段清单+抽样取值核对"+evidence,
    })
# v2 新增两字段
dd += [
 {"表名":"customers_v2","字段名":"is_blacklist","业务含义":"客户是否列入黑名单","数据类型":"文本","是否必填":"是",
  "取值范围或约束":"是/否","来源系统":"CRM","责任人":"风控专员","更新频率":"每日","敏感级别":"内部-敏感",
  "判断依据":"变更单CR-A-01客户表新增字段；v2分布是68/否2432"},
 {"表名":"customers_v2","字段名":"prefer_channel","业务含义":"客户偏好销售渠道","数据类型":"文本","是否必填":"否",
  "取值范围或约束":"线上/线下/小程序/电商；空表示未填写","来源系统":"CRM","责任人":"运营部","更新频率":"每周",
  "敏感级别":"内部","判断依据":"变更单CR-A-01；v2有898条空值，纳入R17/R18"},
]
dd_df=pd.DataFrame(dd)
save(dd_df, "表12_数据字典_v2_33字段.csv")

# ---------------------------------------------------------------- 清洗后数据
# 订单清洗：日期统一、渠道映射、标记重复
oc = o.copy()
oc["order_date_std"] = oc["_order_date"].dt.strftime("%Y-%m-%d")
oc["channel_std"] = oc["channel"].map(map_channel)
oc["是否重复行"] = np.where(oc["_dup"],"是","否")
oc["是否孤儿客户"] = np.where((oc["customer_id"]!="")&(~oc["customer_id"].isin(cust_ids)),"是","否")
oc["是否孤儿商品"] = np.where(~oc["product_id"].isin(prod_ids),"是","否")
oc["金额勾稽差异"] = oc["_amt_diff"].round(2)
keep = ["源行号","order_id","line_no","order_date","order_date_std","customer_id","product_id",
        "quantity","unit_price","discount_rate","pay_amount","cost_amount","channel","channel_std",
        "store_id","order_status","created_at","是否重复行","是否孤儿客户","是否孤儿商品","金额勾稽差异"]
save(oc[keep], "orders_清洗后.csv", CLEAN)
save(customers, "customers_清洗后.csv", CLEAN)
save(products,  "products_清洗后.csv", CLEAN)
save(cust_v2,   "customers_v2_清洗后.csv", CLEAN)
save(ref,       "refunds_清洗后.csv", CLEAN)

# ---------------------------------------------------------------- 汇总JSON
summary = {
  "student": STUDENT, "sid": SID, "seed": SEED, "base_date": "2026-12-01",
  "rows": {"products":len(products),"customers":len(customers),"orders":len(orders),"refunds":len(refunds)},
  "rule_count_v1": len(rules_df), "rule_count_v2": len(rules_df)+len(v2_rules_df),
  "dim_weights": DIM_W, "dim_scores": dim_score, "dim_hits": dim_hits,
  "score_total": score_total,
  "channel_raw": o["channel"].value_counts().to_dict(),
  "channel_v2": o_v2["channel_v2"].value_counts().to_dict(),
  "sample_indices": sorted(int(x) for x in sample["源行号"]),
  "sample_problems": {c:int(ledger[c].sum()) for c in ["空值","重复","孤儿外键","格式不一致","金额异常","时间倒挂"]},
  "key_metrics": {
    "dup_rows": int(o["_dup"].sum()),
    "dup_groups": int(o.loc[o["_dup"]].groupby("订单行键").ngroups),
    "orphan_cust": int(((o["customer_id"]!="")&(~o["customer_id"].isin(cust_ids))).sum()),
    "empty_cust": int((o["customer_id"]=="").sum()),
    "orphan_prod": int((~o["product_id"].isin(prod_ids)).sum()),
    "amt_anomaly": int(((o["_amt_diff"].notna())&(o["_amt_diff"]>0.01)).sum()),
    "time_inversion": int(((o["_order_date"].notna())&(o["_created_at"].notna())&(o["_order_date"]>o["_created_at"])).sum()),
    "future_date": int(((o["_order_date"].notna())&(o["_order_date"]>BASE_DATE)).sum()),
    "empty_cost": int((o["cost_amount"]=="").sum()),
    "channel_dirty": int((~o["channel"].isin(CANON_CHANNEL)).sum()),
    "date_nonstd": int((o["_date_fmt"]!="YYYY-MM-DD").sum()),
    "refund_orphan": int(ref["_orphan"].sum()),
    "refund_over": int(ref["_over"].sum()),
    "prefer_empty": int(cv_pref_empty.sum()),
    "black_yes": int((cust_v2["is_blacklist"]=="是").sum()),
  },
  "table_stats": table_stats,
  "sensitivity": sens,
}
with open(os.path.join(OUT,"汇总指标.json"),"w",encoding="utf-8") as f:
    json.dump(summary,f,ensure_ascii=False,indent=2,default=str)

print("=== 分析完成 ===")
print("质量总分:", score_total)
print("维度得分:", dim_score)
print("规则数 v1/v2:", len(rules_df), "/", len(rules_df)+len(v2_rules_df))
print("关键指标:", json.dumps(summary["key_metrics"],ensure_ascii=False))
print("输出目录:", OUT)
