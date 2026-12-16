# -*- coding: utf-8 -*-
"""
生成离线单文件 HTML「数据资产目录与质量巡检工具」
作者：祁舒颖  学号：202364103
功能：主题域/表/字段三级检索、字段字典、血缘(v1/v2)、质量规则、巡检结果、搜索高亮
"""
import os, json, csv, io
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MID  = os.path.join(ROOT, "02_分析", "中间结果")
APP  = os.path.join(ROOT, "03_应用")
os.makedirs(APP, exist_ok=True)

def rd(name):
    with open(os.path.join(MID,name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

with open(os.path.join(MID,"汇总指标.json"), encoding="utf-8") as f:
    S = json.load(f)

dd = rd("表12_数据字典_v2_33字段.csv")
rules = rd("表3_质量规则清单_v1.csv")
rules_v2 = rd("表9_质量规则清单_v2新增.csv")
score = rd("表6_质量分模型.csv")
ledger = rd("表1_人工问题台账_40行.csv")
diff = rd("表10_v1_v2差异表.csv")
overturn = rd("表11_被推翻结论.csv")

# 主题域映射
DOMAIN = {"orders":"交易域","products":"商品域","customers":"客户域","customers_v2":"客户域"}
# 血缘关系
LINEAGE = [
    {"src":"customers(.customer_id)","tgt":"orders(.customer_id)","card":"1:N","desc":"客户-订单，参照完整性R02"},
    {"src":"products(.product_id)","tgt":"orders(.product_id)","card":"1:N","desc":"商品-订单，参照完整性R03"},
    {"src":"orders(order_id+line_no)","tgt":"refunds(order_id+line_no)","card":"1:N","desc":"订单-退款(v2新增)，R13关联校验"},
    {"src":"channel_map(旧值→新值)","tgt":"orders(.channel)","card":"映射","desc":"渠道口径统一(v2)，R04命中归零"},
]

DATA = {
    "meta": {"student":S["student"],"sid":S["sid"],"seed":S["seed"],"base":S["base_date"],
             "score":S["score_total"],"rows":S["rows"]},
    "dd": dd, "rules": rules, "rulesV2": rules_v2, "score": score,
    "ledger": ledger[:40], "diff": diff, "overturn": overturn,
    "domain": DOMAIN, "lineage": LINEAGE,
    "channelRaw": S["channel_raw"], "channelV2": S["channel_v2"],
    "metrics": S["key_metrics"],
}
payload = json.dumps(DATA, ensure_ascii=False)

html = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>企业数据资产目录与质量巡检工具 · 祁舒颖 202364103</title>
<style>
:root{
  --bg:#f5f7fa; --card:#ffffff; --ink:#1f2933; --sub:#52606d; --line:#d9e2ec;
  --brand:#2E5A88; --brand2:#1F7A7A; --warn:#B08D3A; --ok:#1F7A7A; --chip:#eef3f8;
}
*{box-sizing:border-box}
body{margin:0;font-family:"Microsoft YaHei","PingFang SC",Arial,sans-serif;background:var(--bg);color:var(--ink);font-size:14px}
header{background:linear-gradient(135deg,#2E5A88,#1F7A7A);color:#fff;padding:18px 26px}
header h1{margin:0;font-size:21px}
header p{margin:6px 0 0;opacity:.92;font-size:12.5px}
.badge{display:inline-block;background:rgba(255,255,255,.18);padding:3px 10px;border-radius:12px;margin-right:8px;font-size:12px}
nav{display:flex;gap:4px;flex-wrap:wrap;padding:10px 20px;background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:10}
nav button{border:0;background:transparent;color:var(--sub);padding:9px 14px;cursor:pointer;font-size:14px;border-radius:6px}
nav button.active{background:var(--brand);color:#fff}
nav button:hover:not(.active){background:var(--chip)}
main{max-width:1240px;margin:18px auto;padding:0 18px}
.toolbar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;background:#fff;padding:14px;border:1px solid var(--line);border-radius:10px;margin-bottom:14px}
.toolbar input,.toolbar select{padding:9px 11px;border:1px solid var(--line);border-radius:7px;font-size:13.5px}
.toolbar input{flex:1;min-width:220px}
.toolbar input:focus,.toolbar select:focus{outline:2px solid #bcd3e8;border-color:var(--brand)}
.count{color:var(--sub);font-size:12.5px}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:18px;margin-bottom:14px}
.card h2{margin:0 0 12px;font-size:16px;color:var(--brand)}
table{border-collapse:collapse;width:100%;font-size:12.8px}
th,td{border:1px solid var(--line);padding:7px 9px;text-align:left;vertical-align:top}
th{background:#eef3f8;color:#243b53;position:sticky;top:0}
tr:nth-child(even) td{background:#fafbfc}
.tag{display:inline-block;background:var(--chip);color:var(--brand);border-radius:5px;padding:1px 7px;margin:1px;font-size:11.5px}
.tag.hi{background:#f6e8d8;color:#8a5a1a}.tag.md{background:#e6f0f0;color:#14605f}.tag.lo{background:#eceaea;color:#555}
.kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:16px}
.kpi div{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px;text-align:center}
.kpi b{display:block;font-size:24px;color:var(--brand)}
.kpi span{font-size:12px;color:var(--sub)}
.chipbar{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}
.chipbar span{background:var(--chip);border-radius:14px;padding:4px 11px;font-size:12px;color:var(--sub)}
.hl{background:#fff3b0}
footer{text-align:center;color:var(--sub);font-size:12px;padding:20px}
.note{background:#fff8e8;border-left:4px solid var(--warn);padding:10px 12px;font-size:12.5px;color:#5c4a22;margin:8px 0}
.hidden{display:none}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:900px){.grid2{grid-template-columns:1fr}}
img{max-width:100%;border:1px solid var(--line);border-radius:6px}
</style>
</head>
<body>
<header>
  <h1>企业数据资产目录与质量巡检工具</h1>
  <p><span class="badge">题目A</span><span class="badge">离线单文件</span><span class="badge" id="hdmeta"></span></p>
</header>
<nav>
  <button data-tab="home" class="active">概览</button>
  <button data-tab="catalog">资产目录</button>
  <button data-tab="dict">数据字典</button>
  <button data-tab="rules">质量规则</button>
  <button data-tab="lineage">血缘关系</button>
  <button data-tab="result">巡检结果</button>
  <button data-tab="v2">v1/v2 变更</button>
</nav>
<main>
<section id="tab-home">
  <div class="kpi" id="kpis"></div>
  <div class="grid2">
    <div class="card"><h2>质量维度得分</h2><img src="../04_报告/图1_按质量维度的得分对比.png" alt="图1"></div>
    <div class="card"><h2>按表记录数与问题数</h2><img src="../04_报告/图2_按表的记录数与问题数对比.png" alt="图2"></div>
  </div>
  <div class="card"><h2>使用说明</h2>
    <p>本工具为单机离线单文件应用，直接用浏览器打开本 HTML 即可运行。顶部按主题域浏览；在“资产目录”中可按表名、字段名、业务含义自由检索，输入即时高亮；在“血缘关系”查看 v1/v2 表间关联；所有数字来自 <code>治理巡检.py</code> 的复现结果。</p>
    <div class="note">随机种子 20261015，人工台账 40 行；巡检基准日 2026-12-01。图中/表中数字均可回到 02_分析/中间结果/ 对应 CSV 复现。</div>
  </div>
</section>

<section id="tab-catalog" class="hidden">
  <div class="toolbar">
    <input id="q" placeholder="检索表名 / 字段名 / 业务含义，例如：channel、折扣、金额">
    <select id="ftable"><option value="">全部表</option></select>
    <select id="fdomain"><option value="">全部主题域</option></select>
    <span class="count" id="cnt1"></span>
  </div>
  <div class="card"><table id="t-catalog"><thead><tr><th>主题域</th><th>表名</th><th>字段名</th><th>业务含义</th><th>类型</th><th>必填</th><th>来源系统</th></tr></thead><tbody></tbody></table></div>
</section>

<section id="tab-dict" class="hidden">
  <div class="toolbar"><input id="q2" placeholder="检索数据字典字段"><span class="count" id="cnt2"></span></div>
  <div class="card"><table id="t-dict"><thead><tr><th>表名</th><th>字段名</th><th>业务含义</th><th>类型</th><th>必填</th><th>取值范围/约束</th><th>来源</th><th>责任人</th><th>敏感级别</th><th>判断依据</th></tr></thead><tbody></tbody></table></div>
</section>

<section id="tab-rules" class="hidden">
  <div class="card"><h2>v1 质量规则清单（12 条，覆盖六类维度）</h2><table id="t-rules"><thead><tr><th>编号</th><th>维度</th><th>规则名称</th><th>判定条件</th><th>命中数</th><th>级别</th></tr></thead><tbody></tbody></table></div>
  <div class="card"><h2>v2 新增规则（6 条）</h2><table id="t-rules2"><thead><tr><th>编号</th><th>维度</th><th>规则名称</th><th>命中数</th><th>级别</th><th>说明</th></tr></thead><tbody></tbody></table></div>
</section>

<section id="tab-lineage" class="hidden">
  <div class="card"><h2>表间血缘关系（v1 / v2）</h2><table id="t-lineage"><thead><tr><th>上游</th><th>下游</th><th>基数</th><th>说明</th></tr></thead><tbody></tbody></table></div>
  <div class="card"><h2>渠道枚举映射（变更单 channel_map）</h2><div id="chmap"></div></div>
</section>

<section id="tab-result" class="hidden">
  <div class="card"><h2>40 行人工问题台账（抽样命中汇总）</h2><div id="sampleSum"></div>
   <table id="t-ledger"><thead><tr><th>序号</th><th>源行号</th><th>order_id</th><th>空值</th><th>重复</th><th>孤儿外键</th><th>格式</th><th>金额</th><th>时间</th><th>依据</th></tr></thead><tbody></tbody></table></div>
</section>

<section id="tab-v2" class="hidden">
  <div class="card"><h2>v1 → v2 差异表</h2><table id="t-diff"><thead><tr><th>对比项</th><th>v1</th><th>v2</th><th>差异原因/口径</th></tr></thead><tbody></tbody></table></div>
  <div class="card"><h2>被推翻的历史结论</h2><table id="t-ov"><thead><tr><th>编号</th><th>原结论</th><th>推翻原因</th><th>影响</th></tr></thead><tbody></tbody></table></div>
</section>
</main>
<footer>祁舒颖 · 202364103 · 23级大数据（数据管理方向）班 · 《人工智能工具应用实践》期末大作业</footer>

<script>
const D = __PAYLOAD__;
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
document.getElementById('hdmeta').textContent = `学号 ${D.meta.sid} · 质量总分 ${D.meta.score}`;

// KPI
const km = D.metrics;
const kpis = [
 ['订单行', D.meta.rows.orders.toLocaleString()],
 ['质量总分', D.meta.score],
 ['v1规则', D.rules.length + ' 条'],
 ['重复行', km.dup_rows],
 ['孤儿客户/商品', km.orphan_cust + ' / ' + km.orphan_prod],
 ['金额勾稽异常', km.amt_anomaly],
];
$('#kpis').innerHTML = kpis.map(k=>`<div><b>${k[1]}</b><span>${k[0]}</span></div>`).join('');

// tabs
$$('nav button').forEach(b=>b.onclick=()=>{
  $$('nav button').forEach(x=>x.classList.remove('active')); b.classList.add('active');
  $$('main section').forEach(s=>s.classList.add('hidden'));
  $('#tab-'+b.dataset.tab).classList.remove('hidden');
});

const esc = s => String(s==null?'':s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const hl = (txt,q)=>{txt=esc(txt); if(!q) return txt; const re=new RegExp('('+q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')','ig'); return txt.replace(re,'<span class="hl">$1</span>');};

// catalog filters
const tables=[...new Set(D.dd.map(r=>r['表名']))], domains=[...new Set(Object.values(D.domain))];
$('#ftable').innerHTML+=''+tables.map(t=>`<option>${esc(t)}</option>`).join('');
$('#fdomain').innerHTML+=''+domains.map(t=>`<option>${esc(t)}</option>`).join('');
function renderCatalog(){
  const q=$('#q').value.trim(), ft=$('#ftable').value, fd=$('#fdomain').value;
  const rows=D.dd.filter(r=>{
    const dom=D.domain[r['表名']]||'';
    return (!ft||r['表名']===ft)&&(!fd||dom===fd)&&
      (!q||[r['表名'],r['字段名'],r['业务含义']].join(' ').toLowerCase().includes(q.toLowerCase()));
  });
  $('#cnt1').textContent=`共 ${rows.length} 个字段`;
  $('#t-catalog tbody').innerHTML=rows.map(r=>`<tr>
    <td><span class="tag">${esc(D.domain[r['表名']]||'—')}</span></td>
    <td>${hl(r['表名'],q)}</td><td>${hl(r['字段名'],q)}</td>
    <td>${hl(r['业务含义'],q)}</td><td>${esc(r['数据类型'])}</td><td>${esc(r['是否必填'])}</td><td>${esc(r['来源系统'])}</td></tr>`).join('');
}
['#q','#ftable','#fdomain'].forEach(s=>$(s).addEventListener('input',renderCatalog));
renderCatalog();

// dict
function renderDict(){
  const q=$('#q2').value.trim();
  const rows=D.dd.filter(r=>!q||Object.values(r).join(' ').toLowerCase().includes(q.toLowerCase()));
  $('#cnt2').textContent=`共 ${rows.length} 行`;
  $('#t-dict tbody').innerHTML=rows.map(r=>`<tr>${['表名','字段名','业务含义','数据类型','是否必填','取值范围或约束','来源系统','责任人','敏感级别','判断依据'].map(k=>`<td>${hl(r[k],q)}</td>`).join('')}</tr>`).join('');
}
$('#q2').addEventListener('input',renderDict); renderDict();

// rules
const lvl = l => `<span class="tag ${l==='高'?'hi':l==='中'?'md':'lo'}">${esc(l)}</span>`;
$('#t-rules tbody').innerHTML=D.rules.map(r=>`<tr><td>${r['规则编号']}</td><td><span class="tag">${r['质量维度']}</span></td><td>${esc(r['规则名称'])}</td><td>${esc(r['判定条件'])}</td><td><b>${r['命中记录数']}</b></td><td>${lvl(r['严重级别'])}</td></tr>`).join('');
$('#t-rules2 tbody').innerHTML=D.rulesV2.map(r=>`<tr><td>${r['规则编号']}</td><td><span class="tag">${r['质量维度']}</span></td><td>${esc(r['规则名称'])}</td><td><b>${r['命中记录数']}</b></td><td>${lvl(r['严重级别'])}</td><td>${esc(r['规则说明'])}</td></tr>`).join('');

// lineage
$('#t-lineage tbody').innerHTML=D.lineage.map(r=>`<tr><td>${esc(r.src)}</td><td>${esc(r.tgt)}</td><td><span class="tag">${esc(r.card)}</span></td><td>${esc(r.desc)}</td></tr>`).join('');
const pairs=[['线上商城','线上'],['OFFLINE','线下'],['小程序␠(尾空格)','小程序'],['线上','线上'],['线下','线下'],['小程序','小程序'],['电商','电商']];
$('#chmap').innerHTML='<table><thead><tr><th>旧值</th><th>新值</th></tr></thead><tbody>'+pairs.map(p=>`<tr><td>${esc(p[0])}</td><td>${esc(p[1])}</td></tr>`).join('')+'</tbody></table>';

// result
const probs=['空值','重复','孤儿外键','格式不一致','金额异常','时间倒挂'];
$('#sampleSum').innerHTML='<div class="chipbar">'+probs.map(p=>`<span>${p}：<b>${D.ledger.reduce((a,r)=>a+(+r[p]||0),0)}</b> 行</span>`).join('')+'</div>';
$('#t-ledger tbody').innerHTML=D.ledger.map(r=>`<tr><td>${r['样本序号']}</td><td>${r['源行号']}</td><td>${esc(r['order_id'])}</td>${probs.map(p=>`<td>${r[p]==='1'?'●':'—'}</td>`).join('')}<td>${esc(r['判定依据/证据'])}</td></tr>`).join('');

// v2
$('#t-diff tbody').innerHTML=D.diff.map(r=>`<tr><td>${esc(r['对比项'])}</td><td>${esc(r['v1'])}</td><td>${esc(r['v2'])}</td><td>${esc(r['差异原因/口径说明'])}</td></tr>`).join('');
$('#t-ov tbody').innerHTML=D.overturn.map(r=>`<tr><td>${r['编号']}</td><td>${esc(r['原结论'])}</td><td>${esc(r['推翻原因'])}</td><td>${esc(r['影响'])}</td></tr>`).join('');
</script>
</body></html>
'''

html = html.replace("__PAYLOAD__", payload).replace("border:1px solid var(--line);border-radius:6px}","border:1px solid var(--line);border-radius:6px}")
path = os.path.join(APP, "数据资产目录与质量巡检工具.html")
with open(path,"w",encoding="utf-8") as f:
    f.write(html)
print("应用生成:", path, os.path.getsize(path), "bytes")
