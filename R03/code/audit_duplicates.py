from pathlib import Path
import pandas as pd, argparse, json
p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
d=pd.read_csv(a.cache/'boulder.csv',low_memory=False)
key=[x for x in d if x!='ObjectId2']
dup=d.duplicated(key);dt=pd.to_datetime(d.Start_Date___Time,format='%m/%d/%Y %H:%M',errors='coerce').fillna(pd.to_datetime(d.Start_Date___Time,format='%Y-%m-%d %H:%M:%S',errors='coerce'))
q=dt.dt.to_period('Q').astype(str)
x=pd.DataFrame({'quarter':q,'raw_rows':1,'exact_duplicates':dup.astype(int),'positive_duplicate_rows':(dup & (pd.to_numeric(d.Energy__kWh_,errors='coerce')>0)).astype(int)}).groupby('quarter').sum().reset_index()
x.to_csv(a.out/'boulder_duplicate_by_quarter.csv',index=False)
z={'ObjectId2_unique':bool(d.ObjectId2.is_unique),'ObjectID_unique':bool(d.ObjectID.is_unique),'raw':len(d),'exact_duplicate_rows_excluding_ObjectId2':int(dup.sum()),'distinct_ObjectID':int(d.ObjectID.nunique()),'rows_with_nonunique_ObjectID':int(d.ObjectID.duplicated(keep=False).sum()),'duplicate_positive_rows':int(x.positive_duplicate_rows.sum())}
(a.out/'boulder_duplicate_audit.json').write_text(json.dumps(z,indent=2));print(z)
