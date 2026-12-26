"""Secondary outage-entry outcome: only adjacent known five-minute status transitions.
Month boundary transitions omitted; conflicts and unknown are not treated as prior operation.
Uses same fixed panel, same months, no change to primary duration outcome.
"""
import sys,json
from pathlib import Path
import numpy as np,pandas as pd,pyarrow as pa,pyarrow.compute as pc,pyarrow.parquet as pq
from concurrent.futures import ProcessPoolExecutor
from swiss_aggregate import panel,ALL
def one(task):
 root,mo,ids=task;root=Path(root);p=pq.ParquetFile(root/(mo+'.parquet'));vset=pa.array(ids,type=pa.large_string());pieces=[]
 for batch in p.iter_batches(batch_size=1_000_000,columns=['datetime','EvseID','EVSEStatus'],use_threads=True):
  q=batch.filter(pc.is_in(batch.column(1),value_set=vset))
  if len(q):
   x=q.to_pandas();x['slot']=x.datetime.dt.floor('5min');pieces.append(x[['slot','EvseID','EVSEStatus']])
 d=pd.concat(pieces,ignore_index=True);d['s']=d.EVSEStatus.map({x:i+1 for i,x in enumerate(ALL)}).fillna(0).astype('int8')
 a=d.groupby(['EvseID','slot'],sort=False,observed=True).s.agg(['min','max']).reset_index();a['s']=a['min'].where(a['min']==a['max'],0);a=a.sort_values(['EvseID','slot'])
 prev=a.groupby('EvseID',sort=False).s.shift();delta=a.groupby('EvseID',sort=False).slot.diff()
 onset=(a.s==4)&prev.isin([1,2,3])&(delta==pd.Timedelta(minutes=5))
 a['week']=a.slot.dt.normalize()-pd.to_timedelta(a.slot.dt.weekday,unit='D')
 q=a.loc[onset].groupby(['week','EvseID']).size().rename('onsets').reset_index()
 q.to_csv(root/(mo+'_onsets.csv'),index=False);print(mo,len(q),int(onset.sum()),flush=True);return int(onset.sum())
def main():
 root=Path(sys.argv[1]);out=Path(sys.argv[2]);m=panel(root);ids=m.EvseID.tolist();tasks=[(str(root),f'2025-{i:02d}',ids) for i in range(1,13)]
 with ProcessPoolExecutor(max_workers=3) as e:counts=list(e.map(one,tasks))
 d=pd.concat([pd.read_csv(root/(t[1]+'_onsets.csv')) for t in tasks],ignore_index=True);d['week']=pd.to_datetime(d.week)
 z=np.load(out/'swiss_panel_private.npz');weeks=pd.DatetimeIndex(z['weeks']);d=d.groupby(['week','EvseID']).onsets.sum().reset_index()
 z2=d.pivot(index='week',columns='EvseID',values='onsets').reindex(index=weeks,columns=ids).fillna(0).to_numpy(float)
 np.savez_compressed(out/'swiss_onset_private.npz',arr=np.array([z['arr'][0],z2]),known=z['known'],groups=z['groups'],weeks=z['weeks'])
 audit={'total_month_entries':sum(counts),'full_week_entries':int(z2.sum()),'definition':'OutOfService after Available/Occupied/Reserved in immediately preceding 5-minute local slot; intra-month only; conflicts/unknown and gaps excluded'}
 (out/'swiss_onset_intake.json').write_text(json.dumps(audit,indent=2));print(audit,flush=True)
if __name__=='__main__':main()
