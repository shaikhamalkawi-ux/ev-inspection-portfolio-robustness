"""Independent export verification (no optimization helper imports)."""
import argparse,itertools,json,math
from pathlib import Path
import numpy as np
import pandas as pd
def top(v,g,b,c):
    a=[]
    for group in sorted(set(g)):
        a.extend(sorted(v[g==group],reverse=True)[:c])
    if len(a)<b: raise ValueError('infeasible')
    return sum(sorted(a,reverse=True)[:b])
def run(out):
    a=pd.read_csv(out/'aggregates.csv'); m=pd.read_csv(out/'metrics.csv');p=pd.read_csv(out/'portfolios.csv');f=pd.read_csv(out/'families.csv');d=pd.read_csv(out/'drift.csv')
    checks={'policy_feasibility':0,'oracle_and_retention':0,'exact_bound':0,'empirical_bound':0,'past_only_calibration':0,'exhaustive_real_maximin':0,'exhaustive_synthetic':0,'coverage_split':0}
    def close(x,y): assert abs(x-y)<2e-6,(x,y)
    keys=['city','quarter','budget','cap']; past={}; ag=a.groupby(['city','quarter']); pg=p.groupby(keys+['method']); fg=f.groupby(keys+['method']); dg=d.groupby(keys)
    for (city,q,b,c),mm in m.groupby(keys,sort=True):
        aa=ag.get_group((city,q)).sort_values(['unit','scenario_quarter'])
        ids=sorted(aa.unit.unique()); g=aa.drop_duplicates('unit').set_index('unit').loc[ids,'group'].to_numpy()
        ts=sorted(aa.scenario_quarter.unique()); assert len(ts)==5 and ts[-1]==q
        checks['coverage_split']+=1
        u=np.column_stack([aa[aa.scenario_quarter==t].set_index('unit').loc[ids,kind].to_numpy(float) for t in ts for kind in ['kwh','count']])
        o=np.array([top(v,g,b,c) for v in u.T]);ou=np.array([top(v,g,b,b) for v in u.T]);v=u/o
        D=np.array([[top(v[:,2*j+k]-v[:,8+k],g,b,c) for k in range(2)] for j in range(4)])
        dp=dg.get_group((city,q,b,c))
        prior=past.setdefault((city,b,c),[])
        hist=np.max(np.stack(prior),axis=0) if len(prior)>=2 else None
        for j in range(4):
            for k,fam in enumerate(['kWh','positive_records']):
                dr=dp[(dp.lag==4-j)&(dp.family==fam)].iloc[0]
                close(dr.actual_delta,D[j,k]);assert int(dr.calibration_n)==len(prior)
                if hist is not None: close(dr.empirical_delta,hist[j,k]);assert str(dr.last_calibration_quarter)<q
                else: assert pd.isna(dr.empirical_delta)
                checks['past_only_calibration']+=1
        for r in mm.itertuples():
            if r.method=='random100':continue
            pp=pg.get_group((city,q,b,c,r.method))
            idx=[ids.index(x) for x in pp.unit];assert len(set(idx))==b and max(pd.Series(g[idx]).value_counts())<=c;checks['policy_feasibility']+=1
            rho=v[idx].sum(0); close(r.worst,rho[8:].min());close(r['mean'] if isinstance(r,dict) else getattr(r,'mean'),rho[8:].mean());close(r.unrestricted_worst,(u[idx].sum(0)/ou)[8:].min())
            rr=fg.get_group((city,q,b,c,r.method))
            for k,fam in enumerate(['kWh','positive_records']):
                fr=rr[rr.family==fam].iloc[0];close(fr.oracle,o[8+k]);close(fr.unrestricted_oracle,ou[8+k]);close(fr.utility,u[idx,8+k].sum());close(fr.actual,rho[8+k])
                checks['oracle_and_retention']+=1
                ex=max(0,max(rho[:8].reshape(4,2)[:,k]-D[:,k]));close(fr.exact_bound,ex);assert ex<=fr.actual+1e-8;checks['exact_bound']+=1
                if hist is not None and r.method.startswith('switch'):
                    est=max(0,max(rho[:8].reshape(4,2)[:,k]-hist[:,k]*float(r.method.split('_')[1])));close(fr.empirical_bound,est);checks['empirical_bound']+=1
            if r.method=='maximin' and math.comb(len(ids),b)<=10000 and checks['exhaustive_real_maximin']<40:
                z=-1
                for ix in itertools.combinations(range(len(ids)),b):
                    if max(np.unique(g[list(ix)],return_counts=True)[1])<=c:z=max(z,v[list(ix),:8].sum(0).min())
                close(z,rho[:8].min());checks['exhaustive_real_maximin']+=1
        past[(city,b,c)].append(D)
    rng=np.random.default_rng(91803)
    for case in range(60):
        g=np.repeat(np.arange(4),2); b=3;c=1+case%2
        u=rng.uniform(0,20,(8,5));v=u/np.array([top(w,g,b,c) for w in u.T])
        feasible=[list(i) for i in itertools.combinations(range(8),b) if max(np.unique(g[list(i)],return_counts=True)[1])<=c]
        for j in range(4):
            dd=top(v[:,j]-v[:,4],g,b,c);close(dd,max((v[i,j]-v[i,4]).sum() for i in feasible))
            for i in feasible:assert v[i,4].sum()+1e-10>=v[i,j].sum()-dd;checks['exhaustive_synthetic']+=1
    print(json.dumps(checks,indent=2));(out/'independent_qa.json').write_text(json.dumps(checks,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);run(p.parse_args().out)
