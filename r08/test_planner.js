const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.join(__dirname,'../docs/r08-files'),I=require(path.join(root,'import.js')),P=require(path.join(root,'planner.js')),C=require(path.join(root,'core.js'));
(async()=>{
let a=I.table(I.csv(fs.readFileSync(path.join(root,'template.csv'),'utf8'))), b=I.table(await I.xlsx(fs.readFileSync(path.join(root,'template.xlsx'))));assert.deepEqual(a,b);
let opt={budget:2,cap:1,k:1,tolerance:.1};let o=P.analyze(a,opt);assert.deepEqual(P.analyze(b,opt),o);assert.equal(o.activityPassed,true);assert.equal(o.metrics.length,3);assert.deepEqual(o.additions,['A02']);assert.deepEqual(o.removals,['A01']);assert.equal(o.metrics[0].reference_count,19);assert.equal(o.metrics[0].candidate_count,27);
assert.throws(()=>P.analyze(a,{...opt,k:0}),/radius/);assert.throws(()=>P.analyze(a,{...opt,budget:3}),/exactly budget/);
assert.throws(()=>P.analyze(a.map((r,i)=>i===0?{...r,asset:'A02'}:r),opt),/unique/);
assert.throws(()=>P.analyze(a.map((r,i)=>i===0?{...r,current_risk:''}:r),opt),/missing/);
assert.throws(()=>P.analyze(a.map(r=>({...r,current_risk:'0'})),opt),/Zero/);
assert.throws(()=>P.analyze(a.map((r,i)=>i===1?{...r,group:'South'}:r),opt),/cap/);
assert.throws(()=>I.table(I.csv('asset,group,historical_risk,current_risk,anchor,candidate\na,g,1,2,wrong,1')),/membership/);
assert.deepEqual(I.csv('a,b\r\n"one,two","x""y"\r\n'),[['a','b'],['one,two','x"y']]);
assert.deepEqual(I.csv('a;b\n1;2'),[['a','b'],['1','2']]);
assert.throws(()=>I.csv('a,b\n"oops'),/Unclosed/);
const cases=JSON.parse(fs.readFileSync(path.join(root,'worked_examples.json')));assert.equal(cases[0].alternative.selected_risk,32);assert.equal(cases[1].alternative.selected_risk,3854);assert.equal(cases[1].alternative.reference_replacements,3);
let checked=0;
for(let seed=0;seed<100;seed++){
 const ids=['a','b','c','d','e','f'],groups=['A','A','B','B','C','C'],hist=ids.map((_,i)=>1+(seed*7+i*3+i*i)%13),cur=ids.map((_,i)=>1+(seed*11+i*7+i*i)%17);
 const feasible=[];for(let i=0;i<6;i++)for(let j=i+1;j<6;j++)if(groups[i]!==groups[j])feasible.push([i,j]);
 const sum=(w,l)=>l.reduce((s,i)=>s+w[i],0),oracle=w=>Math.max(...feasible.map(l=>sum(w,l)));
 const h=hist.map(x=>x/oracle(hist)),t=cur.map(x=>x/oracle(cur)),d=h.map((x,i)=>x-t[i]);
 const anchor=feasible[seed%feasible.length],candidate=feasible[(seed*3)%feasible.length],ar=anchor.map(i=>ids[i]);
 for(let k=0;k<=2;k++){
 const viable=feasible.filter(l=>l.filter(i=>!anchor.includes(i)).length<=k),ex=Math.max(...viable.map(l=>sum(d,l)-sum(d,anchor)));
 const z=C.calc({ids,groups,budget:2,cap:1,k,anchor:ar,candidate:viable[0].map(i=>ids[i]),historical:hist,current:cur});
 assert.ok(Math.abs(z.local_bound-ex)<1e-10);checked++;
 }}
const large=Array.from({length:240},(_,i)=>({asset:'T'+i,group:'G'+i,historical_risk:String(i+1),current_risk:String(240-i),anchor:i<5,candidate:i<4||i===5}));
assert.equal(P.analyze(large,{budget:5,cap:2,k:2,tolerance:.1}).metrics[0].additions,1);
console.log('PASS: CSV and XLSX identical, validated list input and risk/2 activities, 300 exhaustive localized-support checks, 240-asset browser core, archived examples.');
})().catch(e=>{console.error(e);process.exit(1)});
