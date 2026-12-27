(function(root){
"use strict";
const core=typeof module!=='undefined'?require('./core.js'):root.LocalDrift;
function analyze(rows,opt){
 const ids=rows.map(x=>x.asset.trim()),groups=rows.map(x=>x.group.trim()),anchor=rows.filter(x=>x.anchor).map(x=>x.asset.trim()),candidate=rows.filter(x=>x.candidate).map(x=>x.asset.trim());
 const {budget,cap,k,tolerance}=opt;
 if(!Number.isFinite(tolerance)||tolerance<0||tolerance>1)throw Error('Activity tolerance must be between 0 and 100%.');
 const pairs=[['Risk','historical_risk','current_risk'],['Activity 1','historical_activity','current_activity'],['Activity 2','historical_activity2','current_activity2']];
 const metrics=[];
 for(const [name,h,t] of pairs){
   if(name!=='Risk'&&rows.every(r=>String(r[h]??'').trim()===''&&String(r[t]??'').trim()===''))continue;
   const scores=(key)=>rows.map((r,i)=>{let v=String(r[key]??'').trim();if(v==='')throw Error(name+': missing score in row '+(i+1));let x=Number(v);if(!Number.isFinite(x)||x<0)throw Error(name+': invalid nonnegative number in row '+(i+1));return x});
   const historical=scores(h),current=scores(t);
   const m=core.calc({ids,groups,anchor,candidate,budget,cap,k,historical,current});
   const raw=(l)=>l.reduce((s,id)=>s+current[ids.indexOf(id)],0);
   metrics.push({name,...m,reference_count:raw(anchor),candidate_count:raw(candidate),eligible_total:current.reduce((a,v)=>a+v,0)});
 }
 const risk=metrics[0],activity=metrics.slice(1),safe=activity.every(x=>x.observed_gain>=-tolerance-1e-10);
 const result=risk.observed_gain>1e-10?(activity.length?(safe?'Observed trade-off supports reviewing the candidate':'Candidate improves recorded risk but misses the activity tolerance'):'Candidate covers more recorded risk; service impact unknown'):(risk.observed_gain< -1e-10?'Reference covers more recorded risk':'Both lists cover the same recorded risk');
 return {metrics,result,activityPassed:activity.length?safe:null,additions:candidate.filter(x=>!anchor.includes(x)),removals:anchor.filter(x=>!candidate.includes(x)),note:'Retrospective comparison only. A larger risk score means more recorded burden covered, not fewer faults or a certified future improvement.'};
}
const api={analyze};if(typeof module!=='undefined')module.exports=api;else root.R08Planner=api;
})(typeof window!=='undefined'?window:this);
