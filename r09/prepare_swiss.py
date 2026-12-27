"""Build R09 weekly research-only input from verified R07 Swiss 12-month extraction.
No source EVSE or station IDs are written. Source: Santarromana et al., SwEVUL v1.0,
DOI 10.5281/zenodo.23449383; underlying Swiss Federal Office of Energy (SFOE).
Derived tables CC BY-NC 4.0, not original software's CC0 license.
Usage: python prepare_swiss.py INTAKE_DIR OUTPUT_DIR
First run the original R07 Swiss aggregation routines on all 2025 monthly archives and metadata.
"""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
def prepare(root,out):
 root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 panel=pd.read_csv(root/'panel_private.csv',dtype=str)
 ids=panel.EvseID.tolist();assert len(ids)==240 and panel.ChargingStationId.nunique()==240
 # The released labels are arbitrary; no original identifiers or station names.
 assets={id_:f'EV{i+1:03d}' for i,id_ in enumerate(ids)}
 wk=pd.concat([pd.read_csv(root/f'2025-{i:02d}_panel_week.csv') for i in range(1,13)],ignore_index=True)
 cols=['Occupied','OutOfService','Available','Reserved','Unknown','EvseNotFound','ConflictOrOther']
 wk=wk.groupby(['week','EvseID'])[cols].sum().reset_index()
 weeks=pd.date_range('2025-01-06','2025-12-22',freq='7D').strftime('%Y-%m-%d').tolist()
 grid=pd.MultiIndex.from_product([weeks,ids],names=['week','EvseID'])
 wk=wk.set_index(['week','EvseID']).reindex(grid,fill_value=0).reset_index()
 wk['known_slots']=wk[['Occupied','OutOfService','Available','Reserved']].sum(axis=1)
 wk['asset']=wk.EvseID.map(assets);wk['group']=wk.asset.str.replace('EV','G',regex=False)
 d=wk[['week','asset','group','Occupied','OutOfService','known_slots']].rename(columns={'Occupied':'activity_slots','OutOfService':'risk_slots'}).sort_values(['week','asset'])
 assert len(d)==12240 and d.known_slots.max()<=2016
 assert int(d.known_slots.sum())==18476703 and int(d.activity_slots.sum())==1673683 and int(d.risk_slots.sum())==2212491
 d.to_csv(out/'swiss_weekly_research.csv.gz',index=False,compression={'method':'gzip','mtime':0})
 p=d.pivot(index='asset',columns='week',values='risk_slots');a=d.pivot(index='asset',columns='week',values='activity_slots');v=d.pivot(index='asset',columns='week',values='known_slots')
 history=weeks[1:4];target=weeks[4]
 eligible=(v[history]>=.8*2016).all(axis=1);ids2=eligible[eligible].index
 z=pd.DataFrame({'asset':ids2,'group':[x.replace('EV','G') for x in ids2]})
 for j,week in enumerate(history,1):
  z[f'risk_w{j}']=p.loc[ids2,week].values
  z[f'activity1_w{j}']=a.loc[ids2,week].values
 z=z[['asset','group','risk_w1','risk_w2','risk_w3','activity1_w1','activity1_w2','activity1_w3']]
 z.to_csv(out/'swiss_example_2025-02-03.csv',index=False)
 assert len(ids2)==205
 print('Verified 12,240 weekly unit rows; original R07 full-week sums reproduced; first case 205 assets.')
if __name__=='__main__':prepare(*sys.argv[1:3])
