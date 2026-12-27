"use strict";
const $=id=>document.getElementById(id),H=R08Import.headers,body=$('rows');
const names=['Asset','Group','Historical risk','Current risk','Existing list','Proposed list','Historical activity 1','Current activity 1','Historical activity 2','Current activity 2'];
let showOptional=false;
const blank=()=>Object.fromEntries(H.map((x,i)=>[x,i===4||i===5?false:'']));
const sample=[
 ['A01','North',12,8,true,false,15,13,20,18],['A02','North',7,16,false,true,14,17,18,22],['A03','South',9,11,true,true,19,20,25,26],['A04','South',3,4,false,false,8,7,11,10],['A05','West',2,5,false,false,6,9,11,12]];
const percent=x=>(100*x).toFixed(1)+'%',pp=x=>(x>=-1e-10?'+':'')+(100*x).toFixed(1)+' pp',num=x=>Number(x).toLocaleString('en-US',{maximumFractionDigits:3});
function node(tag,t,cl){const el=document.createElement(tag);if(t!==undefined)el.textContent=t;if(cl)el.className=cl;return el}
function rows(){return [...body.rows].map(tr=>Object.fromEntries(H.map((key,i)=>{let x=tr.cells[i].firstElementChild;return [key,x.type==='checkbox'?x.checked:x.value]})))}
function toggle(){document.querySelectorAll('.optional').forEach(el=>el.classList.toggle('hidden',!showOptional));$('activity').textContent=showOptional?'Hide activity columns':'Show activity columns';$('activity').setAttribute('aria-expanded',String(showOptional))}
function clearResult(){$('result').classList.add('hidden');$('error').textContent=''}
function draw(data){
 body.replaceChildren();const tr=node('tr');H.forEach((key,i)=>{let th=node('th',names[i],i>=6?'optional':'');tr.append(th)});tr.append(node('th','Remove'));$('head').replaceChildren(tr);
 data.forEach(r=>{const tr=node('tr');H.forEach((key,i)=>{const td=node('td',undefined,i>=6?'optional':'');const inp=node('input');inp.type=i===4||i===5?'checkbox':'text';inp.setAttribute('aria-label',names[i]);if(inp.type==='checkbox')inp.checked=!!r[key];else{inp.value=r[key]??'';if(i>=2)inp.inputMode='decimal'}inp.addEventListener('input',clearResult);td.append(inp);tr.append(td)});let td=node('td'),del=node('button','×');del.setAttribute('aria-label','Remove asset');del.onclick=()=>{tr.remove();clearResult()};td.append(del);tr.append(td);body.append(tr)});toggle();clearResult()
}
function demo(){showOptional=true;draw(sample.map(r=>Object.fromEntries(H.map((h,i)=>[h,r[i]]))));$('budget').value=2;$('cap').value=1;$('radius').value=1;$('tolerance').value=10;$('importStatus').textContent='Practice data: hypothetical assets, not the China or Swiss records.'}
$('add').onclick=()=>{const r=rows();if(r.length>=300){$('error').textContent='Limit of 300 assets.';return}r.push(blank());draw(r)};
$('activity').onclick=()=>{showOptional=!showOptional;toggle()};
$('demo').onclick=demo;
for(let id of ['budget','cap','radius','tolerance'])$(id).oninput=clearResult;
$('file').onchange=async()=>{let f=$('file').files[0];if(!f)return;try{let rr=await R08Import.file(f);showOptional=rr.some(r=>H.slice(6).some(h=>r[h]!==''));draw(rr);$('importStatus').className='status';$('importStatus').textContent='Imported '+rr.length+' assets. Confirm the budget, group cap and allowed replacements before comparing.'}catch(e){$('importStatus').className='status error';$('importStatus').textContent=e.message}finally{$('file').value=''}};
$('export').onclick=()=>{const quote=v=>'"'+String(v===true?1:v===false?0:v??'').replaceAll('"','""')+'"';let csv=[H.join(','),...rows().map(r=>H.map(h=>quote((h==='asset'||h==='group')&&/^[=+@-]/.test(String(r[h]))?"'"+r[h]:r[h])).join(','))].join('\r\n');let u=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));const a=node('a');a.href=u;a.download='inspection-table.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};
$('run').onclick=()=>{clearResult();try{
 let get=id=>$(id).value.trim()===''?NaN:Number($(id).value);
 let result=R08Planner.analyze(rows(),{budget:get('budget'),cap:get('cap'),k:get('radius'),tolerance:get('tolerance')/100});
 let out=$('result');out.replaceChildren(node('div',result.result,'resulthead'));
 out.append(node('p','Replace: '+(result.removals.join(', ')||'none')+' → '+(result.additions.join(', ')||'none')));
 out.append(node('p',result.activityPassed===null?'Service impact not assessed.':result.activityPassed?'All supplied activity measures meet the chosen observed tolerance.':'At least one supplied activity measure falls below the chosen observed tolerance.'));
 let tbl=node('table'),thead=node('thead'),tr=node('tr');
 ['Measure','Existing list','Proposed list','Observed retention gain','Exact local drift bound','Conditional lower gain'].forEach(h=>tr.append(node('th',h)));thead.append(tr);tbl.append(thead);let tb=node('tbody');
 for(let m of result.metrics){let tr=node('tr');[m.name,num(m.reference_count),num(m.candidate_count),pp(m.observed_gain),percent(m.local_bound),pp(m.conditional_lower_bound)].forEach(v=>tr.append(node('td',v)));tb.append(tr)}tbl.append(tb);let scroll=node('div',undefined,'scroll');scroll.append(tbl);out.append(scroll);out.append(node('p',result.note,'note'));out.classList.remove('hidden');
 }catch(e){$('error').textContent=e.message}};
function renderCases(cases){let host=$('cases');host.replaceChildren();for(let c of cases){const cn=c.dataset==='jiaxing',a=c.reference,b=c.alternative;const div=node('article',undefined,'case');div.append(node('h3',cn?'Jiaxing, China':'Swiss EVSE panel'),node('div',c.week+' · '+a.cohort+' eligible · '+a.b+' visits','meta'));let dl=node('dl');
 for(let [label,value] of [['Compare',cn?'Mean → Local 2':'Mean → Maximin'],['Replacements',num(b.reference_replacements)],['Recorded '+(cn?'events':'outage slots'),num(a.selected_risk)+' → '+num(b.selected_risk)],['Eligible risk share',percent(a.fault_share)+' → '+percent(b.fault_share)],['Worst retention',percent(a.worst)+' → '+percent(b.worst)],['Activity retention',percent(a.activity)+' → '+percent(b.activity)]]){dl.append(node('dt',label),node('dd',value))}
 if(cn)dl.append(node('dt','Session retention'),node('dd',percent(a.second_activity)+' → '+percent(b.second_activity)));
 div.append(dl,node('p',cn?'Two list replacements cover 15 more recorded events and improve both activity measures in this observed week.':'Three replacements improve balance, but cover 3,608 fewer outage slots. Retain the reference if the outage burden or a two-replacement cap is decisive.'));host.append(div)}}
fetch('r08-files/worked_examples.json').then(r=>{if(!r.ok)throw Error('Unavailable');return r.json()}).then(renderCases).catch(()=>{$('cases').textContent='Case summaries unavailable. See the linked GitHub worked_examples.csv.'});
demo();
