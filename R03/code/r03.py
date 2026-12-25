"""Past-only quarterly policy evaluation; run from any cwd, raw cache private."""
import argparse, hashlib, json, platform, urllib.request
from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd
import scipy
from run import greedy, solve, HASHES, filehash
from r02 import BOULDER_HASH, BOULDER_URL
SOURCES={
 'Palo Alto':('palo.csv',HASHES['palo.csv'],'https://data.paloalto.gov/datasets/194693-electric-vehicle-charging-station-usage-july-2011-dec-2020.download/','America/Los_Angeles'),
 'Boulder':('boulder.csv',BOULDER_HASH,BOULDER_URL,'America/Denver'),
 'Norway':('norway.csv','48c15189e2c1acca7a34d4e3789b1d615ddd091849a9803ae39aee8aec474ed2','https://zenodo.org/records/13896176/files/Dataset1_charging_reports.csv?download=1','Europe/Oslo')}
MIRROR='https://raw.githubusercontent.com/EQuBitC18/NeuralODE_EVLoadForecasting/main/Dataset1_charging_reports.csv'
FAMILIES=['kWh','positive_records']
THRESHOLDS=[.75,1.,1.25]
# Published charging-report collection periods, not inferred from missing activity.
NORWAY_PERIODS={'ASK':('2018-11-15','2020-02-03'),'BAR':('2018-09-07','2020-02-03'),'BAR_2':('2020-02-04','2021-08-06'),'BER':('2019-10-31','2020-02-03'),'BOD':('2018-10-24','2020-02-02'),'KRO':('2021-01-15','2021-05-06'),'OSL_1':('2019-10-08','2020-02-02'),'OSL_2':('2019-11-25','2020-02-02'),'OSL_S':('2018-02-06','2020-02-03'),'OSL_T':('2019-11-15','2021-03-29'),'TRO':('2019-03-08','2020-02-03'),'TRO_R':('2018-12-21','2020-01-31')}

def fetch(cache,city):
    name,sha,url,_=SOURCES[city]; p=cache/name
    if not p.exists():
        try: urllib.request.urlretrieve(url,p)
        except Exception:
            if city!='Norway': raise
            urllib.request.urlretrieve(MIRROR,p)
    if filehash(p)!=sha: raise ValueError(f'{city}: source hash mismatch, no substitution')
    return p

def read(city,path,freq="Q"):
    raw=pd.read_csv(path,sep=';' if city=='Norway' else ',',decimal=',' if city=='Norway' else '.',low_memory=False)
    n=len(raw)
    # ArcGIS generated object identifier not part of transaction content.
    dedup_cols=list(raw.columns)
    if city=='Boulder': dedup_cols.remove('ObjectId2')
    raw=raw.drop_duplicates(subset=dedup_cols)
    duplicates=n-len(raw)
    cols={'Palo Alto':['Station Name','Address 1','Start Date','Energy (kWh)'],
          'Boulder':['Station_Name','Address','Start_Date___Time','Energy__kWh_'],
          'Norway':['location','location','plugin_time','energy_session']}[city]
    d=pd.DataFrame({k:raw[c] for k,c in zip(['station','group','date','kwh'],cols)})
    d['date']=pd.to_datetime(d.date,format='mixed' if city=='Norway' else '%m/%d/%Y %H:%M',errors='coerce')
    if city!='Norway':
        d['date']=d.date.fillna(pd.to_datetime(raw[cols[2]],format='%Y-%m-%d %H:%M:%S',errors='coerce'))
    # Norway paper reports local timestamps; municipal timestamps also local. No inferred UTC offset.
    for k in ['station','group']: d[k]=d[k].astype('string').str.strip().str.upper()
    d['kwh']=pd.to_numeric(d.kwh,errors='coerce')
    hasdate=d.date.notna(); timed=d[hasdate].copy()
    timed['quarter']=timed.date.dt.to_period(freq)
    timed['day']=timed.date.dt.normalize()
    coverage=timed.groupby('quarter').day.nunique()
    lo,hi=timed.day.min(),timed.day.max()
    cov=[]
    for q in pd.period_range(lo.to_period(freq),hi.to_period(freq),freq=freq):
        days=(q.end_time.normalize()-q.start_time.normalize()).days+1
        obs=int(coverage.get(q,0))
        full=(lo<=q.start_time.normalize() and hi>=q.end_time.normalize())
        cov.append(dict(city=city,quarter=str(q),days=days,observed_days=obs,coverage=obs/days,archive_boundary_complete=bool(full),pass_gate=bool(full and obs/days>=.8)))
    k=d.kwh
    ids=d.station.notna() & d.group.notna() & d.station.ne('') & d.group.ne('')
    valid=hasdate & ids & np.isfinite(k)&k.gt(0)
    clean=d.loc[valid,['station','group','date','kwh']].copy();clean['quarter']=clean.date.dt.to_period(freq)
    info=dict(raw_rows=n,duplicates=duplicates,after_dedup=len(d),positive_valid=int(valid.sum()),invalid_date=int((~hasdate).sum()),invalid_id_or_group=int((~ids).sum()),nonpositive_energy=int(k.le(0).sum()),nonfinite_energy=int((~np.isfinite(k)).sum()),raw_units=int(d.station.nunique()),raw_groups=int(d.group.nunique()),first_day=str(lo.date()),last_day=str(hi.date()),sha256=filehash(path),timezone=SOURCES[city][3],timezone_handling='recorded local calendar; no UTC conversion or invented offset')
    if city=='Norway': info['duplicate_session_ids_after_exact_dedup']=int(raw.session_id.duplicated().sum()); assert info['duplicate_session_ids_after_exact_dedup']==0
    return clean,cov,info

def oracle(u,g,b,c): return float(u[greedy(u,g,b,c)].sum())
def normal(u,g,b,c):
    o=np.array([oracle(v,g,b,c) for v in u.T]); v=np.divide(u,o,out=np.full_like(u,np.nan),where=o>0)
    return v,o
def delta(a,z,g,b,c): return max(0.,oracle(a-z,g,b,c))
def scores(v,idx): return v[idx].sum(axis=0)
def envelope(r,ds): return np.maximum(0,(r.reshape(4,2)-ds).max(axis=0))
def feasible(g,b,c): return sum(min(c,int(n)) for n in pd.Series(g).value_counts())>=b
def fmt_id(i): return str(i)
def execute(cache,out,monthly=False):
    out.mkdir(parents=True,exist_ok=True); cache.mkdir(parents=True,exist_ok=True)
    rows=defaultdict(list); metadata={}; solver_gaps=[]; checks=0
    for city in (["Norway"] if monthly else SOURCES):
        freq="M" if monthly else "Q"
        x,cov,info=read(city,fetch(cache,city),freq);metadata[city]=info;rows['coverage']+=cov
        print(city,info,flush=True)
        gate={pd.Period(r['quarter'],freq):r['pass_gate'] for r in cov}; allq=sorted(gate)
        h=defaultdict(list);prev={}
        # Persistent private-safe pseudonyms for Norway (location codes are published, but not needed publicly).
        unitmap={s:f'U{i+1:03d}' for i,s in enumerate(sorted(x.station.unique()))}
        groupmap={s:f'G{i+1:03d}' for i,s in enumerate(sorted(x.group.unique()))}
        for q in allq:
            qs=[q-i for i in range(4,0,-1)]
            if not all(gate.get(t,False) for t in qs+[q]):
                rows['skipped'].append(dict(city=city,quarter=str(q),budget='',cap='',reason='incomplete training or holdout network coverage'))
                continue
            tr=x[x.quarter.isin(qs)]; te=x[x.quarter.eq(q)]
            a=tr.groupby('station').agg(nq=('quarter','nunique'),ng=('group','nunique'))
            ids=sorted(a.index[(a.nq==4)&(a.ng==1)]); g=tr.drop_duplicates('station').set_index('station').reindex(ids).group.to_numpy(str)
            # Only complete documented training monitoring intervals qualify at decision time.
            if city=='Norway':
                ids=[s for s in ids if pd.Timestamp(NORWAY_PERIODS[s][0])<=qs[0].start_time.normalize()]
                g=tr.drop_duplicates('station').set_index('station').reindex(ids).group.to_numpy(str)
            cohort=tr[tr.station.isin(ids)]; test=te[te.station.isin(ids)]
            agg=pd.concat([cohort,test]).groupby(['station','quarter']).kwh.agg(['sum','size']).reindex(pd.MultiIndex.from_product([ids,qs+[q]],names=['station','quarter']),fill_value=0)
            u=np.column_stack([agg[m].unstack().reindex(index=ids,columns=qs+[q],fill_value=0)[t].to_numpy(float) for t in qs+[q] for m in ['sum','size']]) if ids else np.empty((0,10))
            addr_changed=int((test.group!=test.station.map(dict(zip(ids,g)))).sum())
            new=len(set(te.station)-set(tr.station)); absent=len(set(ids)-set(test.station))
            cohortinfo=dict(city=city,quarter=str(q),units=len(ids),groups=len(set(g)),train_records=len(cohort),test_records=len(test),newly_observed_units=new,other_test_units=len(set(te.station)-set(ids)),unobserved_eligible_units=absent,changed_group_records=addr_changed)
            if city=='Norway':
                incomplete=[s for s in ids if pd.Timestamp(NORWAY_PERIODS[s][1])<q.end_time.normalize()]
                cohortinfo['documented_incomplete_holdout_units']=len(incomplete)
                if incomplete:
                    rows['cohorts'].append(cohortinfo)
                    rows['skipped'].append(dict(city=city,quarter=str(q),budget='',cap='',reason='documented Norway monitoring ends during/before holdout; unknown, not zero'))
                    continue
            rows['cohorts'].append(cohortinfo)
            for i,s in enumerate(ids):
                for j,t in enumerate(qs+[q]):
                    rows['aggregates'].append(dict(city=city,quarter=str(q),unit=unitmap[s],group=groupmap[g[i]],scenario_quarter=str(t),split='test' if t==q else 'train',kwh=u[i,2*j],count=int(u[i,2*j+1])))
            for b in ((1,2,3) if monthly else (3,5,8)):
              for c in ([b] if city=='Norway' else sorted({1,2,b})):
                key=(b,c); base=dict(city=city,quarter=str(q),budget=b,cap=c)
                if not feasible(g,b,c):
                    rows['skipped'].append(dict(**base,reason='infeasible training-defined cohort'));continue
                # normalize train before decision; retrospective normalization is evaluation only.
                v,o=normal(u[:,:8],g,b,c)
                if np.any(~np.isfinite(v)): rows['skipped'].append(dict(**base,reason='zero training oracle'));continue
                nominal=greedy(u[:,6],g,b,c); mean=greedy(v.mean(1),g,b,c)
                robust,cert=solve(v,g,b,c,np.tile(FAMILIES,4)); solver_gaps.append(cert['gap'])
                assert cert['gap']<=1e-5
                methods={'nominal':nominal,'mean':mean,'maximin':robust}
                hist=h[key]; calibrated=len(hist)>=2
                ds=np.max(np.stack([z[1] for z in hist]),axis=0) if calibrated else np.full((4,2),np.nan)
                assert all(t<q for t,_ in hist)
                bounds={}
                for multiplier in THRESHOLDS:
                    label='switch_'+str(multiplier)
                    mm=mean
                    if calibrated:
                        bm=envelope(scores(v,mean),ds*multiplier);br=envelope(scores(v,robust),ds*multiplier)
                        if br.min()>bm.min()+1e-8: mm=robust
                        bounds[label]=envelope(scores(v,mm),ds*multiplier)
                    methods[label]=mm
                z,ot=normal(u[:,8:],g,b,c); _,ou=normal(u[:,8:],g,b,b)
                if not np.isfinite(z).all():
                    rows['skipped'].append(dict(**base,reason='zero test oracle; undefined ratio'));continue
                actualD=np.array([[delta(v[:,2*j+f],z[:,f],g,b,c) for f in range(2)] for j in range(4)])
                for j,t in enumerate(qs):
                    for f,fam in enumerate(FAMILIES):
                        rows['drift'].append(dict(**base,lag=4-j,family=fam,last_calibration_quarter=str(hist[-1][0]) if hist else '',calibration_n=len(hist),empirical_delta=ds[j,f],actual_delta=actualD[j,f],exceeds=bool(actualD[j,f]>ds[j,f]+1e-8) if calibrated else None))
                rng=np.random.default_rng(np.random.SeedSequence([13103,allq.index(q),b,c,list(SOURCES).index(city)]))
                rand=[greedy(rng.random(len(ids)),g,b,c) for _ in range(100)]
                randomret=np.array([scores(z,i) for i in rand]); randomun=np.array([scores(u[:,8:],i)/ou for i in rand])
                rr=np.min(randomret,axis=1)
                rows['metrics'].append(dict(**base,method='random100',selected='random permutations',calibrated=calibrated,retention_kwh=randomret[:,0].mean(),retention_count=randomret[:,1].mean(),worst=rr.mean(),mean=randomret.mean(),random_p05=np.quantile(rr,.05),random_p95=np.quantile(rr,.95),unrestricted_worst=randomun.min(1).mean(),cap_ratio_kwh=ot[0]/ou[0],cap_ratio_count=ot[1]/ou[1],replacement=np.nan,empirical_bound=np.nan,empirical_failure=None,exact_bound=np.nan,primary_gap=np.nan))
                for m,idx in methods.items():
                    assert len(idx)==b and max(pd.Series(g[idx]).value_counts())<=c
                    r=scores(z,idx); r0=scores(v,idx); rb=envelope(r0,actualD)
                    assert np.all(rb<=r+1e-8) and np.all(r<=1+1e-8);checks+=2
                    rb_est=bounds.get(m,np.full(2,np.nan))
                    fail=bool(np.any(rb_est>r+1e-8)) if np.isfinite(rb_est).all() else None
                    chosen=set(unitmap[ids[i]] for i in idx)
                    last=prev.get((b,c,m)); replacement=(1-len(last[1]&chosen)/b) if last and last[0]==q-1 else np.nan
                    prev[(b,c,m)]=(q,chosen)
                    selected='maximin' if m.startswith('switch') and np.array_equal(np.sort(idx),np.sort(robust)) and not np.array_equal(np.sort(mean),np.sort(robust)) else ('mean' if m.startswith('switch') else m)
                    rows['metrics'].append(dict(**base,method=m,selected=selected,calibrated=calibrated,retention_kwh=r[0],retention_count=r[1],worst=r.min(),mean=r.mean(),random_p05=np.nan,random_p95=np.nan,unrestricted_worst=(scores(u[:,8:],idx)/ou).min(),cap_ratio_kwh=ot[0]/ou[0],cap_ratio_count=ot[1]/ou[1],replacement=replacement,empirical_bound=rb_est.min(),empirical_failure=fail,exact_bound=rb.min(),primary_gap=cert['gap'] if m=='maximin' else np.nan))
                    for i in idx: rows['portfolios'].append(dict(**base,method=m,unit=unitmap[ids[i]],group=groupmap[g[i]]))
                    for f,fam in enumerate(FAMILIES): rows['families'].append(dict(**base,method=m,family=fam,actual=r[f],oracle=ot[f],unrestricted_oracle=ou[f],utility=scores(u[:,8:],idx)[f],exact_bound=rb[f],empirical_bound=rb_est[f],empirical_failure=bool(rb_est[f]>r[f]+1e-8) if np.isfinite(rb_est[f]) else None))
                # Only after evaluating holdout: add to history for later quarter.
                h[key].append((q,actualD))
            print(city,q,'eligible',len(ids),flush=True)
    for name,data in rows.items(): pd.DataFrame(data).to_csv(out/(name+'.csv'),index=False)
    m=pd.DataFrame(rows['metrics']); p=m.pivot(index=['city','quarter','budget','cap'],columns='method',values='worst').reset_index()
    summaries=[]
    for city,t in p.groupby('city'):
        for method in ['nominal','maximin','switch_0.75','switch_1.0','switch_1.25','random100']:
            diff=t[method]-t['mean']; w=m[(m.city==city)&(m.method==method)]
            summaries.append(dict(city=city,method=method,configs=len(t),quarters=t.quarter.nunique(),mean_worst=w.worst.mean(),minimum_worst=w.worst.min(),mean_both=w['mean'].mean(),mean_diff_vs_mean=diff.mean(),wins=int((diff>1e-6).sum()),ties=int((abs(diff)<=1e-6).sum()),losses=int((diff<-1e-6).sum()),replacement=w.replacement.mean(),calibrated_configs=int(w.calibrated.sum()),empirical_bound_rows=int(w.empirical_bound.notna().sum()),empirical_failures=int(w.empirical_failure.eq(True).sum()),switched=int(w.selected.eq('maximin').sum()) if method.startswith('switch') else None))
        w=m[(m.city==city)&(m.method=='mean')]
        summaries.append(dict(city=city,method='mean',configs=len(t),quarters=t.quarter.nunique(),mean_worst=w.worst.mean(),minimum_worst=w.worst.min(),mean_both=w['mean'].mean(),mean_diff_vs_mean=0,wins=0,ties=len(t),losses=0,replacement=w.replacement.mean(),calibrated_configs=int(w.calibrated.sum())))
    pd.DataFrame(summaries).to_csv(out/'summary.csv',index=False)
    stats={'sources':metadata,'configs':len(p),'exact_bounds_checked':checks,'max_solver_gap':max(solver_gaps,default=None),'runtime':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__},'protocol_sha256':filehash(Path(__file__).parent/('NORWAY_MONTHLY_PROTOCOL.md' if monthly else 'PROTOCOL.md')),'frequency':('month' if monthly else 'quarter')}
    (out/'metadata.json').write_text(json.dumps(stats,indent=2)); print(json.dumps(stats,indent=2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--monthly',action='store_true');a=p.parse_args();execute(a.cache,a.out,a.monthly)
