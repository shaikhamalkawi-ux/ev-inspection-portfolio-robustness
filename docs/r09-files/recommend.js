(function(root){
"use strict";
const EPS=1e-10,H=3,HEAD=['asset','group','risk_w1','risk_w2','risk_w3','activity1_w1','activity1_w2','activity1_w3','activity2_w1','activity2_w2','activity2_w3','reference'];
const fail=x=>{throw Error(x)},sum=a=>a.reduce((t,v)=>t+v,0),cmp=(a,b)=>a<b?-1:a>b?1:0;
function matrixToRows(m){
 const arr=m.filter(r=>r.some(x=>String(x??'').trim()!==''));
 if(arr.length<2||arr.length>301)fail('Provide a header and 1–300 asset rows.');
 const hdr=arr[0].map(x=>String(x??'').trim().toLowerCase()),loc=HEAD.map(x=>hdr.indexOf(x));
 if(loc.slice(0,5).some(x=>x<0))fail('Required headers: '+HEAD.slice(0,5).join(', '));
 if(new Set(hdr.filter(Boolean)).size!==hdr.filter(Boolean).length)fail('Duplicate header.');
 for(const start of [5,8])if(loc.slice(start,start+3).some(x=>x>=0)&&loc.slice(start,start+3).some(x=>x<0))fail('Optional activity measures require all three weekly columns.');
 return arr.slice(1).map(r=>Object.fromEntries(HEAD.map((x,i)=>[x,loc[i]<0?'':String(r[loc[i]]??'').trim()])));
}
function oracle(weights,group,b,c){const ix=weights.map((_,i)=>i).sort((i,j)=>weights[j]-weights[i]||i-j),counts=new Map(),out=[];for(const i of ix){const g=group[i],v=counts.get(g)||0;if(v<c){out.push(i);counts.set(g,v+1);if(out.length===b)break}}if(out.length!==b)fail('Visit budget is infeasible under the group cap.');return out.sort((a,b)=>a-b)}
function normalized(w,groups,b,c){const max=sum(oracle(w,groups,b,c).map(i=>w[i]));if(!(max>0)||!Number.isFinite(max))fail('A supplied metric has zero or nonfinite feasible total in at least one historical week. Check the data.');return w.map(v=>v/max)}
function validFlag(str){str=String(str??'').trim().toLowerCase();if(['1','true','yes','y','x'].includes(str))return true;if(['0','false','no','n',''].includes(str))return false;fail('Reference membership must be 1/0 or yes/no.')}
function recommend(input,opt){
 if(!Array.isArray(input)||!input.length||input.length>300)fail('Use 1–300 assets.');
 const {budget:b,cap:c,k,tolerance:tau,referenceMode='auto'}=opt;
 if(!Number.isInteger(b)||b<1||b>15||!Number.isInteger(c)||c<1||!Number.isInteger(k)||k<0||k>Math.min(2,b)||!Number.isFinite(tau)||tau<0||tau>1||!['auto','manual'].includes(referenceMode))fail('Budget 1–15, positive group cap, 0–2 replacements (no more than budget), and tolerance 0–100%.');
 const rows=input.map(r=>({...r,asset:String(r.asset??'').trim(),group:String(r.group??'').trim()})).sort((a,b)=>cmp(a.asset,b.asset));
 const ids=rows.map(r=>r.asset),group=rows.map(r=>r.group);
 if(ids.some(x=>!x)||group.some(x=>!x)||new Set(ids).size!==ids.length)fail('Asset identifiers must be unique and asset/group values nonempty.');
 let metrics=[];
 for(const [name,pre] of [['Recorded risk','risk'],['Activity 1','activity1'],['Activity 2','activity2']]){
  let keys=[1,2,3].map(q=>pre+'_w'+q);if(pre!=='risk'&&rows.every(r=>keys.every(key=>String(r[key]??'').trim()==='')))continue;
  let hist=keys.map(key=>rows.map((r,i)=>{let v=String(r[key]??'').trim();let z=Number(v);if(v===''||!Number.isFinite(z)||z<0)fail(name+': invalid or missing nonnegative score for '+ids[i]+'.');return z}));
  let norms=hist.map(w=>normalized(w,group,b,c));
  let prediction=hist[0].map((x,i)=>(x+2*hist[1][i]+3*hist[2][i])/6);
  metrics.push({name,pre,hist,norms,prediction,v:normalized(prediction,group,b,c)});
 }
 const m=metrics.length,n=ids.length,mean=ids.map((_,i)=>sum(metrics.slice(1).concat(metrics[0]).flatMap(z=>z.norms.map(v=>v[i])))/(m*H));
 const anchor=referenceMode==='auto'?oracle(mean,group,b,c):rows.flatMap((r,i)=>validFlag(r.reference)?[i]:[]);
 if(anchor.length!==b)fail('Manual reference must contain exactly the visit budget.');
 const counts=new Map();for(const i of anchor){const g=group[i],t=(counts.get(g)||0)+1;if(t>c)fail('Manual reference violates the group cap.');counts.set(g,t)}
 const old=new Set(anchor),fresh=ids.flatMap((_,i)=>old.has(i)?[]:[i]),V=metrics.map(z=>z.v),base=V.map(w=>sum(anchor.map(i=>w[i])));
 let bestGain=0,bestR=[],bestA=[],checked=1,feasible=1;
 // Enumerate complete radius 0,1,2 neighborhoods. No target-week outcomes appear anywhere.
 function consider(r1,r2,a1,a2,h){
  checked++;
  const g1=group[a1],g2=h===2?group[a2]:null,rg1=group[r1],rg2=h===2?group[r2]:null;
  const count=(g)=>(counts.get(g)||0)+(g1===g?1:0)+(h===2&&g2===g?1:0)-(rg1===g?1:0)-(h===2&&rg2===g?1:0);
  if(count(g1)>c||(h===2&&g2!==g1&&count(g2)>c))return;
  for(let f=1;f<m;f++){let w=V[f],d=w[a1]-w[r1]+(h===2?w[a2]-w[r2]:0);if(d< -tau-EPS)return}
  feasible++;let w=V[0],gain=w[a1]-w[r1]+(h===2?w[a2]-w[r2]:0);
  // Stable input order and first tie, preferring fewer changes and retaining reference for no gain.
  if(gain>bestGain+EPS){bestGain=gain;bestR=h===2?[r1,r2]:[r1];bestA=h===2?[a1,a2]:[a1]}
 }
 if(k>=1)for(const r of anchor)for(const a of fresh)consider(r,-1,a,-1,1);
 if(k>=2)for(let i=0;i<anchor.length;i++)for(let j=i+1;j<anchor.length;j++)for(let p=0;p<fresh.length;p++)for(let q=p+1;q<fresh.length;q++)consider(anchor[i],anchor[j],fresh[p],fresh[q],2);
 const newset=new Set(bestA),rem=new Set(bestR),selected=anchor.filter(i=>!rem.has(i)).concat(bestA).sort((a,b)=>a-b);
 const results=metrics.map((z,f)=>{
  const predicted=base[f],candidate=sum(selected.map(i=>z.v[i])),past=z.norms.map(w=>sum(selected.map(i=>w[i]))-sum(anchor.map(i=>w[i])));
  return {metric:z.name,reference_predicted_raw:sum(anchor.map(i=>z.prediction[i])),candidate_predicted_raw:sum(selected.map(i=>z.prediction[i])),reference_retention:predicted,candidate_retention:candidate,predicted_gain:candidate-predicted,historical_gain:past,lowest_history_gain:Math.min(...past)};
 });
 const item=ix=>({asset:ids[ix],group:group[ix],status:newset.has(ix)?'Add':'Retain',history_risk:metrics[0].hist.map(w=>w[ix]),weighted_risk:metrics[0].prediction[ix]});
 return {reference:anchor.map(i=>ids[i]),recommended:selected.map(i=>ids[i]),selected:selected.map(item),added:bestA.map(i=>ids[i]),removed:bestR.map(i=>ids[i]),metrics:results,neighbors_checked:checked,activity_feasible:feasible,verdict:bestA.length?'Review candidate: higher historical forecast score within selected constraints':'Retain reference: no positive forecast gain within selected constraints',reference_mode:referenceMode,service_status:m===1?'No activity measure supplied; service impact not constrained.':'Predicted activity loss constrained; later results may differ.'};
}
const api={HEAD,matrixToRows,recommend,oracle,normalized};if(typeof module!=='undefined')module.exports=api;else root.R09Recommend=api;
})(typeof window!=='undefined'?window:this);
