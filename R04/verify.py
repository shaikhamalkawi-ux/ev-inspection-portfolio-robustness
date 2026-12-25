"""Independent checker (no imports from engine): every selection, oracle, drift, certificate."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from collections import defaultdict
from itertools import combinations
def capmax(w,groups,b,c):
    # Independently form each group's top-c values, then top-b across groups.
    vals=np.concatenate([np.sort(w[groups==g])[-c:] for g in np.unique(groups)])
    return np.sort(vals)[-b:].sum()
def run(root):
    r=root/'results';m=pd.read_csv(r/'metrics.csv');p=pd.read_csv(r/'portfolios.csv');dr=pd.read_csv(r/'drift.csv')
    aa=pd.read_csv(r/'external_aggregates.csv')
    for path in [root/'legacy/R03/results',root/'legacy/R03/results/monthly']:
        a=pd.read_csv(path/'aggregates.csv')
        a=a[a.city.eq('Norway') if path.name=='monthly' else a.city.ne('Norway')].assign(gate='legacy',h=4)
        aa=pd.concat([aa,a],ignore_index=True)
    base=['city','gate','h','quarter'];kk=base+['budget','cap'];pgrp=p.groupby(kk+['method']);dgrp=dr.groupby(kk)
    history=defaultdict(list);checks=defaultdict(int);maxerr=0.
    for k0,t in m.groupby(kk,sort=True):
        city,gate,h,q,b,c=k0;at=aa
        for col,val in zip(base,k0[:4]): at=at[at[col].eq(val)]
        mat=at.pivot(index='unit',columns='scenario_quarter',values=['kwh','count']).sort_index()
        periods=sorted(at.scenario_quarter.unique());g=at.drop_duplicates('unit').set_index('unit').loc[mat.index,'group'].to_numpy()
        u=np.column_stack([mat[f,z].to_numpy() for z in periods for f in ['kwh','count']])
        ora=np.array([capmax(w,g,b,c) for w in u.T]);assert np.all(ora>0);v=u/ora
        actual=np.array([[capmax(v[:,2*j+f]-v[:,-2+f],g,b,c) for f in range(2)] for j in range(h)])
        hist=history[(city,gate,h,b,c)];cal=len(hist)>=2;est=np.max(np.array(hist),axis=0) if cal else None
        for row in dgrp.get_group(k0).itertuples():
            f=['kwh','count'].index(row.family);j=h-row.lag
            assert abs(row.actual_delta-actual[j,f])<1e-6; checks['directional_distances']+=1
            assert row.calibration_n==len(hist)
            if cal:assert abs(row.empirical_delta-est[j,f])<1e-6;checks['past_only_thresholds']+=1
        for row in t.itertuples():
            if row.method=='random100':continue
            pp=pgrp.get_group(k0+(row.method,));idx=mat.index.get_indexer(pp.unit)
            assert len(idx)==b and len(set(idx))==b and (idx>=0).all() and max(np.unique(g[idx],return_counts=True)[1])<=c;checks['feasible_lists']+=1
            y=v[idx].sum(axis=0);act=y[-2:];bound=np.maximum(0,(y[:-2].reshape(h,2)-actual).max(axis=0))
            err=max(abs(act[0]-row.retention_kwh),abs(act[1]-row.retention_count),abs(act.min()-row.worst),abs(bound.min()-row.exact_bound))
            maxerr=max(maxerr,err);assert err<1e-6 and (bound<=act+1e-6).all();checks['exact_family_inequalities']+=2
            if cal:
                mul=float(row.method.split('_')[-1]) if row.method.startswith(('ddeo_','switch_')) else 1.
                eb=np.maximum(0,(y[:-2].reshape(h,2)-est*mul).max(axis=0))
                assert np.max(abs(eb-np.array([row.estimated_kwh,row.estimated_count])))<1e-6;checks['empirical_family_checks']+=2
                assert bool((eb>act+1e-8).any())==bool(row.empirical_failure)
            else:
                assert pd.isna(row.empirical_bound)
        history[(city,gate,h,b,c)].append(actual)
    checks['max_numeric_error']=maxerr;checks['settings']=m.groupby(kk).ngroups
    (r/'independent_full_check.json').write_text(json.dumps(checks,indent=2));print(json.dumps(checks,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();run(a.root)
