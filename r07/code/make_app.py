import sys,json
from pathlib import Path
import pandas as pd
root=Path(sys.argv[1]);target=Path(sys.argv[2])
s=pd.read_csv(root/'summary.csv');a=pd.read_csv(root/'setting_audit.csv');b=pd.read_csv(root/'block.csv')
def records(d):return json.loads(d.round(7).to_json(orient='records'))
data=json.dumps({'summary':records(s),'audit':records(a),'block':records(b)},separators=(',',':'))
html="""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Localized Drift Certificates and Fault-Aware EV Charging Inspection: A China–Switzerland Benchmark</title>
<style>
:root{color-scheme:light;--ink:#182e40;--muted:#566b79;--line:#dce5e9;--bg:#f3f6f7;--blue:#136e79}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}header{background:#172f42;color:white;padding:36px 5% 28px}h1{font-size:clamp(25px,3.1vw,42px);line-height:1.18;max-width:1100px;margin:0 0 11px}header p{color:#c4dce4;margin:0}main{max-width:1280px;margin:auto;padding:24px 22px}h2{font-size:19px;margin:0 0 12px}section{background:white;border:1px solid var(--line);border-radius:12px;padding:20px;margin-bottom:16px}.control{display:grid;grid-template-columns:2fr 1fr 1fr;gap:15px;align-items:end}label{font-size:13px;color:var(--muted);font-weight:600}select{width:100%;padding:10px;border-radius:6px;border:1px solid #aebdc5;font:inherit;color:var(--ink);background:white}.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:16px 0}.metric{border:1px solid var(--line);border-radius:8px;padding:14px}.metric b{display:block;font-size:26px;color:var(--blue)}.metric span{font-size:13px;color:var(--muted)}.note{font-size:14px;color:var(--muted)}.bars>div{display:grid;grid-template-columns:160px 1fr 70px;gap:12px;margin:7px 0;align-items:center;font-size:13px}.track{background:#eaf0f1;height:14px;border-radius:3px}.fill{height:100%;background:#67a6a9;border-radius:3px}.active .fill{background:#136e79}.active{font-weight:bold}table{border-collapse:collapse;width:100%;font-size:13px}td,th{border-bottom:1px solid var(--line);padding:8px 6px;text-align:right}td:first-child,th:first-child{text-align:left}thead{background:#ecf3f4}a{color:#126b81}footer{padding:16px 0;color:var(--muted);font-size:13px}.scroll{overflow:auto}.warning{background:#fff5df;border:1px solid #edd49e;padding:12px;border-radius:8px;color:#674404;font-size:14px}@media(max-width:720px){.control{grid-template-columns:1fr}.cards{grid-template-columns:1fr 1fr}.bars>div{grid-template-columns:100px 1fr 54px}}
</style></head><body><header><h1>Localized Drift Certificates and Fault-Aware EV Charging Inspection: A China–Switzerland Benchmark</h1><p>Compare observed inspection exposure, service retention and replacement limits on the two independent archives.</p></header><main>
<section><div class="control"><label>Benchmark setting<select id="setting"></select></label><label>Policy<select id="method"></select></label><label>Comparison metric<select id="metric"></select></label></div><div class="cards" id="cards"></div><p class="warning" id="context"></p></section>
<section><h2>Policy comparison</h2><div class="bars" id="bars"></div><p class="note">Percentages are observed on common held-out weekly origins. The selected policy is highlighted.</p><div class="scroll"><table><thead><tr><th>Policy</th><th>Worst retention</th><th>Weekly risk share</th><th>Weighted eligible share</th><th>Activity NI</th><th>Turnover</th></tr></thead><tbody id="rows"></tbody></table></div></section>
<section><h2>Exact drift bounds and gate behavior</h2><div class="bars" id="bounds"></div><div id="gate" class="note"></div><p class="note">Bounds are retrospectively exact for a fixed cohort and anchor. Historical calibration is conditional: no assurance is claimed for future weeks. Activity NI = all normalized activity gains ≥ −10 percentage points relative to balanced mean.</p></section>
<section><h2>Paired difference vs balanced mean</h2><div id="paired"></div><p class="note">Descriptive 95% interval from 5,000 circular four-origin bootstrap draws. Not a population confidence guarantee.</p></section>
<footer><a href="https://github.com/shaikhamalkawi-ux/ev-inspection-portfolio-robustness/tree/main/r07">Code and benchmark — Ghassan Malkawi</a> · <a href="https://doi.org/10.6084/m9.figshare.28182251.v3">Jiaxing archive</a> · <a href="https://doi.org/10.5281/zenodo.23449383">SwEVUL archive</a> · <a href="r06.html">Previous benchmark</a></footer></main>
<script>
const data=__DATA__;
const names={mean:'Balanced mean',activity:'Activity only',risk_recent:'Recent risk',risk_mean:'Mean risk',shrunk_rate:'Activity-scaled rate',maximin:'Maximin',forecast_risk:'Poisson risk',local1:'Local 1',local2:'Local 2',global_epsilon:'Global epsilon',sticky:'Sticky local 2',certificate_gate:'Certified gate',empirical_gate:'Residual gate'};
const labels={extended:'China · extended equipment codes',core:'China · core equipment codes',broad:'China · all abnormal',legacy:'China · legacy codes',outofservice:'Switzerland · outage duration',onset:'Switzerland · outage entry'};
const metrics={worst:'Worst-family retention',share:'Mean weekly eligible risk share',weighted:'Exposure-weighted eligible share',full_weighted:'Exposure-weighted panel/source share',noninf:'Activity noninferiority',turnover:'Consecutive-list replacement'};
const el=id=>document.getElementById(id),set=el('setting'),method=el('method'),metric=el('metric');
const key=x=>[x.dataset,x.label,x.b,x.c].join('|');
for(const a of data.audit)set.add(new Option(labels[a.label]+' · '+a.b+' visits / cap '+a.c,key(a)));
for(const [k,v] of Object.entries(names))method.add(new Option(v,k));for(const [k,v] of Object.entries(metrics))metric.add(new Option(v,k));
set.value='jiaxing|extended|5|2';method.value='local2';metric.value='worst';
const pc=v=>v==null?'—':(100*v).toFixed(1)+'%';
function bar(label,value,max,act,format=pc){return '<div class="'+(act?'active':'')+'"><span>'+label+'</span><div class="track"><div class="fill" style="width:'+Math.min(100,100*(value??0)/max)+'%"></div></div><span>'+format(value)+'</span></div>'}
function update(){
const a=data.audit.find(x=>key(x)===set.value);const rows=data.summary.filter(x=>key(x)===set.value);const r=rows.find(x=>x.method===method.value);
el('cards').innerHTML=[['Evaluable weeks',r.n],['Worst retention',pc(r.worst)],['Eligible risk share',pc(r.share)],['Activity NI',pc(r.noninf)]].map(([l,v])=>'<div class="metric"><span>'+l+'</span><b>'+v+'</b></div>').join('');
el('context').textContent=(a.dataset==='jiaxing'?'Recorded termination codes, not technician-confirmed faults.':'Fixed 240-EVSE panel; observed status, not physical faults or metered electricity. Group cap is nonbinding.')+' '+a.tested+' / '+a.planned+' weeks evaluated; eligible cohort '+a.cohort_min+'–'+a.cohort_max+'.';
el('bars').innerHTML=rows.slice().sort((u,v)=>v[metric.value]-u[metric.value]).map(x=>bar(names[x.method],x[metric.value],1,x.method===method.value)).join('');
el('rows').innerHTML=Object.keys(names).map(m=>{const x=rows.find(z=>z.method===m);return '<tr'+(m===method.value?' style="background:#edf6f6"':'')+'><td>'+names[m]+'</td>'+['worst','share','weighted','noninf','turnover'].map(z=>'<td>'+pc(x[z])+'</td>').join('')+'</tr>'}).join('');
el('bounds').innerHTML=[['Uniform width',a.width],['Fixed anchor',a.anchor],['1 addition',a.k1],['2 additions',a.k2]].map(([l,v])=>bar(l,v,Math.max(a.width,1),false,z=>z.toFixed(3))).join('');
el('gate').textContent='Local 2 contraction: '+pc(a.reduction)+'. Calibrated weeks: '+a.calibrated+'; weeks with drift breaches: '+a.breach_weeks+'; individual breaches: '+a.drift_breaches+'. Certificate switches: '+a.cert_switch+'; residual switches: '+a.emp_switch+' / '+a.emp_available+'.';
const b=data.block.filter(x=>key(x)===set.value&&x.method===method.value);const pp=v=>(v*100).toFixed(2)+' pp';el('paired').innerHTML=b.length?b.map(x=>'<p>'+({worst:'Worst retention',fault_share:'Weekly share',noninferior:'Activity noninferiority'}[x.metric])+': <strong>'+pp(x.delta)+'</strong> ['+pp(x.low)+', '+pp(x.high)+']</p>').join(''):'Paired bootstrap available for maximin, risk, local, global and sticky policy comparisons.';
}
for(const x of [set,method,metric])x.addEventListener('change',update);update();
</script></body></html>"""
target.write_text(html.replace('__DATA__',data))
