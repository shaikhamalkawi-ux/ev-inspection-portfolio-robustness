"""R04 source adapters: raw private snapshots -> history-defined aggregate matrices."""
from pathlib import Path
import hashlib, json, zipfile
import numpy as np
import pandas as pd
HASHES={'acn.zip':'9135e3036ce844c31813538a79c84eef782309227b3420ae74d6741a55260c09','utrecht.zip':'762de99cfc53b25f911738452a69707542ab4ce323496122bc21978c2ceb4418','sfu.csv':'a0da7418e0d9899f5e1670d0656f1ecfe739d77ce8eb0ca4759f69750793ddfa','sfu_mirror.zip':'6c886c8353b8a95b2c910dd501f187d8a1f8db961d624d3087a2579b1b74d795'}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read_sources(raw):
    for fn,h in HASHES.items(): assert sha(raw/fn)==h,fn
    out={};info={}
    def finish(city,df,raw_n,duplicates,timezone,extras):
        df['station']=df.station.astype('string').str.strip();df['group']=df.group.astype('string').str.strip()
        df['kwh']=pd.to_numeric(df.kwh,errors='coerce')
        date=df.date.notna(); ident=df.station.notna()&df.group.notna()&df.station.ne('')&df.group.ne('')
        valid=date&ident&np.isfinite(df.kwh)&df.kwh.gt(0)
        info[city]={'raw_rows':raw_n,'duplicates':duplicates,'valid_positive':int(valid.sum()),'invalid_date':int((~date).sum()),'invalid_id_or_group':int((~ident).sum()),'nonpositive':int(df.kwh.le(0).sum()),'nonfinite_energy':int((~np.isfinite(df.kwh)).sum()),'raw_units':int(df.station.nunique()),'raw_groups':int(df.group.nunique()),'first_day':str(df.date.min().date()),'last_day':str(df.date.max().date()),'timezone':timezone,**extras}
        clean=df.loc[valid,['station','group','date','kwh']].copy();clean['quarter']=clean.date.dt.to_period('Q')
        # Coverage from any dated record, not just positive ones.
        out[city]=(clean,df.loc[date,'date'].dt.normalize())
    z=zipfile.ZipFile(raw/'utrecht.zip');d=pd.read_csv(z.open('202410DatasetEVOfficeParking_v0.csv'),sep=';')
    n=len(d);d=d.drop_duplicates()
    finish('Utrecht',pd.DataFrame(dict(station=d.evse_uid.astype(str),group=d.rail,date=pd.to_datetime(d.start_datetime,errors='coerce'),kwh=d.total_energy)),n,n-len(d),'Europe/Amsterdam recorded local; README',{'channels':int(d[['evse_uid','channel']].drop_duplicates().shape[0]),'globally_multigroup_units':int((d.groupby('evse_uid').rail.nunique()>1).sum()),'prefilter':'publisher excludes <1 kWh, <10 min, >24h; no user data used'})
    z=zipfile.ZipFile(raw/'acn.zip')
    for city in ('Caltech','JPL'):
        rows=[]
        for name in z.namelist():
            if name.startswith(city+'_') and name.endswith('.json'):
                j=json.loads(z.read(name))
                if '_items' in j: rows.extend(j['_items'])
        d=pd.DataFrame(rows);n=len(d)
        # Duplicate session IDs must agree on analysis fields.
        cols=['sessionID','stationID','clusterID','connectionTime','timezone','kWhDelivered']
        assert (d[cols].drop_duplicates().sessionID.value_counts()<=1).all()
        d=d.drop_duplicates('sessionID'); assert set(d.timezone)=={'America/Los_Angeles'}
        date=pd.to_datetime(d.connectionTime,format='%a, %d %b %Y %H:%M:%S GMT',utc=True,errors='coerce').dt.tz_convert('America/Los_Angeles').dt.tz_localize(None)
        finish(city,pd.DataFrame(dict(station=d.stationID,group=d.clusterID,date=date,kwh=d.kWhDelivered)),n,n-len(d),'UTC -> America/Los_Angeles',{'globally_multigroup_units':int((d.groupby('stationID').clusterID.nunique()>1).sum())})
    d=pd.read_csv(raw/'sfu.csv');n=len(d);assert d.session_id.is_unique
    date=pd.to_datetime(d.start_ts,unit='s',utc=True,errors='coerce').dt.tz_convert('America/Vancouver').dt.tz_localize(None)
    stated=pd.to_datetime(d.start_dt,errors='coerce');offsets=(stated-date).dt.total_seconds().value_counts().to_dict()
    finish('SFU',pd.DataFrame(dict(station=d.station_id,group=d.address,date=date,kwh=d.energy)),n,0,'UTC epoch -> America/Vancouver',{'stated_minus_converted_seconds':{str(k):int(v) for k,v in offsets.items()},'globally_multigroup_units':int((d.groupby('station_id').address.nunique()>1).sum())})
    return out,info

def cohorts(city,clean,days,gate,h=4):
    weekdays=gate.startswith('weekday');th={'strict80':.8,'weekday80':.8,'weekday60':.6,'weekday90':.9}[gate]
    lo,hi=days.min(),days.max();allq=list(pd.period_range(lo.to_period('Q'),hi.to_period('Q'),freq='Q'))
    cov=[];valid={};coh=[];a=[];skips=[]
    unitmap={s:f'U{i+1:03d}' for i,s in enumerate(sorted(clean.station.unique()))};gmap={s:f'G{i+1:03d}' for i,s in enumerate(sorted(clean.group.unique()))}
    for q in allq:
        calendar=pd.date_range(q.start_time.normalize(),q.end_time.normalize())
        if weekdays: calendar=calendar[calendar.dayofweek<5]
        obs=len(set(calendar)&set(days.unique())); full=lo<=q.start_time.normalize() and hi>=q.end_time.normalize()
        valid[q]=bool(full and obs/len(calendar)>=th)
        cov.append(dict(city=city,gate=gate,h=h,quarter=str(q),days=len(calendar),observed_days=obs,coverage=obs/len(calendar),archive_boundary_complete=bool(full),pass_gate=valid[q]))
    for q in allq:
        qs=[q-i for i in range(h,0,-1)]
        if not all(valid.get(t,False) for t in qs+[q]):
            skips.append(dict(city=city,gate=gate,h=h,quarter=str(q),reason='incomplete training or holdout record-day coverage'));continue
        tr=clean[clean.quarter.isin(qs)];te=clean[clean.quarter.eq(q)]
        c=tr.groupby('station').agg(nq=('quarter','nunique'),ng=('group','nunique'))
        ids=sorted(c.index[(c.nq==h)&(c.ng==1)]);g=tr.drop_duplicates('station').set_index('station').reindex(ids).group.to_numpy(str)
        cohort=tr[tr.station.isin(ids)];test=te[te.station.isin(ids)]
        coh.append(dict(city=city,gate=gate,h=h,quarter=str(q),units=len(ids),groups=len(set(g)),train_records=len(cohort),test_records=len(test),newly_observed_units=len(set(te.station)-set(tr.station)),other_test_units=len(set(te.station)-set(ids)),unobserved_eligible_units=len(set(ids)-set(test.station)),changed_group_records=int((test.group!=test.station.map(dict(zip(ids,g)))).sum())))
        agg=pd.concat([cohort,test]).groupby(['station','quarter']).kwh.agg(['sum','size']).reindex(pd.MultiIndex.from_product([ids,qs+[q]],names=['station','quarter']),fill_value=0).reset_index()
        for row in agg.itertuples(index=False):
            a.append(dict(city=city,gate=gate,h=h,quarter=str(q),unit=unitmap[row.station],group=gmap[dict(zip(ids,g))[row.station]],scenario_quarter=str(row.quarter),split='test' if row.quarter==q else 'train',kwh=row.sum,count=row.size))
    return pd.DataFrame(a),pd.DataFrame(cov),pd.DataFrame(coh),pd.DataFrame(skips),unitmap
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    sources,info=read_sources(args.raw);(args.out/'source_audit.json').write_text(json.dumps(info,indent=2))
    tables=[[],[],[],[]]
    for city,(data,days) in sources.items():
        for gate,h in [(g,4) for g in ['strict80','weekday80','weekday60','weekday90']]+[('weekday80',3),('weekday80',6)]:
            res=cohorts(city,data,days,gate,h)
            print(city,gate,h,'origins',res[2].shape[0],flush=True)
            for i in range(4):tables[i].append(res[i])
    for name,ts in zip(['external_aggregates','coverage','cohorts','coverage_skips'],tables):pd.concat(ts,ignore_index=True).to_csv(args.out/(name+'.csv'),index=False)
