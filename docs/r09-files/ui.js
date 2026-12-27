"use strict";
const $=id=>document.getElementById(id),H=R09Recommend.HEAD,body=$('rows');
const labels=['Asset','Group','Risk W1','Risk W2','Risk W3','Activity 1 W1','Activity 1 W2','Activity 1 W3','Activity 2 W1','Activity 2 W2','Activity 2 W3','Existing list'];
let showSecond=false,last=null;
const node=(t,s,cl)=>{const a=document.createElement(t);if(s!==undefined)a.textContent=s;if(cl)a.className=cl;return a};
const num=x=>Number(x).toLocaleString('en-US',{maximumFractionDigits:2});
const pp=x=>(x>=-1e-10?'+':'')+(100*x).toFixed(2)+' pp';
const blank=()=>Object.fromEntries(H.map(h=>[h,'']));
const demo=[
['A01','North',3,4,5,20,19,18,0],['A02','North',7,9,12,19,19,19,1],['A03','South',6,7,10,22,21,23,1],['A04','South',12,8,13,10,8,9,0],['A05','West',14,16,20,18,19,22,0]];
function read(){return [...body.rows].map(tr=>Object.fromEntries(H.map((key,i)=>{const x=tr.cells[i].firstElementChild;return [key,x.type==='checkbox'?(x.checked?'1':'0'):x.value]})))}
function clear(){last=null;$('result').classList.add('hidden');$('save').disabled=true;$('error').textContent=''}
function toggle(){
 document.querySelectorAll('.activity2').forEach(e=>e.classList.toggle('hidden',!showSecond));
 document.querySelectorAll('.reference').forEach(e=>e.classList.toggle('hidden',$('refmode').value!=='manual'));
 $('activity').textContent=showSecond?'Hide second activity':'Show second activity';
}
function draw(data){
 body.replaceChildren();const tr=node('tr');H.forEach((key,i)=>tr.append(node('th',labels[i],i>=8&&i<=10?'activity2':i===11?'reference':'')));tr.append(node('th','Remove'));$('head').replaceChildren(tr);
 data.forEach(r=>{const t=node('tr');H.forEach((key,i)=>{const td=node('td',undefined,i>=8&&i<=10?'activity2':i===11?'reference':'');const inp=node('input');inp.type=i===11?'checkbox':'text';inp.setAttribute('aria-label',labels[i]);if(i===11)inp.checked=['1','true','yes','y','x'].includes(String(r[key]??'').toLowerCase());else{inp.value=r[key]??'';if(i>=2)inp.inputMode='decimal'}inp.addEventListener('input',clear);td.append(inp);t.append(td)});const td=node('td'),b=node('button','×');b.setAttribute('aria-label','Remove asset');b.onclick=()=>{t.remove();clear()};td.append(b);t.append(td);body.append(t)});toggle();clear()
}
function status(s,bad=false){$('status').className=bad?'status error':'status';$('status').textContent=s}
function practice(){showSecond=false;$('budget').value=2;$('cap').value=1;$('radius').value=1;$('tau').value=10;$('refmode').value='manual';const data=demo.map(x=>({asset:x[0],group:x[1],risk_w1:x[2],risk_w2:x[3],risk_w3:x[4],activity1_w1:x[5],activity1_w2:x[6],activity1_w3:x[7],reference:x[8]}));draw(data);status('Illustrative practice data (not study records).')}
async function loadSwiss(manual){try{let file=manual?'swiss_example_activity_reference_2025-02-03.csv':'swiss_example_2025-02-03.csv',r=await fetch('r09-files/'+file);if(!r.ok)throw Error('Could not load published research file.');const z=R09Recommend.matrixToRows(R08Import.csv(await r.text()));$('budget').value=5;$('cap').value=2;$('radius').value=2;$('tau').value=10;$('refmode').value=manual?'manual':'auto';showSecond=false;draw(z);status('205 actual eligible Swiss units, three completed weeks. '+(manual?'Activity-first reference constructed from history.':'Automatic balanced reference.'));$('planner').scrollIntoView({behavior:'smooth'});}catch(e){status(e.message,true)}}
$('loadSwiss').onclick=()=>loadSwiss(false);$('loadSwissActivity').onclick=()=>loadSwiss(true);$('practice').onclick=practice;
$('refmode').onchange=()=>{toggle();clear()};for(let id of ['budget','cap','radius','tau'])$(id).oninput=clear;
$('activity').onclick=()=>{showSecond=!showSecond;toggle();if(!showSecond)status('Hidden activity fields remain part of the model until cleared.');}
$('add').onclick=()=>{let r=read();if(r.length>=300){status('Limit of 300 assets.',true);return}r.push(blank());draw(r)};
$('file').onchange=async()=>{let f=$('file').files[0];if(!f)return;try{if(f.size>5*1024*1024)throw Error('File limit is 5 MB.');let m=/\.xlsx$/i.test(f.name)?await R08Import.xlsx(await f.arrayBuffer()):/\.csv$/i.test(f.name)?R08Import.csv(await f.text()):null;if(!m)throw Error('Use .xlsx or .csv.');let data=R09Recommend.matrixToRows(m);showSecond=data.some(r=>H.slice(8,11).some(k=>r[k]!==''));$('refmode').value=data.some(r=>['1','true','yes','y','x'].includes(String(r.reference??'').toLowerCase()))?'manual':'auto';draw(data);status('Imported '+data.length+' rows. Reference mode: '+($('refmode').value==='manual'?'marked existing list':'automatic balanced list')+'. Confirm visit rules.');}catch(e){status(e.message,true)}finally{$('file').value=''}};
function csvDownload(name,cols,rows){const quote=v=>{let s=String(v??'');if(/^[=+@-]/.test(s)&&!/^-?\d+(?:\.\d+)?$/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};let u=URL.createObjectURL(new Blob([[cols.join(','),...rows.map(r=>cols.map(k=>quote(r[k])).join(','))].join('\r\n')],{type:'text/csv;charset=utf-8'}));const a=node('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
$('exportInputs').onclick=()=>csvDownload('inspection-history.csv',H,read());
$('save').onclick=()=>{if(last)csvDownload('proposed-inspections.csv',['asset','group','status','risk_w1','risk_w2','risk_w3','weighted_risk'],last.selected.map(r=>({...r,risk_w1:r.history_risk[0],risk_w2:r.history_risk[1],risk_w3:r.history_risk[2]})))};
function table(cols,rows){let div=node('div',undefined,'scroll'),t=node('table'),head=node('thead'),tr=node('tr');cols.forEach(x=>tr.append(node('th',x)));head.append(tr);t.append(head);let tb=node('tbody');rows.forEach(row=>{let tr=node('tr');row.forEach(v=>tr.append(node('td',String(v))));tb.append(tr)});t.append(tb);div.append(t);return div}
$('run').onclick=()=>{clear();try{
 let get=id=>$(id).value.trim()===''?NaN:Number($(id).value);
 let r=R09Recommend.recommend(read(),{budget:get('budget'),cap:get('cap'),k:get('radius'),tolerance:get('tau')/100,referenceMode:$('refmode').value});last=r;
 let out=$('result');out.replaceChildren(node('div',r.verdict,'result-head'),node('p',r.service_status));const cards=node('div',undefined,'cards');
 for(const [k,v] of [['Visits',String(r.recommended.length)],['New units',String(r.added.length)],['Forecast risk gain',pp(r.metrics[0].predicted_gain)],['Candidate lists examined',num(r.neighbors_checked)]]){let d=node('div',k);d.append(node('strong',v));cards.append(d)}out.append(cards);
 out.append(node('p','Remove: '+(r.removed.join(', ')||'None')+' | Add: '+(r.added.join(', ')||'None')));
 out.append(node('h3','Forecast comparison'),table(['Measure','Reference weighted count','Proposed weighted count','Predicted retention gain','Lowest historical paired gain'],r.metrics.map(m=>[m.metric,num(m.reference_predicted_raw),num(m.candidate_predicted_raw),pp(m.predicted_gain),pp(m.lowest_history_gain)])));
 out.append(node('h3','Proposed inspection list'),table(['Asset','Group','Action','Risk W1','Risk W2','Risk W3','Weighted risk score'],r.selected.map(m=>[m.asset,m.group,m.status,...m.history_risk.map(num),num(m.weighted_risk)])));
 out.append(node('p','A positive forecast gain is not a guarantee. The last column in the comparison summarizes the lowest paired gain across past weeks only. Do not treat it as a future confidence bound.','note'));
 out.classList.remove('hidden');$('save').disabled=false;
 }catch(e){$('error').textContent=e.message}};
practice();
