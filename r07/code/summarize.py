"""Aggregate frozen out-of-sample results and paired circular block bootstrap."""
import sys
from pathlib import Path
import numpy as np,pandas as pd
root=Path(sys.argv[1]);k=['dataset','label','b','c']
D=pd.concat([pd.read_csv(p) for p in sorted(root.glob('*_origins.csv'))]);A=pd.concat([pd.read_csv(p) for p in sorted(root.glob('*_audit.csv'))]);R=[];Q=[];B=[]
for key,d in D.groupby(k):
 base=dict(zip(k,key));a=A
 for name,v in base.items():a=a[a[name]==v]
 aok=a[a.reason=='ok'];assert len(d)==len(aok)*13
 for m,x in d.groupby('method'):
  R.append(dict(base,method=m,n=len(x),worst=x.worst.mean(),share=x.fault_share.mean(),weighted=x.selected_risk.sum()/x.eligible_risk.sum(),full_weighted=x.selected_risk.sum()/x.full_risk.sum(),activity=x.activity.mean(),second_activity=x.second_activity.mean(),noninf=x.noninferior.mean(),turnover=x.replacement.mean(),changed=int(x.changed.sum()),ref_replacements=x.reference_replacements.mean(),repair=x.anchor_repair.mean(),trained=int(x.forecast_trained.sum())))
 Q.append(dict(base,planned=len(a),tested=len(aok),excluded=len(a)-len(aok),cohort_min=int(aok.cohort.min()),cohort_max=int(aok.cohort.max()),event_eligible=aok.eligible_risk.sum(),event_full=aok.full_risk.sum(),visibility=aok.valid_fraction.mean(),width=aok.width.mean(),anchor=aok.anchored.mean(),k1=aok.local1.mean(),k2=aok.local2.mean(),reduction=1-aok.local2.mean()/aok.width.mean(),calibrated=int(aok.calibrated.sum()),drift_breaches=int(aok.drift_breaches.sum()),breach_weeks=int((aok.drift_breaches>0).sum()),cert_switch=int(aok.cert_switch.sum()),emp_available=int(aok.emp_q.notna().sum()),emp_switch=int(aok.emp_switch.sum()),cert_failure=int(((aok.cert_switch>0)&((aok.cert_actual<=0)|(aok.cert_activity_min<-.10000001))).sum()),emp_failure=int(((aok.emp_switch>0)&((aok.emp_actual_gain<=0)|(aok.emp_activity_min<-.10000001))).sum())))
 # paired resampling on ordered common origins; descriptive, no claimed IID.
 rng=np.random.default_rng(20261227);n=len(aok);idx=((rng.integers(n,size=(5000,(n+3)//4))[:,:,None]+np.arange(4))%n).reshape(5000,-1)[:,:n]
 for metric in ['worst','fault_share','noninferior']:
  p=d.pivot(index='week',columns='method',values=metric).sort_index()
  for m in ['risk_recent','risk_mean','maximin','forecast_risk','local1','local2','global_epsilon','sticky']:
   v=(p[m]-p['mean']).to_numpy();s=v[idx].mean(1);B.append(dict(base,method=m,metric=metric,delta=v.mean(),low=np.quantile(s,.025),high=np.quantile(s,.975)))
for name,z in [('summary',R),('setting_audit',Q),('block',B)]:pd.DataFrame(z).to_csv(root/(name+'.csv'),index=False)
print(pd.DataFrame(Q).to_string(index=False))
print(pd.DataFrame(R).query('b==5 and (label=="extended" or dataset=="swiss")')[['dataset','label','method','worst','share','weighted','activity','noninf','turnover','changed']].to_string(index=False))
