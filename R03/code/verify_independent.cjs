// Independent implementation in JavaScript, using exported aggregate and result CSVs only.
const fs=require('fs'),path=require('path'),assert=require('assert');
const root=process.argv[2];if(!root)throw Error('Usage: node verify_independent.cjs RESULTS');
function csv(name){let [head,...lines]=fs.readFileSync(path.join(root,name),'utf8').trimEnd().split(/\r?\n/);const keys=head.split(',');return lines.map(l=>{const fields=l.split(',');assert.equal(fields.length,keys.length,name);return Object.fromEntries(keys.map((k,i)=>[k,fields[i]]));});}
const key=(...x)=>x.join('|');
function group(rows,fn){const m=new Map();for(const r of rows){let k=fn(r);if(!m.has(k))m.set(k,[]);m.get(k).push(r)}return m;}
const ag=group(csv('aggregates.csv'),r=>key(r.city,r.quarter)),met=group(csv('metrics.csv'),r=>key(r.city,r.quarter,r.budget,r.cap)),pf=group(csv('portfolios.csv'),r=>key(r.city,r.quarter,r.budget,r.cap,r.method)),fam=group(csv('families.csv'),r=>key(r.city,r.quarter,r.budget,r.cap,r.method)),dr=group(csv('drift.csv'),r=>key(r.city,r.quarter,r.budget,r.cap));
function top(v,g,b,c){const groups=group(v.map((x,i)=>({x,g:g[i]})),r=>r.g);let candidate=[];for(let zz of groups.values())candidate.push(...zz.map(r=>r.x).sort((x,y)=>y-x).slice(0,c));return candidate.sort((x,y)=>y-x).slice(0,b).reduce((x,y)=>x+y,0);}
const add=(a,b)=>a+b, min=a=>Math.min(...a), max=a=>Math.max(...a);
function rho(v,idx){return v[0].map((_,j)=>idx.map(i=>v[i][j]).reduce(add,0))}
function close(a,b){assert(Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<2e-6,JSON.stringify([a,b]));}
function feasible(idx,g,c){return max([...group(idx,i=>g[i]).values()].map(x=>x.length))<=c}
function combinations(n,b,fn,start=0,arr=[]){if(arr.length===b){fn(arr);return}for(let i=start;i<=n-(b-arr.length);i++)combinations(n,b,fn,i+1,arr.concat(i))}
function nchoose(n,b){let x=1;for(let i=1;i<=b;i++)x=x*(n-i+1)/i;return x}
const checks={policy_feasibility:0,oracle_and_retention:0,exact_bound:0,empirical_bound:0,past_only_calibration:0,exhaustive_real_maximin:0,exhaustive_synthetic:0,coverage_split:0};
const plus={mean_and_nominal_optimality:0,switch_selection:0,exact_bound_failures:0,empirical_failure_flags:0};
const history=new Map();
for(const [k,mm] of [...met.entries()].sort((a,b)=>a[0].localeCompare(b[0]))){
 const [city,q,bs,cs]=k.split('|'),b=+bs,c=+cs,a=ag.get(key(city,q)),ids=[...new Set(a.map(r=>r.unit))].sort(),ts=[...new Set(a.map(r=>r.scenario_quarter))].sort(),pmap=new Map(a.map(r=>[key(r.unit,r.scenario_quarter),r]));assert(ts.length===5&&ts[4]===q);checks.coverage_split++;
 const g=ids.map(i=>pmap.get(key(i,ts[0])).group), u=ids.map(i=>ts.flatMap(t=>{const r=pmap.get(key(i,t));return [+r.kwh,+r.count]}));
 const o=u[0].map((_,j)=>top(u.map(r=>r[j]),g,b,c)),ou=u[0].map((_,j)=>top(u.map(r=>r[j]),g,b,b)),v=u.map(row=>row.map((x,j)=>x/o[j]));
 const D=Array.from({length:4},(_,j)=>[0,1].map(f=>top(v.map(r=>r[2*j+f]-r[8+f]),g,b,c)));
 const hk=key(city,b,c);let hist=history.get(hk)||[], H=hist.length>=2?Array.from({length:4},(_,j)=>[0,1].map(f=>max(hist.map(x=>x.D[j][f])))):null;
 const dd=dr.get(k);
 for(let j=0;j<4;j++)for(let f=0;f<2;f++){let z=dd.find(r=>+r.lag===4-j&&r.family===['kWh','positive_records'][f]);close(+z.actual_delta,D[j][f]);assert.equal(+z.calibration_n,hist.length);if(H){close(+z.empirical_delta,H[j][f]);assert(z.last_calibration_quarter<q)}else assert.equal(z.empirical_delta,'');checks.past_only_calibration++}
 const getix=method=>pf.get(key(k,method)).map(r=>ids.indexOf(r.unit));
 const mean=getix('mean'),nom=getix('nominal'),rob=getix('maximin');
 const mr=rho(v,mean).slice(0,8).reduce(add,0)/8;close(mr,top(v.map(r=>r.slice(0,8).reduce(add,0)/8),g,b,c));close(rho(u,nom)[6],top(u.map(r=>r[6]),g,b,c));plus.mean_and_nominal_optimality+=2;
 const bound=(r,d,f,m=1)=>Math.max(0,...d.map((z,j)=>r[2*j+f]-m*z[f]));
 for(const r of mm){
  if(r.method==='random100')continue;
  const idx=getix(r.method);assert(new Set(idx).size===b&&idx.every(i=>i>=0)&&feasible(idx,g,c));checks.policy_feasibility++;
  const rr=rho(v,idx),raw=rho(u,idx),famrows=fam.get(key(k,r.method));close(+r.worst,min(rr.slice(8)));close(+r.mean,(rr[8]+rr[9])/2);close(+r.unrestricted_worst,min([raw[8]/ou[8],raw[9]/ou[9]]));
  for(let f=0;f<2;f++){const z=famrows.find(x=>x.family===['kWh','positive_records'][f]);close(+z.oracle,o[8+f]);close(+z.unrestricted_oracle,ou[8+f]);close(+z.utility,raw[8+f]);close(+z.actual,rr[8+f]);checks.oracle_and_retention++;
  const B=bound(rr,D,f);close(B,+z.exact_bound);assert(B<=rr[8+f]+1e-8);checks.exact_bound++;
  if(H&&r.method.startsWith('switch')){const mult=+r.method.split('_')[1];const est=bound(rr,H,f,mult);close(est,+z.empirical_bound);checks.empirical_bound++;assert.equal(z.empirical_failure,String(est>rr[8+f]+1e-8?'True':'False'));plus.empirical_failure_flags++}
  }
  if(r.method.startsWith('switch')){let choice=mean;if(H){const mult=+r.method.split('_')[1],lb=i=>min([0,1].map(f=>bound(rho(v,i),H,f,mult)));if(lb(rob)>lb(mean)+1e-8)choice=rob;}assert.equal([...idx].sort().join(),[...choice].sort().join());plus.switch_selection++}
  if(r.method==='maximin'&&nchoose(ids.length,b)<=10000&&checks.exhaustive_real_maximin<40){let best=-1;combinations(ids.length,b,i=>{if(feasible(i,g,c))best=Math.max(best,min(rho(v,i).slice(0,8)))});close(best,min(rr.slice(0,8)));checks.exhaustive_real_maximin++}
 }
 hist.push({q,D});history.set(hk,hist);
}
let seed=91803;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed+1)/4294967297;}
for(let k=0;k<60;k++){let g=[0,0,1,1,2,2,3,3],b=3,c=1+k%2,u=Array.from({length:8},()=>Array.from({length:5},()=>20*rnd()));let o=u[0].map((_,j)=>top(u.map(r=>r[j]),g,b,c)),v=u.map(r=>r.map((x,j)=>x/o[j]));let X=[];combinations(8,b,i=>{if(feasible(i,g,c))X.push(i)});for(let j=0;j<4;j++){let d=top(v.map(r=>r[j]-r[4]),g,b,c);close(d,max(X.map(i=>rho(v,i)[j]-rho(v,i)[4])));for(let i of X){let r=rho(v,i);assert(r[4]+1e-10>=r[j]-d);checks.exhaustive_synthetic++}}}
fs.writeFileSync(path.join(root,'independent_qa_node.json'),JSON.stringify(checks,null,2));fs.writeFileSync(path.join(root,'decision_node_qa.json'),JSON.stringify(plus,null,2));if(!fs.existsSync(path.join(root,'independent_qa.json')))fs.writeFileSync(path.join(root,'independent_qa.json'),JSON.stringify(checks,null,2));
console.log(root,checks,plus);
