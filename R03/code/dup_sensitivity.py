"""Post-hoc source-quality sensitivity, fixed R03 cohorts and policies.
Raw-vs-clean normalize by the corresponding oracle; do not attribute effects to new demand.
"""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from run import greedy,normalize
from r02 import read_sessions
p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
raw,_=read_sessions(a.cache/'boulder.csv','Boulder')
mapping={s:f'U{i+1:03d}' for i,s in enumerate(sorted(raw.station.unique()))};raw['unit']=raw.station.map(mapping)
r=raw.groupby(['unit','quarter']).kwh.agg(['sum','size'])
ag=pd.read_csv(a.out/'aggregates.csv');ag=ag[ag.city=='Boulder']
m=pd.read_csv(a.out/'metrics.csv');m=m[(m.city=='Boulder')&(m.method=='mean')]
rows=[]
for v in m.itertuples():
    z=ag[ag.quarter==v.quarter];units=sorted(z.unit.unique());ts=sorted(z.scenario_quarter.unique());g=z.drop_duplicates('unit').set_index('unit').loc[units,'group'].to_numpy()
    c=np.column_stack([z[z.scenario_quarter==t].set_index('unit').loc[units,k].to_numpy(float) for t in ts for k in ['kwh','count']])
    rr=r.reindex(pd.MultiIndex.from_product([units,ts],names=['unit','quarter']),fill_value=0)
    u=np.column_stack([rr[k].unstack().loc[units,t].to_numpy(float) for t in ts for k in ['sum','size']])
    assert (u+1e-7>=c).all()
    V,_=normalize(c,g,v.budget,v.cap);W,_=normalize(u,g,v.budget,v.cap)
    clean=greedy(V[:,:8].mean(1),g,v.budget,v.cap);dirty=greedy(W[:,:8].mean(1),g,v.budget,v.cap)
    ret=V[clean,8:].sum(0).min();raw_eval=W[clean,8:].sum(0).min();dirty_clean=V[dirty,8:].sum(0).min()
    assert abs(ret-v.worst)<1e-6
    rows.append(dict(quarter=v.quarter,budget=v.budget,cap=v.cap,train_max_abs_norm_diff=float(abs(V[:,:8]-W[:,:8]).max()),test_max_abs_norm_diff=float(abs(V[:,8:]-W[:,8:]).max()),clean_mean_clean_evaluation=ret,clean_mean_raw_evaluation=raw_eval,raw_mean_clean_evaluation=dirty_clean,replacement_vs_clean=1-len(set(clean)&set(dirty))/v.budget))
df=pd.DataFrame(rows);df.to_csv(a.out/'boulder_duplicate_sensitivity.csv',index=False)
stats=dict(configs=len(df),training_changed=int((df.train_max_abs_norm_diff>1e-8).sum()),test_changed=int((df.test_max_abs_norm_diff>1e-8).sum()),changed_mean_lists=int((df.replacement_vs_clean>1e-8).sum()),largest_fixed_list_test_retention_distortion_pp=float(100*abs(df.clean_mean_clean_evaluation-df.clean_mean_raw_evaluation).max()))
(a.out/'boulder_duplicate_sensitivity.json').write_text(json.dumps(stats,indent=2));print(stats)
