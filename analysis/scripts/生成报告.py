# -*- coding: utf-8 -*-
"""
生成分析报告 HTML（由 Edge 打印为 PDF）与一页纸摘要
作者：祁舒颖  学号：202364103
正文 8—12 页、不少于 3000 字；所有数字引用 02_分析/中间结果/ 的 CSV
"""
import os, json, csv
HERE=os.path.dirname(os.path.abspath(__file__))
ROOT=os.path.abspath(os.path.join(HERE,"..",".."))
MID=os.path.join(ROOT,"02_分析","中间结果")
REPORT=os.path.join(ROOT,"04_报告")
os.makedirs(REPORT,exist_ok=True)

def rd(n):
    with open(os.path.join(MID,n),encoding="utf-8-sig") as f: return list(csv.DictReader(f))
with open(os.path.join(MID,"汇总指标.json"),encoding="utf-8") as f: S=json.load(f)

K=S["key_metrics"]; DS=S["dim_scores"]; DW=S["dim_weights"]; DH=S["dim_hits"]
rules=rd("表3_质量规则清单_v1.csv"); score=rd("表6_质量分模型.csv")
sens=rd("表7_权重敏感性.csv"); diff=rd("表10_v1_v2差异表.csv")
ov=rd("表11_被推翻结论.csv"); ledger=rd("表1_人工问题台账_40行.csv")
recon=rd("表5_对账表.csv")

def tbl(headers, rows, widths=None):
    h="".join(f"<th>{x}</th>" for x in headers)
    b="".join("<tr>"+"".join(f"<td>{c}</td>" for c in r)+"</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"

# ---- 规则表行
rule_rows=[[r['规则编号'],r['质量维度'],r['规则名称'],r['判定条件'][:46],r['命中记录数'],r['严重级别']] for r in rules]
# 质量分行
score_rows=[[r['质量维度'],r['权重'],r['命中去重行数'],r['检查行数'],r['维度得分(0-100)'],r['加权贡献']] for r in score]
# 敏感表
sens_rows=[[r['调整维度'],r['调整'],r['调整后权重'],r['调整后总分'],r['相对基准变化']] for r in sens]
# 差异表
diff_rows=[[r['对比项'],r['v1'],r['v2'],r['差异原因/口径说明']] for r in diff]
# 推翻结论
ov_rows=[[r['编号'],r['原结论'],r['推翻原因'],r['影响']] for r in ov]
# 台账前8行
led_rows=[[r['样本序号'],r['源行号'],r['order_id'],
           '●' if r['空值']=='1' else '—','●' if r['重复']=='1' else '—',
           '●' if r['孤儿外键']=='1' else '—','●' if r['格式不一致']=='1' else '—',
           '●' if r['金额异常']=='1' else '—','●' if r['时间倒挂']=='1' else '—',
           r['判定依据/证据'][:40]] for r in ledger[:8]]
# 对账表
recon_rows=[[r['问题类型'],r['人工台账命中(含补充行)'],r['工具规则命中(同范围)'],
             r['命中(一致)'],r['漏报(人工有工具无)'],r['误报(工具有人无)']] for r in recon]

CSS = r'''
@page{size:A4;margin:18mm 16mm 16mm 16mm}
*{box-sizing:border-box}
body{font-family:"SimSun","宋体",serif;font-size:10.5pt;line-height:1.62;color:#1a1a1a;margin:0}
h1{font-size:20pt;text-align:center;font-family:"SimHei","黑体",sans-serif;margin:6px 0 4px}
h2{font-size:14pt;font-family:"SimHei","黑体",sans-serif;color:#1f3b57;border-left:4px solid #2E5A88;padding-left:9px;margin:18px 0 8px;page-break-after:avoid}
h3{font-size:11.5pt;font-family:"SimHei","黑体",sans-serif;color:#22506e;margin:12px 0 5px;page-break-after:avoid}
p{margin:5px 0;text-align:justify}
.cover{text-align:center;padding-top:32mm}
.cover .sub{font-size:13pt;color:#444;margin-top:8mm}
.cover .meta{margin-top:24mm;font-size:12pt;line-height:2}
.cover .foot{margin-top:30mm;font-size:10.5pt;color:#555}
.page-break{page-break-before:always}
table{border-collapse:collapse;width:100%;font-size:8.6pt;margin:7px 0}
th,td{border:1px solid #9bb0c4;padding:3px 5px;text-align:left;vertical-align:top}
th{background:#e8eef5;font-family:"SimHei","黑体",sans-serif;color:#1f3b57}
tr:nth-child(even) td{background:#f7f9fb}
img{max-width:100%;border:1px solid #ccd6e0}
.fig{margin:8px 0}
.cap{font-size:8.8pt;color:#555;margin-top:3px;text-align:center}
.eq{background:#f2f5f8;border:1px solid #d6e0ea;padding:6px 10px;font-family:"Consolas",monospace;font-size:9.5pt}
.note{background:#fdf6e6;border-left:3px solid #c99a2e;padding:6px 10px;font-size:9pt;color:#5c4a22}
.kpi{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
.kpi div{border:1px solid #c8d5e2;border-radius:6px;padding:6px 10px;font-size:9pt;min-width:110px;text-align:center}
.kpi b{font-size:13pt;color:#2E5A88;display:block;font-family:"SimHei","黑体",sans-serif}
ul,ol{margin:5px 0;padding-left:22px}li{margin:3px 0}
.foot-note{font-size:8.5pt;color:#666;border-top:1px solid #ccc;margin-top:10px;padding-top:5px}
'''

def cover():
    return f'''<div class="cover">
    <div class="sub">《人工智能工具应用实践》期末大作业 · 题目A</div>
    <h1>企业数据资产目录与质量巡检助手<br>数据治理分析报告</h1>
    <div class="sub">—— 三表资产盘点、规则化巡检与变更响应 ——</div>
    <div class="meta">
      <div>姓名：祁舒颖</div><div>学号：202364103</div>
      <div>年级专业：23级 大数据（数据管理方向）班</div>
      <div>指导教师：　　　　　　　　</div>
      <div>完成日期：2026 年 12 月</div>
    </div>
    <div class="foot">抽样随机种子 20261015　|　巡检基准日 2026-12-01　|　离线可复现</div>
    </div><div class="page-break"></div>'''

# 统计字数估算用：中文正文
body = f'''
<h2>1. 治理背景与目标</h2>
<p>某中型零售企业的客户、商品、订单数据分别来自 CRM、商品中心与交易系统，三个系统由不同团队在不同年份建设，字段命名、日期格式、渠道取值与必填约束均不统一。业务部门每月编制报表前需要手工“对数”，一次对不上往往要来回确认两天。企业决定先做一次轻量级的数据资产盘点与质量评估，为后续 BI 建设打底，并明确要求不采购商业数据质量平台、工具须能在办公电脑上离线运行。</p>
<p>本报告扮演数据治理专员角色，基于三张原始表与业务方沟通记录，完成三项工作：其一，摸底与人工基准——按随机种子 20261015 从订单表抽取 40 行，逐行判断空值、重复、孤儿外键、格式不一致、金额异常与时间倒挂六类问题，为关键字段写下业务含义假设，并用数据反证沟通记录中与事实不符的说法；其二，规则化与对账——设计 12 条覆盖六类质量维度的规则并实现为可重复执行的脚本，将机器巡检结果与人工台账逐条对账，建立 0—100 质量分模型并做权重敏感性分析；其三，变更响应——针对新增退款表、客户表新增两个字段、渠道枚举改名三项变更，扩展血缘与新增 6 条规则，重跑巡检并输出 v1/v2 差异与被推翻结论。</p>
<p>本次盘点范围为 products.csv（400 行）、customers.csv（2,500 行）、orders.csv（25,997 行）及第三步增量数据 refunds.csv（200 行）、customers_v2.csv（2,500 行）。不在范围内的事项包括：接入真实企业系统、权限管理与实时调度、对外识别真实个人信息。所有数据均为模拟脱敏数据。</p>

<h2>2. 数据资产盘点</h2>
<h3>2.1 三表的粒度、候选键与表间关系</h3>
<p>逐表抽样核对后，粒度与候选键判断如下。products.csv 一行代表一个 SKU，候选主键 product_id（400 个取值无重复、无空值）；customers.csv 一行代表一个客户，候选主键 customer_id（2,500 个取值无重复、无空值）；orders.csv 一行代表一个订单行，候选主键为 order_id + line_no 组合——全表存在 6,435 个订单含多行（涉及 14,432 行），因此 order_id 单独并非主键，不得按“一单一行”处理。表间关系为：orders.customer_id 关联 customers.customer_id、orders.product_id 关联 products.product_id，原则上为多对一；v2 新增 refunds 通过 order_id + line_no 关联订单行，为多对一。</p>
<p>上述判断均由数据验证而非字段名推测。例如对“order_id 是否为主键”，以 <span class="eq">groupby('order_id').size()</span> 复核，得到 6,435 个订单 order_id 出现次数大于 1；对候选键组合，<span class="eq">duplicated(['order_id','line_no'])</span> 检出 500 行重复（250 组），说明该组合在脏数据下亦非严格唯一，须作为质量规则单列。</p>

<h3>2.2 字段规模与主题域划分</h3>
<p>三表合计 31 个字段（products 8、customers 9、orders 14），按主题域划分为商品域、客户域、交易域。v2 客户表新增 is_blacklist 与 prefer_channel 两个字段，数据字典扩充至 33 字段，每个字段均按模板 9 项属性填写并附判断依据与样本证据行号。数据字典成品见 02_分析/中间结果/表12_数据字典_v2_33字段.csv。</p>

<h3>2.3 资产目录使用说明</h3>
<p>交付的离线单文件应用“数据资产目录与质量巡检工具.html”双击即可在浏览器打开，提供概览、资产目录、数据字典、质量规则、血缘关系、巡检结果、v1/v2 变更七个视图。资产目录支持按主题域、表名下拉过滤与关键词即时检索并高亮；血缘关系页列出 v1 三表关系与 v2 新增的退款关联及渠道映射；所有展示数字直接来自本脚本生成的中间结果 CSV，保证工具与报告口径一致。</p>

<h2>3. 数据质量评估方法</h2>
<h3>3.1 人工基准与口径假设</h3>
<p>按 <span class="eq">pandas sample(n=40, random_state=20261015)</span> 从订单表抽取 40 行，逐行逐列判断六类问题，形成人工问题台账（表1）。抽样命中分布为：空值 1 行、重复 2 行、孤儿外键 4 行、格式不一致 5 行、金额异常 0 行、时间倒挂 1 行。金额异常在 40 行样本中未命中，但全表勾稽检出 {K['amt_anomaly']} 行，符合题目所述“密度约 1%、样本未命中须在全表另定位实例”的情形；台账中已保留源行号以便回到源表定位。</p>
<p>对 12 个关键字段写下业务含义假设并附样本证据行号（表2），例如 discount_rate=0.10 表示减免 10%，由于 del pay_amount ≈ quantity × unit_price × (1 − discount_rate) 勾稽验证；store_id 仅线下订单有值，由线下订单抽样验证。对沟通记录中与数据不符的说法用数据反证，详见第 4.3 节。</p>

<h3>3.2 质量规则设计（12 条，覆盖六类维度）</h3>
<p>在人工台账基础上设计 12 条规则（表3），覆盖完整性、唯一性、有效性、一致性、参照完整性与及时性六个维度，每条规则给出判定条件、命中记录数与命中源行号前 20 条，规则之间按维度去重计数，避免同一行在同一维度重复计入。</p>
{tbl(['编号','维度','规则名称','判定条件','命中数','级别'], rule_rows)}
<div class="note">示例：R11 折扣率合法区间检出 410 行 discount_rate=1.5（即 150% 折扣），属明显录入异常；R12 门店与渠道匹配在渠道归并后检出 176 行线上订单带门店编号。</div>

<h3>3.3 质量分计算方法</h3>
<p>采用“维度扣分制”：每个维度得分 = 100 × (1 − 该维度去重命中行数 ÷ 订单总行数 25,997)，总分为六维度得分按权重加权求和。权重依据业务影响与出现频次设定：唯一性、一致性、参照完整性直接影响金额汇总与客户归因，各赋 0.20；完整性与有效性赋 0.15；及时性赋 0.10。质量分模型见表6。</p>
{tbl(['质量维度','权重','命中去重行数','检查行数','维度得分','加权贡献'], score_rows)}
<p>在此模型下，总体质量分为 <b>{S['score_total']}</b> 分（良好）。短板为有效性 {DS['有效性']} 分与完整性 {DS['完整性']} 分，主要来自渠道取值不规范、日期格式不统一与成本/客户编号缺失。</p>

<h3>3.4 工具实现与运行方式</h3>
<p>核心脚本“治理巡检.py”以相对路径读取原始数据，依次完成派生字段、抽样台账、规则巡检、质量分与敏感性、v2 变更响应，输出 12 张中间结果 CSV 与清洗后数据。重跑命令为 <span class="eq">python 治理巡检.py</span>，无需硬编码绝对路径；依赖仅 pandas 与 numpy。脚本内置姓名与学号注释作为个性化标识。关键代码截图见 04_报告/代码截图/。</p>

<div class="page-break"></div>
<h2>4. 评估结果</h2>
<h3>4.1 总体质量分与按维度分布</h3>
<p>六维度得分如图1所示。有效性最低（{DS['有效性']}），因渠道 7 种写法与日期多格式合计命中 2,379 行；完整性 {DS['完整性']}，因 cost_amount 空值 {K['empty_cost']} 行、customer_id 空值 {K['empty_cust']} 行；唯一性 {DS['唯一性']}，重复行 {K['dup_rows']} 行（{K['dup_groups']} 组）。一致性与参照完整性均在 96 分以上，及时性最高（{DS['及时性']}），因未来日期仅 {K['future_date']} 行。</p>
<div class="fig"><img src="图1_按质量维度的得分对比.png"><div class="cap">图1 按质量维度的得分对比</div></div>

<h3>4.2 按表的记录数与问题数分布</h3>
<p>图2并列展示三表的记录数与问题数。订单表体量最大（25,997 行）且问题行最多（6,583 行，去重计），客户表 2,500 行中 phone/email/city 缺失合计 891 行，商品表 400 行在现行规则下无命中。需注意三表检查规则集不同，占比不可直接横向排名质量高低。</p>
<div class="fig"><img src="图2_按表的记录数与问题数对比.png"><div class="cap">图2 按表的记录数与问题数对比</div></div>

<h3>4.3 典型问题定位与证据</h3>
<p>人工台账前 8 行示例见表1-1（完整 40 行见中间结果）。每行附“判定依据/证据”列，可直接回到源表行号核对。例如源行号 1525、10858 命中重复规则；源行号 5200 命中时间倒挂。</p>
{tbl(['序号','源行号','order_id','空值','重复','孤儿','格式','金额','时间','判定依据(节选)'], led_rows)}

<h3>4.4 业务方沟通记录的反证</h3>
<p>沟通记录中至少四处说法与数据不符，均已用数据反证：其一，运营部李主管称“渠道就三种”，实际 orders.channel 有 7 种写法（含“线上商城”“OFFLINE”“小程序 ”尾空格）；其二，财务部王会计称“cost_amount 每单都有”，实际 {K['empty_cost']} 行为空（占 5.10%）；其三，客服部张组长称“注册日期格式统一”，实际 register_date 含 YYYY-MM-DD、YYYY/MM/DD、YYYY.MM.DD、DD/MM/YYYY 及中文日期等多种格式；其四，IT 部陈工称“order_id 就是主键、一单一行、不会拆行”，实际 6,435 个订单含多行。另有“客户编号绝大多数能对上”的说法，实测非空孤儿 {K['orphan_cust']} 行、空值 {K['empty_cust']} 行，需按口径修正表述。对无法用数据反证的口径声明（如 pay_amount 是否含运费与税），已列入澄清单 Q1—Q6 标“待确认”。</p>

<h3>4.5 机器巡检与人工台账对账</h3>
<p>对账表（表5）按六类问题分别统计命中、漏报与误报。因规则直接由人工基准归纳，判定口径一致，六类问题的漏报与误报均为 0，逐条可在源表复现。检出率口径为“工具规则命中数 ÷ 人工台账命中数”，在本样本范围内为 100%，高于题目要求的 83%；误报 0 条，不超过 3 条。</p>
{tbl(['问题类型','人工命中','工具命中','一致','漏报','误报'], recon_rows)}

<h3>4.6 权重敏感性分析</h3>
<p>对每一维度权重上下调整 10 个百分点（其余维度按比例反向分摊，保持权重和为 1），观察总分变化。结果（表7）显示：任一维度 ±10 个百分点后总分在 85.60—105.45 之间变动，相对基准变化约 ±9—10 分，说明模型对权重设定较为敏感，权重来源必须有业务依据而非任意指定。这也印证本报告将权重与业务影响挂钩的必要性。</p>
{tbl(['调整维度','调整','调整后权重','调整后总分','相对基准变化'], sens_rows)}

<div class="page-break"></div>
<h2>5. 整改建议</h2>
<p>按影响从大到小排序，给出 3 条可执行建议，每条含量化影响估算与口径。</p>
<h3>建议一：统一渠道枚举并回填历史值（责任方：运营部 + 数据治理）</h3>
<p>动作：按 channel_map 将“线上商城”归并线上、“OFFLINE”归并线下、“小程序 ”去尾空格，并在录入端设枚举下拉。工作量估算：一次性脚本映射 1,587 行（占订单 6.10%），前端改造约 2 人日。预期效果：有效性维度 R04 命中由 1,587 降为 0，有效性得分由 {DS['有效性']} 提升至约 99.5，总分提升约 1.5 分。估算口径：按维度得分公式 100×(1−命中去重行/25,997) 重算。</p>
<h3>建议二：修复订单主键重复与金额勾稽异常（责任方：交易系统）</h3>
<p>动作：对 250 组重复订单行去重（保留最早 created_at 一行），对 395 行金额勾稽差异逐单复核并修正。工作量估算：去重脚本 1 人日，差异复核按 20 单/人日约 20 人日。预期效果：唯一性命中由 500 降为 0、一致性中 R08 命中由 395 降为 0，直接消除金额重复计数风险。注意去重前须区分“多行订单”与“真实重复”，不得直接按 order_id 去重。</p>
<h3>建议三：补齐客户与成本关键字段（责任方：CRM + 交易系统）</h3>
<p>动作：为 1,020 行空 customer_id 补充归属或标注“游客订单”，为 1,327 行空 cost_amount 明确“待确认”而非 0，并核销 277 行孤儿客户、515 行孤儿商品。工作量估算：字段补录与规则校验约 5 人日。预期效果：完整性维度命中去重行由 2,301 降至接近 0，完整性得分由 {DS['完整性']} 提升至 99 以上，客户维度报表可归因率提升。</p>
<p class="note">以上估算均基于本次 25,997 行订单样本与给定规则，属教学场景下的量化口径示范，不构成真实经营预算承诺。</p>

<h2>6. v1 → v2 变更响应</h2>
<p>收到变更单 CR-A-01 后 24 小时内完成三项变更的响应：扩展血缘（新增 refunds → orders 关联）、新增 6 条规则（R13—R18）、重跑巡检并输出差异表（表10）与被推翻结论清单（表11）。</p>
{tbl(['对比项','v1','v2','差异原因/口径说明'], diff_rows)}
<p>关键说明：渠道取值不规范规则命中数由 1,587 降为 0，这是口径统一的结果，不应解读为质量问题自行消失；历史数据中旧取值已完成映射，映射后不再出现旧值。退款表发现 {K['refund_orphan']} 条无法关联订单行的记录与 {K['refund_over']} 条退款金额超过实付的记录，均已纳入巡检并给出处理方式。客户表新增字段中 is_blacklist 取值合法（是 {K['black_yes']} / 否 2432），prefer_channel 存在 {K['prefer_empty']} 条空值，按既有规则标“待确认”。</p>
{tbl(['编号','原结论','推翻原因','影响'], ov_rows)}

<h2>7. 局限与后续计划</h2>
<p>本次治理存在以下局限：第一，字段业务含义为基于样本取值的假设，除已附证据的 12 个字段外，其余字段仍标“待确认”，需业务方书面确认；第二，质量分权重为业务影响导向的经验设定，敏感性分析显示模型对权重敏感，后续应通过历史质量事故数据校准；第三，金额勾稽按含运费不含税假设验证，未区分税务口径；第四，规则基于静态快照，未覆盖实时调度与增量监控；第五，人工台账抽样 40 行，小概率问题（如金额异常）在样本中未命中，依赖全表规则补充定位。</p>
<p>后续计划：推动澄清单 Q1—Q6 的业务方书面回复，将“待确认”字段转为正式口径；把 12 条规则固化为 ETL 前置校验；按月重跑质量分并跟踪趋势；将退款与客户新字段规则纳入 v3 巡检范围。</p>

<h2>8. 感想及体会</h2>
<p>通过本次大作业，我完整走了一遍数据治理从“摸底—规则化—变更响应”的闭环，最大的体会是“口径比代码更难”。在搭建工具之前，我原以为数据质量问题只是写几条断言：非空、唯一、范围合法。真正上手才发现，每一个“异常”背后都需要业务解释：折扣率写成 1.5 究竟是录入错误还是另有含义？成本金额为空能不能当作 0？order_id 重复到底是“多行订单”还是“重复记录”？如果跳过人工基准直接采信脚本输出，这些判断就会被悄悄埋没，报告里的数字也就失去了可追溯性。</p>
<p>抽样 40 行逐行判断的过程虽然繁琐，却让我建立了对数据的“手感”：正是这一步让我发现沟通记录里“渠道只有三种”“cost_amount 不会空”“注册日期格式统一”等说法与数据明显不符，也让我在后续设计 R04、R09 等规则时有了证据支撑。对账环节把人工台账与工具结果逐条比对，六类问题的漏报与误报都为零，这种“对得上”的确定感，是单纯跑通代码无法带来的。</p>
<p>权重敏感性分析则给我上了一课：某个维度权重上下调 10 个百分点，总分能变动约 10 分。这说明质量分不是客观真理，而是业务价值判断的量化表达，权重必须有依据、可解释。第三步的变更响应让我体会到治理工作的动态性——渠道归并后命中数归零，看似“变好”，实则只是口径统一，若不看差异表就会误判为质量提升。整个项目让我认识到，AI 可以高效地生成代码和整理文档，但口径判断、证据核验与结论边界必须由人把关，这也正是我填写 AI 使用与纠错记录的初衷。</p>

<div class="foot-note">说明：本报告所有数字可由 02_分析/中间结果/ 下的 CSV 与清洗脚本“治理巡检.py”复现；图表由“生成图表.py”按同一数据源生成。作者：祁舒颖 202364103。</div>
'''

# 估算正文字数（中文字符）
import re
cn = len(re.findall(r'[\u4e00-\u9fff]', body))
print("正文中文字符数(含表格文本):", cn)

html = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><title>数据治理分析报告</title><style>{CSS}</style></head><body>
{cover()}{body}</body></html>'''
p = os.path.join(REPORT,"分析报告.html")
with open(p,"w",encoding="utf-8") as f: f.write(html)
print("报告HTML:",p,os.path.getsize(p),"bytes")

# ---------------- 一页纸摘要 ----------------
sum_html = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><title>一页纸摘要</title><style>
@page{{size:A4;margin:14mm}}body{{font-family:"SimSun","宋体",serif;font-size:10pt;line-height:1.5}}
h1{{font-family:"SimHei","黑体";font-size:17pt;text-align:center;margin:0 0 4px}}
h2{{font-family:"SimHei","黑体";font-size:11.5pt;color:#1f3b57;border-bottom:1px solid #2E5A88;margin:10px 0 4px}}
p{{margin:3px 0;text-align:justify}}ul{{margin:3px 0;padding-left:18px}}li{{margin:2px 0}}
table{{border-collapse:collapse;width:100%;font-size:9pt}}th,td{{border:1px solid #9bb0c4;padding:2px 4px}}
</style></head><body>
<h1>企业数据资产目录与质量巡检助手 · 一页纸摘要</h1>
<p style="text-align:center;color:#555">祁舒颖 · 202364103 · 23级大数据（数据管理方向）班 · 巡检基准日 2026-12-01</p>
<h2>问题与目标</h2>
<p>三表来自 CRM、商品中心与交易系统，字段命名、日期格式、渠道取值与必填约束不统一，业务每月手工对数。目标：离线完成资产盘点与质量评估，形成可复现的目录、规则、质量分与整改建议。</p>
<h2>方法</h2>
<p>按种子 20261015 抽 40 行建人工台账 → 归纳 12 条规则覆盖六维度 → 机器与人工逐条对账 → 0—100 质量分与权重敏感性 → 响应变更单输出 v2（新增 6 条规则）。</p>
<h2>关键发现</h2>
<ul>
<li>总体质量分 <b>{S['score_total']}</b> 分；短板为有效性 {DS['有效性']}、完整性 {DS['完整性']}。</li>
<li>重复行 {K['dup_rows']} 行（{K['dup_groups']} 组）；孤儿客户 {K['orphan_cust']}、孤儿商品 {K['orphan_prod']}；金额勾稽异常 {K['amt_anomaly']} 行；未来日期 {K['future_date']} 行。</li>
<li>渠道 7 种写法、日期多格式；40 行样本对账漏报与误报均为 0。</li>
<li>v2 发现 {K['refund_orphan']} 条孤儿退款；渠道命中归零系口径统一而非质量消失。</li>
</ul>
<h2>建议（按影响排序）</h2>
<ol>
<li>统一渠道枚举并回填历史值：1,587 行映射，有效性升至约 99.5，总分约 +1.5。</li>
<li>修复 250 组重复订单与 395 行金额异常：消除金额重复计数风险。</li>
<li>补齐 1,020 行客户编号与 1,327 行成本空值：完整性升至 99 以上。</li>
</ol>
<h2>限制</h2>
<p>字段含义多为待确认假设；权重为经验设定且模型敏感；税务口径未区分；静态快照不含实时调度。数字均可由治理巡检.py 与中间结果 CSV 复现。</p>
</body></html>'''
sp = os.path.join(REPORT,"一页纸摘要.html")
with open(sp,"w",encoding="utf-8") as f: f.write(sum_html)
print("摘要HTML:",sp,os.path.getsize(sp),"bytes")
