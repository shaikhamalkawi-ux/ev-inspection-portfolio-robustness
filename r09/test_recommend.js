const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const dir=path.join(__dirname,'../docs/r09-files'),I=require(path.join(dir,'import.js')),P=require(path.join(dir,'recommend.js'));
const opt={budget:2,cap:1,k:1,tolerance:.1,referenceMode:'manual'};
function combos(n,b){let out=[];function loop(a,start){if(a.length===b){out.push(a.slice());return}for(let i=start;i<n;i++)loop([...a,i],i+1)}loop([],0);return out}
function independent(rows,b,c,k,tau,mode='auto'){
 const all=combos(rows.length,b).filter(ix=>new Set(ix.map(i=>rows[i].group)).size===b||c>1&&ix.every(i=>ix.filter(j=>rows[j].group===rows[i].group).length<=c));
 const score=(l,w)=>l.reduce((s,i)=>s+w[i],0),norm=w=>{let z=Math.max(...all.map(l=>score(l,w)));return w.map(v=>v/z)};
 const F=['risk','activity1','activity2'].filter(s=>rows.every(r=>r[s+'_w1']!==undefined));
 const histories=F.map(f=>[1,2,3].map(q=>rows.map(r=>+r[f+'_w'+q])));const V=histories.map(z=>z.map(norm));
 const avg=rows.map((_,i)=>V.reduce((s,v)=>s+v.reduce((a,w)=>a+w[i],0),0)/(3*F.length));
 let anchor=mode==='manual'?rows.flatMap((r,i)=>r.reference?[i]:[]):all.reduce((a,l)=>score(l,avg)>score(a,avg)+1e-10?l:a,all[0]);
 const weighted=histories.map(a=>norm(rows.map((_,i)=>(a[0][i]+2*a[1][i]+3*a[2][i])/6)));
 const base=weighted.map(w=>score(anchor,w));
 const viable=all.filter(l=>l.filter(i=>!anchor.includes(i)).length<=k&&weighted.slice(1).every((w,f)=>score(l,w)>=base[f+1]-tau-1e-10));
 return {ref:anchor.map(i=>rows[i].asset),best:Math.max(...viable.map(l=>score(l,weighted[0])-base[0]))};
}
(async()=>{
for(const name of ['practice_template','swiss_example_2025-02-03']){
 const csv=P.matrixToRows(I.csv(fs.readFileSync(path.join(dir,name+'.csv'),'utf8')));
 const x=P.matrixToRows(await I.xlsx(fs.readFileSync(path.join(dir,name+'.xlsx'))));assert.deepEqual(x,csv);
 const o=name.startsWith('practice')?opt:{budget:5,cap:2,k:2,tolerance:.1,referenceMode:'auto'};
 assert.deepEqual(P.recommend(x,o),P.recommend(csv,o));
}
let ncheck=0;
for(let seed=1;seed<=120;seed++){
 const r=Array.from({length:7},(_,i)=>({asset:'A'+i,group:'G'+Math.floor(i/2),risk_w1:1+(i*i+seed*7)%17,risk_w2:1+(i*3+seed*11)%19,risk_w3:1+(i*5+seed*13)%23,activity1_w1:1+(i*7+seed*3)%17,activity1_w2:1+(i*11+seed*5)%19,activity1_w3:1+(i*13+seed*7)%23,activity2_w1:1+(i*3+seed*7)%17,activity2_w2:1+(i*5+seed*11)%19,activity2_w3:1+(i*7+seed*13)%23}));
 for(let k=0;k<=2;k++)for(let cap of [1,2]){const options={budget:3,cap,k,tolerance:.1,referenceMode:'auto'},o=P.recommend(r,options),e=independent(r,3,cap,k,.1);assert.ok(Math.abs(o.metrics[0].predicted_gain-e.best)<1e-9,JSON.stringify({seed,k,cap,o,e}));ncheck++}
}
const x=P.matrixToRows(I.csv(fs.readFileSync(path.join(dir,'practice_template.csv'),'utf8')));assert(P.recommend(x,opt).added.length===1);
assert.throws(()=>P.recommend(x,{...opt,k:3}),/Budget/);
assert.throws(()=>P.recommend(x.map((r,i)=>i===1?{...r,asset:x[0].asset}:r),opt),/unique/);
assert.throws(()=>P.recommend(x.map((r,i)=>i===0?{...r,risk_w2:''}:r),opt),/invalid or missing/);
assert.throws(()=>P.recommend(x.map(r=>({...r,risk_w1:'0'})),opt),/zero/);
assert.throws(()=>P.recommend(x,{...opt,budget:3}),/reference/);
assert.deepEqual(P.recommend(x.map(r=>({...r,holdout:99999})),opt),P.recommend(x,opt));
const large=Array.from({length:300},(_,i)=>({asset:String(i).padStart(3,'0'),group:'group'+Math.floor(i/4),risk_w1:i+1,risk_w2:i+2,risk_w3:i+3,activity1_w1:301-i,activity1_w2:302-i,activity1_w3:303-i}));
const big=P.recommend(large,{budget:15,cap:2,k:2,tolerance:.1,referenceMode:'auto'});assert.equal(big.recommended.length,15);assert(big.added.length<=2);
console.log('PASS: '+ncheck+' exhaustive small neighborhood checks; valid and invalid imports; Excel/CSV exact equality; 300-asset stress case with '+big.neighbors_checked+' lists; target-column injection has no effect.');
})().catch(e=>{console.error(e);process.exit(1)});
