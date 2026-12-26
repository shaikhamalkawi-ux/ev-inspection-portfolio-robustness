"""Fixed Swiss panel; source country/site metadata Jan, status minutes in 2025."""
import hashlib,json,sys,time
from pathlib import Path
import numpy as np,pandas as pd,pyarrow as pa,pyarrow.compute as pc,pyarrow.parquet as pq
from extract_7z import extract
from concurrent.futures import ProcessPoolExecutor
KNOWN=['Available','Occupied','Reserved','OutOfService']; ALL=KNOWN+['Unknown','EvseNotFound']
def panel(root):
 m=pd.read_csv(root/'evse_details_2025-01.csv',dtype=str)
 m=m[(m.Country=='CHE')&m.EvseID.notna()&m.ChargingStationId.notna()]
 m=m[m.groupby('EvseID').ChargingStationId.transform('nunique')==1].drop_duplicates('EvseID')
 m=m.assign(hash=m.EvseID.map(lambda v:hashlib.sha256(('R07-swiss-2025|'+v).encode()).hexdigest())).sort_values('hash')
 return m.head(240)[['EvseID','ChargingStationId']]
def one(task):
 root,mo,ids=task;root=Path(root)
 src=root/(mo+'_charging.7z'); dest=root/(mo+'.parquet')
 if not dest.exists(): extract(src,dest)
 p=pq.ParquetFile(dest); vset=pa.array(ids,type=pa.large_string()); pieces=[]; count=0
 # Filter strings in Arrow before converting to pandas.
 for batch in p.iter_batches(batch_size=1_000_000,columns=['datetime','EvseID','EVSEStatus'],use_threads=True):
  take=pc.is_in(batch.column(1),value_set=vset); q=batch.filter(take)
  if len(q):
   x=q.to_pandas();x['slot']=x.datetime.dt.floor('5min');pieces.append(x[['slot','EvseID','EVSEStatus']]);count+=len(x)
 if not pieces: raise ValueError(mo+' no panel records')
 d=pd.concat(pieces,ignore_index=True)
 # Distinct EVSE/time slot with conflicting labels invalid, duplicated same label collapse.
 mapping={x:i+1 for i,x in enumerate(ALL)}
 d['s']=d.EVSEStatus.map(mapping).fillna(0).astype('int8')
 a=d.groupby(['EvseID','slot'],sort=False,observed=True).s.agg(['min','max','size']).reset_index()
 conflict=a['min']!=a['max'];a['s']=a['min'].where(~conflict,0)
 a['week']=a.slot.dt.normalize()-pd.to_timedelta(a.slot.dt.weekday,unit='D')
 result=a.groupby(['week','EvseID','s'],observed=True).size().unstack(fill_value=0).reset_index()
 for x in range(7):
  if x not in result:result[x]=0
 result=result.rename(columns={i+1:n for i,n in enumerate(ALL)}|{0:'ConflictOrOther'})
 result.to_csv(root/(mo+'_panel_week.csv'),index=False)
 meta={'month':mo,'source_rows':p.metadata.num_rows,'filtered_rows':count,'unique_slots':len(a),'duplicate_rows':int(count-len(a)),'conflicting_slots':int(conflict.sum()),'panel_evse_seen':int(d.EvseID.nunique())}
 print(meta,flush=True);(root/(mo+'_meta.json')).write_text(json.dumps(meta,indent=2))
 return meta
def main():
 root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
 m=panel(root);m.to_csv(root/'panel_private.csv',index=False)
 tasks=[(str(root),f'2025-{i:02d}',m.EvseID.tolist()) for i in range(1,13)]
 with ProcessPoolExecutor(max_workers=3) as e: audit=list(e.map(one,tasks))
 wk=pd.concat([pd.read_csv(root/(t[1]+'_panel_week.csv')) for t in tasks],ignore_index=True)
 cols=ALL+['ConflictOrOther'];wk=wk.groupby(['week','EvseID'])[cols].sum().reset_index();wk=wk[wk.week.between('2025-01-06','2025-12-22')]
 ids=m.EvseID.tolist(); weeks=pd.date_range('2025-01-06','2025-12-22',freq='7D');wk['week']=pd.to_datetime(wk.week)
 g=pd.factorize(m.ChargingStationId)[0];arr=[]
 for col in ['Occupied','OutOfService','Available','Reserved','Unknown','EvseNotFound','ConflictOrOther']:
  arr.append(wk.pivot(index='week',columns='EvseID',values=col).reindex(index=weeks,columns=ids).fillna(0).to_numpy(float))
 data=np.array(arr);known=data[:4].sum(0)
 np.savez_compressed(out/'swiss_panel_private.npz',arr=data,known=known,groups=g,weeks=weeks.astype(str).to_numpy(dtype='U10'))
 summary={'archive_scope':'2025 Jan-Dec, 12 files','source_rows':sum(x['source_rows'] for x in audit),'filtered_rows':sum(x['filtered_rows'] for x in audit),'unique_slots':sum(x['unique_slots'] for x in audit),'duplicate_rows':sum(x['duplicate_rows'] for x in audit),'conflicting_slots':sum(x['conflicting_slots'] for x in audit),'panel':len(m),'source_groups':int(len(set(g))),'full_weeks':len(weeks),'known_full_week_slots':int(known.sum()),'occupied_full_week_slots':int(data[0].sum()),'outofservice_full_week_slots':int(data[1].sum()),'unknown_or_no_record_note':'missing and unknown not outages','monthly':audit}
 (out/'swiss_intake.json').write_text(json.dumps(summary,indent=2));print('FINAL',summary,flush=True)
if __name__=='__main__':main()
