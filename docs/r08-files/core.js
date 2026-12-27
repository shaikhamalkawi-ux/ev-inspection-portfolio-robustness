/* Domain-neutral exact discrete support algorithm, R08: browser limits expanded to 300 assets. No external calls. */
(function(root){
"use strict";
const sum=(a)=>a.reduce((s,x)=>s+x,0);
function fail(msg){throw new Error(msg)}
function calc(a){
  const {ids,groups,budget:b,cap:c,k}=a;
  if(!Array.isArray(ids)||!Array.isArray(groups)||ids.length===0||ids.length!==groups.length||ids.length>300)fail("Use 1–300 items, each with one group.");
  if([...ids,...groups].some(v=>typeof v!=="string"||!v.trim())||new Set(ids).size!==ids.length)fail("IDs must be unique; IDs and groups must be nonempty text.");
  if(!Number.isInteger(b)||!Number.isInteger(c)||b<1||b>15||c<1||!Number.isInteger(k)||k<0||k>b)fail("Budget 1–15, cap positive, and integer radius 0–budget are required.");
  const grouped=new Map();groups.forEach((g,i)=>{if(!grouped.has(g))grouped.set(g,[]);grouped.get(g).push(i)});
  if(sum([...grouped.values()].map(g=>Math.min(c,g.length)))<b)fail("Budget is infeasible under the group cap.");
  const idx=new Map(ids.map((v,i)=>[v,i]));
  function list(l){if(!Array.isArray(l)||l.length!==b||new Set(l).size!==b||l.some(v=>!idx.has(v)))fail("Anchor and candidate must each contain exactly budget unique known IDs.");
    const x=l.map(v=>idx.get(v)).sort((a,b)=>a-b);const counts=new Map();for(const i of x){counts.set(groups[i],(counts.get(groups[i])||0)+1);if(counts.get(groups[i])>c)fail("Anchor/candidate violates group cap.")}return x}
  const y=list(a.anchor),x=list(a.candidate),old=new Set(y),adds=x.filter(i=>!old.has(i)).length;
  if(adds>k)fail("Candidate exceeds the replacement radius.");
  function oracle(w){const count=new Map();let selected=[];for(const i of ids.map((_,i)=>i).sort((i,j)=>w[j]-w[i]||i-j)){const g=groups[i];if((count.get(g)||0)<c){selected.push(i);count.set(g,(count.get(g)||0)+1);if(selected.length===b)break}}return sum(selected.map(i=>w[i]))}
  function normalize(w){if(!Array.isArray(w)||w.length!==ids.length||w.some(v=>typeof v!=="number"||!Number.isFinite(v)||v<0))fail("Use finite nonnegative historical and current scores for each item.");
    const M=oracle(w);if(!(M>0)||!Number.isFinite(M))fail("Zero/nonfinite oracle: normalized retention is undefined.");return w.map(v=>v/M)}
  const h=normalize(a.historical),t=normalize(a.current),w=h.map((v,i)=>v-t[i]),base=sum(y.map(i=>w[i]));
  // DP over grouped old/new counts. Witnesses are retained as arrays (small browser cases).
  let dp=new Map([["0,0",{p:0,h:0,val:0,ix:[]}]]);
  for(const z of grouped.values()){
    const oldz=z.filter(i=>old.has(i)).sort((i,j)=>w[j]-w[i]||i-j).slice(0,c),newz=z.filter(i=>!old.has(i)).sort((i,j)=>w[j]-w[i]||i-j).slice(0,c);
    let choices=[];for(let i=0;i<=oldz.length;i++)for(let j=0;j<=Math.min(newz.length,c-i,b);j++){let ix=oldz.slice(0,i).concat(newz.slice(0,j));choices.push({p:i+j,h:j,val:sum(ix.map(i=>w[i])),ix})}
    let nxt=new Map();for(const st of dp.values())for(const v of choices){
      let p=st.p+v.p,h=st.h+v.h;if(p>b||h>b)continue;let key=p+","+h,val=st.val+v.val;
      if(!nxt.has(key)||val>nxt.get(key).val)nxt.set(key,{p,h,val,ix:st.ix.concat(v.ix)})
    }dp=nxt;
  }
  let supports=[],best=null;
  for(let r=0;r<=b;r++){let z=dp.get(b+","+r);if(z&&(!best||z.val>best.val))best=z;
    if(!best)fail("Internal DP state error.");supports.push({k:r,bound:Math.max(0,sum(best.ix.map(i=>w[i]))-base),witness:best.ix.slice().sort((a,b)=>a-b).map(i=>ids[i])})}
  const G=oracle(w)+oracle(w.map(v=>-v)),A=oracle(w)-base,B=supports[k].bound,pg=sum(x.map(i=>h[i]))-sum(y.map(i=>h[i])),cg=sum(x.map(i=>t[i]))-sum(y.map(i=>t[i]));
  if(pg-cg>B+1e-9||Math.abs(supports[b].bound-A)>1e-9||A>G+1e-9||supports.some((s,i)=>i>0&&s.bound<supports[i-1].bound-1e-9))fail("Mathematical invariant failed.");
  return {global_width:G,anchor_bound:A,local_bound:B,radius:k,additions:adds,supports,historical_gain:pg,observed_gain:cg,realized_pair_drift:pg-cg,conditional_lower_bound:pg-B,slack:cg-(pg-B),certificate_kind:"retrospective_exact_conditional_not_forecast"};
}
const api={calc};if(typeof module!=="undefined")module.exports=api;else root.LocalDrift=api;
})(typeof window!=="undefined"?window:this);

