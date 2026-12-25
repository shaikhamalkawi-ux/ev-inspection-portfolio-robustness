"""Reproduce selected archived R02 rows from original raw snapshots."""
import argparse,json
from pathlib import Path
import pandas as pd
import numpy as np
from run import greedy,normalize,solve,family_weights,filehash,HASHES
from r02 import read_sessions,cohort,BOULDER_HASH
p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
ref=pd.read_csv(a.reference)
rows=[]
for city,src,yr in [('Palo Alto','palo.csv',2020),('Boulder','boulder.csv',2020)]:
    path=a.cache/src;assert filehash(path)==(HASHES[src] if src in HASHES else BOULDER_HASH)
    x,_=read_sessions(path,city);ids,g,u,f,s,_,_=cohort(x,yr)
    v,o=normalize(u,g,3,1)
    methods={'nominal':greedy(u[:,14],g,3,1),'family_mean':greedy(v[:,:16]@family_weights(f[:16]),g,3,1),'maximin':solve(v[:,:16],g,3,1,f[:16])[0]}
    for method,ix in methods.items():
        val=v[ix,16:].sum(0).min()
        expected=ref[(ref.dataset==city)&(ref.fold==f'{yr} holdout')&(ref.budget==3)&(ref.cap==1)&(ref.method==method)&(ref.split=='test')].worst.iloc[0]
        assert abs(val-expected)<2e-6
        rows.append(dict(city=city,holdout=yr,budget=3,cap=1,method=method,reproduced=val,archived=expected,absolute_difference=abs(val-expected)))
pd.DataFrame(rows).to_csv(a.out,index=False);print(pd.DataFrame(rows))
