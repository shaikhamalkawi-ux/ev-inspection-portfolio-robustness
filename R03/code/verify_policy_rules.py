"""Independent decision-rule and seeded random-control verification."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from verify_r03 import top
def audit(out):
    a=pd.read_csv(out/'aggregates.csv');m=pd.read_csv(out/'metrics.csv');p=pd.read_csv(out/'portfolios.csv');d=pd.read_csv(out/'drift.csv');cov=pd.read_csv(out/'coverage.csv')
    K=['city','quarter','budget','cap']; ag=a.groupby(['city','quarter']);pg=p.groupby(K+['method']);dg=d.groupby(K)
    counts={'mean_and_nominal_optimality':0,'switch_selection':0,'random_draws':0,'random_summaries':0,'replacement_vs_previous':0}
    prev={}
    for (city,q,b,c),mm in m.groupby(K,sort=True):
        aa=ag.get_group((city,q));ids=sorted(aa.unit.unique());g=aa.drop_duplicates('unit').set_index('unit').loc[ids,'group'].to_numpy();ts=sorted(aa.scenario_quarter.unique())
        u=np.column_stack([aa[aa.scenario_quarter==t].set_index('unit').loc[ids,k].to_numpy(float) for t in ts for k in ['kwh','count']])
        o=np.array([top(v,g,b,c) for v in u.T]);v=u/o;ou=np.array([top(w,g,b,b) for w in u[:,8:].T])
        def ix(method):return [ids.index(x) for x in pg.get_group((city,q,b,c,method)).unit]
        mean,nom,rob=ix('mean'),ix('nominal'),ix('maximin')
        def close(x,y):assert abs(x-y)<2e-6,(x,y)
        close(v[mean,:8].sum(0).mean(),top(v[:,:8].mean(1),g,b,c));close(u[nom,6].sum(),top(u[:,6],g,b,c));counts['mean_and_nominal_optimality']+=2
        dd=dg.get_group((city,q,b,c))
        h=np.array([[dd[(dd.lag==4-j)&(dd.family==f)].empirical_delta.iloc[0] for f in ['kWh','positive_records']] for j in range(4)])
        for mult in [.75,1.,1.25]:
            name='switch_'+str(mult);choose=mean
            if np.isfinite(h).all():
                def lower(k):return max(0.,0.)+np.maximum(0.,(v[k,:8].sum(0).reshape(4,2)-h*mult).max(0)).min()
                if lower(rob)>lower(mean)+1e-8:choose=rob
            assert set(choose)==set(ix(name));counts['switch_selection']+=1
        allq=sorted(cov[cov.city==city].quarter.unique());rand=np.random.default_rng(np.random.SeedSequence([13103,allq.index(q),b,c,['Palo Alto','Boulder','Norway'].index(city)]))
        # Use independent per-group quotas, globally ordered random priorities.
        rr=[];uu=[]
        for _ in range(100):
            priority=rand.random(len(ids));keep=[]
            for group in set(g):
                groupidx=np.flatnonzero(g==group);keep.extend(sorted(groupidx,key=lambda k:-priority[k])[:c])
            k=sorted(keep,key=lambda k:-priority[k])[:b];assert len(k)==b
            rr.append(v[k,8:].sum(0));uu.append(u[k,8:].sum(0)/ou);counts['random_draws']+=1
        rr=np.array(rr);uu=np.array(uu);z=mm[mm.method=='random100'].iloc[0]
        close(z.worst,rr.min(1).mean());close(z['mean'],rr.mean());close(z.retention_kwh,rr[:,0].mean());close(z.retention_count,rr[:,1].mean());close(z.unrestricted_worst,uu.min(1).mean());close(z.random_p05,np.quantile(rr.min(1),.05));close(z.random_p95,np.quantile(rr.min(1),.95));counts['random_summaries']+=7
        for method in [m for m in mm.method if m!='random100']:
            k=(city,b,c,method);selected=set(ix(method));chosen={ids[i] for i in selected};row=mm[mm.method==method].iloc[0];last=prev.get(k)
            # q positions in coverage sequence are calendar-contiguous.
            if last and allq.index(q)==allq.index(last[0])+1:close(row.replacement,1-len(chosen&last[1])/b);counts['replacement_vs_previous']+=1
            else: assert pd.isna(row.replacement)
            prev[k]=(q,chosen)
    (out/'policy_rule_qa.json').write_text(json.dumps(counts,indent=2));print(out,counts,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);audit(p.parse_args().out)
