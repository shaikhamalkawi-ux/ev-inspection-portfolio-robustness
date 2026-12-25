"""Provisional Canadian mirror. No inferred failures, no per-record data exported."""
from pathlib import Path
import json,zipfile,argparse
import numpy as np
import pandas as pd
from adapters import sha,HASHES
def run(raw,out):
    assert sha(raw/'sfu_mirror.zip')==HASHES['sfu_mirror.zip']
    z=zipfile.ZipFile(raw/'sfu_mirror.zip')
    s=pd.read_csv(z.open('Sessions.csv'));a=pd.read_csv(z.open('Alarms.csv'));m=pd.read_csv(z.open('Stations.csv'));n=pd.read_csv(z.open('Anomalies.csv'));author=pd.read_csv(raw/'sfu.csv')
    assert s.session_id.is_unique and author.session_id.is_unique
    cmp=author.merge(s,on='session_id',suffixes=('_a','_m'))
    fields=['station_id','port_no','start_ts','end_ts','energy','user_id','credential_id']
    agree={f:int((cmp[f+'_a'].eq(cmp[f+'_m'])|(cmp[f+'_a'].isna()&cmp[f+'_m'].isna())).sum()) for f in fields}
    assert (a.session_id.dropna()%1==0).all() and s.session_id.max()<2**53
    exact=a[a.session_id.notna()].merge(s,on='session_id',suffixes=('_a','_s'),validate='many_to_one')
    exact_valid=exact.station_id_a.eq(exact.station_id_s)&exact.port_no_a.eq(exact.port_no_s)&exact.alarm_ts.between(exact.start_ts,exact.end_ts)
    bins={k:t[['session_id','start_ts','end_ts']].to_numpy(np.int64) for k,t in s.groupby(['station_id','port_no'])}
    links=[];counts={}
    for row in a.itertuples(index=False):
        if pd.isna(row.port_no): lab='missing_port';sid=None
        elif (row.station_id,row.port_no) not in bins:lab='no_station_port_sessions';sid=None
        else:
            t=bins[row.station_id,row.port_no];match=t[(t[:,1]<=row.alarm_ts)&(t[:,2]>=row.alarm_ts)]
            if len(match)==1:lab='unique_interval';sid=int(match[0,0])
            elif len(match)>1:lab='ambiguous_interval';sid=None
            else:lab='out_of_interval';sid=None
        links.append((lab,sid))
    a[['link_status','matched_session']]=pd.DataFrame(links,index=a.index)
    a['day']=pd.to_datetime(a.alarm_ts,unit='s',utc=True).dt.tz_convert('America/Vancouver').dt.tz_localize(None).dt.normalize()
    a['quarter']=a.day.dt.to_period('Q').astype(str)
    linked=a[a.link_status.eq('unique_interval')].copy()
    def episodes(df,hours):
        t=df.sort_values('alarm_ts');return int((t.groupby(['station_id','alarm_type']).alarm_ts.diff().fillna(np.inf)>hours*3600).sum())
    summary={'status':'provisional third-party copy; publisher-byte confirmation absent','sessions':len(s),'author_sessions':len(author),'author_overlap':len(cmp),'additional_unverified_sessions':len(s)-len(cmp),'field_agreement':agree,'metadata_rows':len(m),'metadata_stations':m.station_id.nunique(),'missing_metadata_sessions':int((~s.station_id.isin(m.station_id)).sum()),'missing_metadata_station_ids':s.loc[~s.station_id.isin(m.station_id),'station_id'].nunique(),'alarms':len(a),'alarms_with_session_id':int(a.session_id.notna().sum()),'canonical_numeric_session_id_links':len(exact),'exact_id_station_port_interval_confirmed':int(exact_valid.sum()),'exact_id_conflicts':int((~exact_valid).sum()),'prior_intake_correction':'A string-vs-float key mismatch previously yielded zero matches; canonical integral numeric keys match all 6,646 nonempty IDs and independently agree on station, port and interval.','unique_interval_links':len(linked),'unique_interval_author_overlap':int(linked.matched_session.isin(author.session_id).sum()),'link_status':a.link_status.value_counts().to_dict(),'alarm_station_ids':int(a.station_id.nunique()),'uniquely_linked_station_ids':int(linked.station_id.nunique()),'anomaly_rows':len(n),'anomaly_ids_matching_sessions':int(n.session_id.isin(s.session_id).sum()),'alarm_first_day':str(a.day.min().date()),'alarm_last_day':str(a.day.max().date()),'all_events_episodes_1h':episodes(a,1),'all_events_episodes_24h':episodes(a,24),'linked_events_episodes_1h':episodes(linked,1),'linked_events_episodes_24h':episodes(linked,24),'alarm_endpoint':'WITHHELD: station-port metadata incomplete, no independently documented continuous alarm-monitoring interval or publisher verification; absence of alarm cannot be treated as zero. Aggregate event/link counts only.'}
    (out/'alarm_audit.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
    a.groupby(['quarter','link_status']).size().rename('events').reset_index().to_csv(out/'alarm_link_counts.csv',index=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    run(args.raw,args.out)
