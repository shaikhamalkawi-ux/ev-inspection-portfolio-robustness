"""R02: independent Boulder observations, rolling cohorts, exact directional drift audit."""
import argparse,json,urllib.request
from pathlib import Path
import numpy as np
import pandas as pd
from run import load_sources,filehash,dubai,greedy,normalize,solve,family_weights,HASHES
BOULDER_URL='https://hub.arcgis.com/api/v3/datasets/95992b3938be4622b07f0b05eba95d4c_0/downloads/data?format=csv&spatialRefId=4326&where=1%3D1'
BOULDER_HASH='45d6053a14c40a628decf13c8d1388ea0d40ff5154141730c155bf84b10ec610'

def directional(Vs,Vt,g,b,c):
    """Exact support function of feasible selection, permits negative coefficients."""
    d=Vs-Vt
    return float(d[greedy(d,g,b,c)].sum())

def read_sessions(path,city):
    cols=['Station Name','Address 1','Start Date','Energy (kWh)'] if city=='Palo Alto' else ['Station_Name','Address','Start_Date___Time','Energy__kWh_']
    d=pd.read_csv(path,usecols=cols,low_memory=False).rename(columns=dict(zip(cols,['station','address','date','kwh'])))
    dt=pd.to_datetime(d.date,format='%m/%d/%Y %H:%M',errors='coerce')
    # Boulder has an explicit ISO timestamp format in part of the archive.
    dt=dt.fillna(pd.to_datetime(d.date,format='%Y-%m-%d %H:%M:%S',errors='coerce'))
    for col in ['station','address']: d[col]=d[col].str.strip().str.upper()
    k=pd.to_numeric(d.kwh,errors='coerce')
    valid=dt.notna()&np.isfinite(k)&(k>0)&d.station.notna()&d.address.notna()&d.station.ne('')&d.address.ne('')
    d['quarter']=dt.dt.to_period('Q').astype(str); d['kwh']=k
    info=dict(raw_rows=len(d),valid_rows=int(valid.sum()),nonpositive_energy=int((k<=0).sum()),invalid_dates=int(dt.isna().sum()),raw_stations=int(d.station.nunique()),raw_addresses=int(d.address.nunique()),first_date=str(dt.min()),last_date=str(dt.max()))
    return d.loc[valid,['station','address','quarter','kwh']],info

def cohort(x,year,lastq=4):
    tr=[str(p) for p in pd.period_range(f'{year-2}Q1',f'{year-1}Q4',freq='Q')]
    te=[str(p) for p in pd.period_range(f'{year}Q1',f'{year}Q{lastq}',freq='Q')]
    train=x[x.quarter.isin(tr)]
    n=train.groupby('station').quarter.nunique(); a=train.groupby('station').address.nunique()
    ids=sorted(n[(n==8)&(a==1)].index)
    groups=train.drop_duplicates('station').set_index('station').loc[ids,'address'].to_numpy()
    pool=x[x.station.isin(ids)&x.quarter.isin(tr+te)]
    agg=pool.groupby(['station','quarter']).kwh.agg(['size','sum']).rename(columns={'size':'sessions','sum':'energy_kwh'}).reindex(pd.MultiIndex.from_product([ids,tr+te],names=['station','quarter']),fill_value=0)
    U=np.column_stack([agg[m].unstack()[q].to_numpy() for q in tr+te for m in ['energy_kwh','sessions']])
    scen=[q+':'+m for q in tr+te for m in ['energy_kwh','sessions']]
    F=np.array([m for q in tr+te for m in ['energy_kwh','sessions']])
    test=pool[pool.quarter.isin(te)]
    changed=int((test.address!=test.station.map(dict(zip(ids,groups)))).sum())
    info=dict(train_quarters=tr,test_quarters=te,eligible_stations=len(ids),groups=len(set(groups)),train_records=int(pool.quarter.isin(tr).sum()),test_records=len(test),test_address_mismatch_rows=changed)
    return np.array(ids),groups,U,F,scen,info,agg.reset_index()

def experiment(cache,out):
    out.mkdir(parents=True,exist_ok=True)
    archive,palo_path=load_sources(cache)
    bp=cache/'boulder.csv'
    if not bp.exists(): urllib.request.urlretrieve(BOULDER_URL,bp)
    if filehash(bp)!=BOULDER_HASH: raise ValueError('Boulder snapshot hash mismatch')
    summ=[]; scenrows=[]; portfolios=[]; drift=[]; cohorts=[]; skipped=[]; aggs=[]
    def ev(dataset,fold,ids,g,U,F,S,b,c,tr,te,nom):
        if sum(min(c,k) for k in pd.Series(g).value_counts())<b:
            skipped.append(dict(dataset=dataset,fold=fold,budget=b,cap=c,reason='infeasible training cohort'));return
        V,O=normalize(U,g,b,c); _,Ou=normalize(U,g,b,b)
        methods={'nominal':greedy(U[:,nom],g,b,c),'family_mean':greedy(V[:,tr]@family_weights(F[tr]),g,b,c)}
        methods['maximin'],cert=solve(V[:,tr],g,b,c,F[tr])
        assert cert['gap']<=1e-5
        pairs={j:[(i,directional(V[:,i],V[:,j],g,b,c)) for i in tr if F[i]==F[j]] for j in te}
        for m,idx in methods.items():
            rho=V[idx].sum(0); eta=U[idx].sum(0)/Ou
            assert (eta<=rho+1e-10).all()
            for split,cols in [('train',tr),('test',te)]:
                if not len(cols):continue
                summ.append(dict(dataset=dataset,fold=fold,budget=b,cap=c,method=m,split=split,worst=float(rho[cols].min()),family_mean=float(rho[cols]@family_weights(F[cols])),worst_unrestricted=float(eta[cols].min()),groups=len(set(g[idx])),primary_gap=cert['gap'] if m=='maximin' else None))
            for i in idx: portfolios.append(dict(dataset=dataset,fold=fold,budget=b,cap=c,method=m,candidate=ids[i],group=g[i]))
            for j,s in enumerate(S):
                scenrows.append(dict(dataset=dataset,fold=fold,budget=b,cap=c,method=m,split='train' if j in tr else 'test',scenario=s,family=F[j],retention=float(rho[j]),utility=float(U[idx,j].sum()),oracle=float(O[j]),unrestricted_oracle=float(Ou[j]),unrestricted_retention=float(eta[j])))
            for j,p in pairs.items():
                near=min(d for _,d in p); envelope=max(0.,max(rho[i]-d for i,d in p))
                assert -1e-10<=near<=1+1e-10 and envelope<=rho[j]+1e-9
                drift.append(dict(dataset=dataset,fold=fold,budget=b,cap=c,method=m,scenario=S[j],family=F[j],nearest_directional_drift=near,train_worst_same_family=min(rho[i] for i,_ in p),lower_bound=envelope,actual=float(rho[j]),slack=float(rho[j]-envelope)))
        print(dataset,fold,b,c,cert,flush=True)
    ids,g,U,F,S,di=dubai(archive)
    for transform,W,bs in [('log rank',U,[5,10,15]),('reciprocal rank',1/(np.exp2(1/U)-1),[10])]:
        for b in bs:
            for c in sorted(set([1,3,b])):ev('Dubai',transform,ids,g,W,F,S,b,c,np.arange(len(F)),np.array([],int),0)
    sources={}
    for city,path,years in [('Palo Alto',palo_path,[2018,2019,2020]),('Boulder',bp,[2020,2021,2022,2023])]:
        x,info=read_sessions(path,city);sources[city]=info
        for year in years:
            lastq=3 if city=='Boulder' and year==2023 else 4
            ids,g,U,F,S,ci,agg=cohort(x,year,lastq); fold=f'{year} holdout'
            cohorts.append(dict(dataset=city,fold=fold,**ci));agg.insert(0,'fold',fold);agg.insert(0,'dataset',city);aggs.append(agg)
            for b in [3,5,8]:
                for c in sorted(set([1,2,b])):
                    ev(city,fold,ids,g,U,F,S,b,c,np.arange(16),np.arange(16,len(F)),14)
    tables={'r02_summary':summ,'r02_scenarios':scenrows,'r02_portfolios':portfolios,'r02_drift':drift,'r02_cohorts':cohorts,'r02_skipped':skipped}
    for n,rows in tables.items():
        if rows: pd.DataFrame(rows).to_csv(out/(n+'.csv'),index=False)
        else: (out/(n+'.csv')).write_text('dataset,fold,budget,cap,reason\n')
    pd.concat(aggs,ignore_index=True).to_csv(out/'r02_station_quarter_aggregates.csv',index=False)
    (out/'r02_metadata.json').write_text(json.dumps({'sources':sources,'Dubai':di,'hashes':{**HASHES,'boulder.csv':BOULDER_HASH},'Boulder_url':BOULDER_URL,'protocol':'8 train quarters, stable training address, holdout fixed cohort; 2023Q1-Q3 only; kWh and positive-record counts; no later selection'},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,default=Path('cache'));p.add_argument('--out',type=Path,default=Path('results'));a=p.parse_args();experiment(a.cache,a.out)
