"""Independent MILP checks on all R09 historical-only policy-origin recommendations."""
import sys
from pathlib import Path
import pandas as pd,numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
base=Path(__file__).parent
d=pd.read_csv(base/'swiss_weekly_research.csv.gz')
r=pd.read_csv(base/'replay_results.csv')
weeks=sorted(d.week.unique())
def oracle(w,g,b=5,c=2):
 order=np.argsort(-w,kind='stable');sel=[];cnt={}
 for i in order:
  if cnt.get(g[i],0)<c:
   sel.append(i);cnt[g[i]]=cnt.get(g[i],0)+1
   if len(sel)==b:break
 assert len(sel)==b
 return np.array(sel)
def norm(w,g):
 v=w[oracle(w,g)].sum();assert v>0
 return w/v
maxdiff=0
for _,row in r.iterrows():
 t=weeks.index(row.week);hist=weeks[t-3:t]
 K=d.pivot(index='asset',columns='week',values='known_slots')
 ids=K.index[(K[hist]>=.8*2016).all(axis=1)].tolist()
 assert len(ids)==row.cohort
 g=np.array([i.replace('EV','G') for i in ids]);n=len(ids)
 risk=d.pivot(index='asset',columns='week',values='risk_slots').loc[ids,hist].to_numpy().T
 act=d.pivot(index='asset',columns='week',values='activity_slots').loc[ids,hist].to_numpy().T
 V=np.array([[norm(w,g) for w in arr] for arr in [act,risk]])
 ref=oracle(V.mean((0,1)) if row['mode']=='balanced' else V[0].mean(0),g)
 refid=[ids[i] for i in sorted(ref)]
 assert refid==row.reference.split(';'),(row.week,row['mode'],refid,row.reference)
 y=np.zeros(n);y[ref]=1
 W=np.array([norm(np.arange(1,4)@arr/6,g) for arr in [act,risk]])
 groups=np.unique(g);M=np.asarray([np.ones(n),*(g==z for z in groups),1-y,W[0]],float)
 L=np.array([5,*[-np.inf for _ in groups],-np.inf,W[0]@y-.1])
 U=np.array([5,*[2 for _ in groups],2,np.inf])
 res=milp(-W[1],integrality=np.ones(n),bounds=Bounds(np.zeros(n),np.ones(n)),constraints=LinearConstraint(M,L,U),options={'mip_rel_gap':1e-10})
 assert res.success,(row.week,res.message)
 x=np.zeros(n);x[[ids.index(i) for i in row.candidate.split(';')]]=1
 assert np.all(M@x>=L-1e-8) and np.all(M@x<=U+1e-8)
 gap=abs(W[1]@x+res.fun);maxdiff=max(maxdiff,gap)
 assert gap<1e-8,(row.week,gap)
 assert abs(W[1]@(x-y)-row.forecast_risk_gain)<1e-9
 # evaluate the holdout separately from selection, matching archived metrics
 a=d[d.week.eq(row.week)].set_index('asset').loc[ids]
 v=norm(a.risk_slots.to_numpy(),g);actv=norm(a.activity_slots.to_numpy(),g)
 assert abs(v@(x-y)-row.observed_risk_gain)<1e-9 and abs(actv@(x-y)-row.observed_activity_gain)<1e-9
 assert int(a.risk_slots@x)==row.candidate_risk and int(a.risk_slots@y)==row.reference_risk
print(f'PASS: independent SciPy MILP {len(r)} cases; maximum normalized objective discrepancy {maxdiff:.3g}')
