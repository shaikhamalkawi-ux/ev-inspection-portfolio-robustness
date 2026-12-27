const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.join(__dirname,'../docs/r09-files');const I=require(path.join(root,'import.js')),P=require(path.join(root,'recommend.js'));
const W=I.csv(require('node:zlib').gunzipSync(fs.readFileSync(path.join(__dirname,'swiss_weekly_research.csv.gz'))).toString('utf8'));
const hdr=W.shift(),data=W.map(r=>Object.fromEntries(hdr.map((k,i)=>[k,r[i]])));
const weeks=[...new Set(data.map(r=>r.week))].sort(),assets=[...new Set(data.map(r=>r.asset))].sort();
const lookup=new Map(data.map(r=>[r.week+'|'+r.asset,r])),get=(w,id)=>lookup.get(w+'|'+id);
const opt={budget:5,cap:2,k:2,tolerance:.10,referenceMode:'auto'};
const res=[],excluded=[];
for(let t=4;t<weeks.length;t++){
 const w=weeks[t],history=weeks.slice(t-3,t),ids=assets.filter(id=>history.every(s=>+get(s,id).known_slots>=.8*2016));
 const rows=ids.map(id=>({asset:id,group:get(history[0],id).group,...Object.fromEntries(history.flatMap((s,j)=>[['risk_w'+(j+1),+get(s,id).risk_slots],['activity1_w'+(j+1),+get(s,id).activity_slots]]))}));
 const g=rows.map(r=>r.group),V=history.map((_,j)=>P.normalized(rows.map(r=>r['activity1_w'+(j+1)]),g,5,2)),activityMean=ids.map((_,i)=>V.reduce((z,v)=>z+v[i],0)/3),activityRef=new Set(P.oracle(activityMean,g,5,2).map(i=>ids[i]));
 for(const mode of ['balanced','activity_reference']){
 const r0=mode==='balanced'?rows:rows.map(r=>({...r,reference:activityRef.has(r.asset)?1:0}));
 const o={...opt,referenceMode:mode==='balanced'?'auto':'manual'};
 const z=P.recommend(r0,o); // only already completed periods
 assert.deepEqual(P.recommend(r0.map(r=>({...r,target_risk:'999999'})),o),z);
 if(ids.filter(id=>+get(w,id).known_slots>=.8*2016).length/ids.length<.8){if(mode==='balanced')excluded.push({week:w,coverage:ids.filter(id=>+get(w,id).known_slots>=.8*2016).length/ids.length});continue;}
 const groups=rows.map(r=>r.group),risk=ids.map(id=>+get(w,id).risk_slots),act=ids.map(id=>+get(w,id).activity_slots),risknorm=P.normalized(risk,groups,5,2),actnorm=P.normalized(act,groups,5,2);
 const s=(v,l)=>l.reduce((p,id)=>p+v[ids.indexOf(id)],0);
 const summarized=l=>({risk:s(risk,l),activity:s(act,l),risk_retention:s(risknorm,l),activity_retention:s(actnorm,l),worst:Math.min(s(risknorm,l),s(actnorm,l))});
 const a=summarized(z.reference),b=summarized(z.recommended);
 res.push({mode,week:w,cohort:ids.length,eligible_risk:risk.reduce((x,y)=>x+y,0),reference_risk:a.risk,candidate_risk:b.risk,reference_activity:a.activity,candidate_activity:b.activity,reference_worst:a.worst,candidate_worst:b.worst,reference_risk_retention:a.risk_retention,candidate_risk_retention:b.risk_retention,reference_activity_retention:a.activity_retention,candidate_activity_retention:b.activity_retention,forecast_risk_gain:z.metrics[0].predicted_gain,forecast_activity_gain:z.metrics[1].predicted_gain,observed_risk_gain:b.risk_retention-a.risk_retention,observed_activity_gain:b.activity_retention-a.activity_retention,activity_noninferior:b.activity_retention-a.activity_retention>=-.1-1e-10?1:0,replacements:z.added.length,neighbors:z.neighbors_checked,reference:z.reference.join(';'),candidate:z.recommended.join(';')});
 assert(z.added.length<=2);
 if(t===4&&mode==='activity_reference'){
 const columns=['asset','group','risk_w1','risk_w2','risk_w3','activity1_w1','activity1_w2','activity1_w3','reference'];
 fs.writeFileSync(path.join(__dirname,'swiss_example_activity_reference_2025-02-03.csv'),[columns.join(','),...r0.map(r=>columns.map(k=>r[k]).join(','))].join('\n')+'\n');
 }
 }
}
const fields=Object.keys(res[0]);fs.writeFileSync(path.join(__dirname,'replay_results.csv'),[fields.join(','),...res.map(r=>fields.map(k=>r[k]).join(','))].join('\n')+'\n');fs.writeFileSync(path.join(__dirname,'excluded_origins.json'),JSON.stringify(excluded,null,2)+'\n');console.log('Evaluated '+res.length+' policy-origin rows; exclusions '+JSON.stringify(excluded));
