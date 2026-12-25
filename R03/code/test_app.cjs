const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const docs=process.argv[2]||path.join(__dirname,'../docs');
const el={};for(const id of ['track','period','budget','cap','threshold','warning','cards','decision','reveal','revealed','comparison','coverage'])el[id]={value:id==='threshold'?'1.0':'',innerHTML:'',textContent:'',hidden:false,addEventListener(){}};
const context=vm.createContext({document:{getElementById:id=>el[id]},console});
vm.runInContext(fs.readFileSync(path.join(docs,'r03_data.js'),'utf8'),context);
const html=fs.readFileSync(path.join(docs,'index.html'),'utf8');const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];assert.equal(scripts.length,1);vm.runInContext(scripts[0][1],context);
const records=vm.runInContext('R03.records',context);let count=0,failures=0;
function fmt(x){return (100*x).toFixed(2)+'%'}
for(const r of records)for(const t of ['0.75','1.0','1.25']){
  el.track.value=r.track;el.period.value=r.quarter;el.budget.value=String(r.budget);el.cap.value=String(r.cap);el.threshold.value=t;
  vm.runInContext('revealed=false;render()',context);
  assert(el.revealed.hidden);const method=r.methods['switch_'+t];
  assert(el.decision.innerHTML.includes(String(r.budget)+' units'));
  assert(el.cards.innerHTML.includes(method.selected));
  if(method.empirical_bound!==null)assert(el.cards.innerHTML.includes(fmt(method.empirical_bound)));
  const old=el.decision.innerHTML;
  vm.runInContext('revealed=true;render()',context);
  assert(!el.revealed.hidden);assert.equal(el.decision.innerHTML,old);assert(el.comparison.innerHTML.includes(fmt(method.worst)));
  assert(el.comparison.innerHTML.includes(fmt(1-method.worst)));
  if(method.empirical_failure){assert(el.comparison.innerHTML.includes('bound violated'));failures++}
  assert(!el.comparison.innerHTML.includes('NaN'));count++;
}
el.cap.value='999';vm.runInContext('render()',context);assert.equal(el.warning.textContent,'No feasible monitored design.');
console.log(JSON.stringify({records:records.length,threshold_views_checked:count,empirical_failure_views:failures,infeasible_edge:'PASS',holdout_visibility:'PASS',decision_unchanged_on_reveal:'PASS'}));
