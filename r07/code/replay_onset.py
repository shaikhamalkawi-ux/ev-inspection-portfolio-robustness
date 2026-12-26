import sys
from pathlib import Path
import numpy as np,pandas as pd
from r07 import replay,H
out=Path(sys.argv[1]);z=np.load(out/'swiss_onset_private.npz');arr=z['arr'];weeks=pd.DatetimeIndex(z['weeks']);g=z['groups'];valid=z['known']>=.8*2016
eligible=np.zeros_like(valid)
for t in range(H,len(weeks)):eligible[t]=np.all(valid[t-H:t],axis=0)
r,a=replay(arr,weeks,g,eligible,valid,'swiss','onset',5,2,int(weeks.get_loc('2025-02-03')))
pd.DataFrame(r).to_csv(out/'swiss_onset_origins.csv',index=False)
pd.DataFrame([dict(x,dataset='swiss',label='onset',b=5,c=2) for x in a]).to_csv(out/'swiss_onset_audit.csv',index=False)
print(len(r),len(a))
