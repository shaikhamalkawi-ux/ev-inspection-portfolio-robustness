"""Jiaxing weekly inspection replay. Run: python r06.py Jiaxing_Dataset.zip results"""
import sys, json, itertools, hashlib, zipfile, math, time
from pathlib import Path
import numpy as np, pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint
EPS=1e-8; H=3
def oracle(w,g,b,c):
    order=np.argsort(-w,kind='stable'); use=[]; counts={}
    for i in order:
        k=g[i]
        if counts.get(k,0)<c:
            use.append(i); counts[k]=counts.get(k,0)+1
            if len(use)==b: break
    if len(use)!=b: raise ValueError("infeasible")
    x=np.zeros(len(w)); x[use]=1
    return x
def opt(w,g,b,c): return float(w@oracle(w,g,b,c))
def envelope(V,q,x): return float(np.min(np.max(V@x-q,axis=1)))
def solve_tuple(A,k,g,b,c):
    n=len(g); U=np.unique(g)
    mat=np.vstack([np.r_[np.ones(n),0],*[np.r_[g==j,0] for j in U], np.column_stack([A,-np.ones(len(A))])])
    lo=np.r_[b,np.full(len(U),-np.inf),k]; hi=np.r_[b,np.full(len(U),c),np.full(len(A),np.inf)]
    res=milp(np.r_[np.zeros(n),-1.],integrality=np.r_[np.ones(n),0],bounds=Bounds(np.r_[np.zeros(n),-np.inf],np.r_[np.ones(n),np.inf]),constraints=LinearConstraint(mat,lo,hi),options={'mip_rel_gap':1e-9})
    if not res.success: raise RuntimeError(res.message)
    x=np.rint(res.x[:n]); assert x.sum()==b and all(x[g==j].sum()<=c for j in U)
    val=float(np.min(A@x-k)); assert abs(val-res.x[-1])<3e-6
    return x
def direct(V,q,g,b,c,seed):
    # exact: min-family max-lag; upper bounds allow pruning without big-M
    F,L,n=V.shape; best=seed.copy(); score=envelope(V,q,best)
    u=np.array([[opt(V[f,l],g,b,c)-q[f,l] for l in range(L)] for f in range(F)])
    tuples=sorted(itertools.product(range(L),repeat=F),key=lambda t:-min(u[f,l] for f,l in enumerate(t)))
    solved=0
    for t in tuples:
        if min(u[f,l] for f,l in enumerate(t))<=score+EPS: break
        A=np.array([V[f,l] for f,l in enumerate(t)]); k=np.array([q[f,l] for f,l in enumerate(t)])
        x=solve_tuple(A,k,g,b,c); solved+=1; val=envelope(V,q,x)
        if val>score+EPS: best,score=x,val
    return best,score,solved
def load(path):
    h=hashlib.md5(Path(path).read_bytes()).hexdigest()
    if h!='d2f43f19a3cfd5d364f97225e5f5d3ab': raise ValueError('source MD5 mismatch')
    with zipfile.ZipFile(path) as z: d=pd.read_csv(z.open('Dataset/Charging_Data.csv'),encoding='ISO-8859-1',low_memory=False)
    end=pd.to_datetime(d['End Time'].str.strip(),errors='coerce'); start=pd.to_datetime(d['Start Time'].str.strip(),errors='coerce')
    e=d['Transaction power/kwh']; f=(d.is_system_issue==1)|(d.is_other_fault==1)
    good=end.notna()&start.notna()&(end>=start)&np.isfinite(e)&(e>=0)&d.is_abnormal.isin([0,1])&d.is_system_issue.isin([0,1])&d.is_other_fault.isin([0,1])
    a=pd.DataFrame({'end':end,'id':d['Charging Post ID'],'g':d['Location Information'].str.strip(),'E':e,'N':1,'F':f.astype(int),'B':d.is_abnormal}).loc[good].copy()
    counts={'source_rows':len(d),'valid_rows':len(a),'exact_duplicate_rows':int(d.duplicated().sum()),'negative_kwh':int((e<0).sum()),'end_before_start':int((end<start).sum()),'zero_kwh':int((e==0).sum()),'first_end':str(end.min()),'last_end':str(end.max()),'posts':int(a.id.nunique()),'locations':int(a.g.nunique()),'strict_fault_rows':int(a.F.sum()),'broad_abnormal_rows':int(a.B.sum()),'categories':d.end_cause.value_counts().to_dict(),'group_changes':int((a.groupby('id').g.nunique()>1).sum()),'source_md5':h}
    # Interior full Monday weeks, completed records only
    a['week']=a.end.dt.normalize()-pd.to_timedelta(a.end.dt.weekday,unit='D')
    startweek=a.week.min()+pd.Timedelta(days=7); lastweek=a.week.max()-pd.Timedelta(days=7)
    a=a[a.week.between(startweek,lastweek)]
    weeks=pd.date_range(startweek,lastweek,freq='7D'); ids=np.sort(a.id.unique())
    stable=a.groupby('id').g.nunique(); assert stable.max()==1
    groups=a.groupby('id').g.first().reindex(ids).astype('category').cat.codes.to_numpy()
    frames=[]
    for c in ['E','N','F','B']:
        frames.append(a.pivot_table(index='week',columns='id',values=c,aggfunc='sum',fill_value=0).reindex(index=weeks,columns=ids,fill_value=0).to_numpy(float))
    arr=np.array(frames)
    counts.update({'full_weeks':len(weeks),'first_week':str(weeks[0].date()),'last_week':str(weeks[-1].date()),'interior_rows':int(arr[1].sum()),'interior_strict_faults':int(arr[2].sum()),'interior_broad_faults':int(arr[3].sum()),'min_week_events':int(arr[1].sum(axis=1).min())})
    return arr,weeks,groups,counts
def replay(arr,weeks,groups,b,c,label):
    use=[0,1,2 if label=='system_pile' else 3]; drifts=[]; widths=[]; resid=[]; rows=[]; audits=[]; prev={}
    for t in range(H,len(weeks)):
        mask=np.all(arr[1,t-H:t]>0,axis=0); g=groups[mask]; raw=arr[use][:,t-H:t+1,:][:,:,mask]; past=raw[:,:H]; fut=raw[:,H]
        if sum(min(c,int((g==j).sum())) for j in np.unique(g))<b: audits.append({'week':str(weeks[t].date()),'reason':'infeasible'});continue
        norms=np.array([[opt(w,g,b,c) for w in p] for p in raw])
        if (norms[:,:H]<=0).any(): audits.append({'week':str(weeks[t].date()),'reason':'zero history oracle'});continue
        V=past/norms[:,:H,None]; x=oracle(V.mean(axis=(0,1)),g,b,c); choices={'mean':x,'energy_mean':oracle(V[0].mean(0),g,b,c),'fault_mean':oracle(past[2].mean(0),g,b,c),'fault_recent':oracle(past[2,-1],g,b,c),'recency':oracle((V*np.arange(1,H+1)[None,:,None]).sum((0,1)),g,b,c)}
        k=past[2].sum(0); n=past[1].sum(0); rate=(k+20*(k.sum()/n.sum()))/(n+20); choices['shrunk_rate']=oracle(rate*past[1,-1],g,b,c)
        choices['maximin']=solve_tuple(V.reshape(-1,len(g)),np.zeros(3*H),g,b,c)
        # mean a priori candidate policy: exact directional envelope
        calibrated=len(drifts)>=4; q=np.max(drifts[-12:],axis=0) if calibrated else None
        pw=np.max(widths[-12:],axis=0) if calibrated else None
        dx=x; px=x; ns=npair=0; L=None; pair=None
        if calibrated:
            dx,L,ns=direct(V,q,g,b,c,x)
            if L<=EPS: dx=x; L=max(0,envelope(V,q,x))
            # signed pair score; zero baseline is feasible and its conditional bound may be negative.
            px,pair,npair=direct(V,pw+V@x,g,b,c,x)
        choices['DDEO']=dx; choices['pair_candidate']=px
        choices['sharp_gate']=px if pair is not None and pair>EPS else x
        # fixed candidate DDEO. Residual is selected-policy historical signed optimism.
        S=envelope(V,V@x,dx); Q=None
        if len(resid)>=12:
            pastres=sorted(resid[-26:]); order=math.ceil((len(pastres)+1)*.9)
            if order<=len(pastres): Q=pastres[order-1]
        choices['empirical_gate']=dx if Q is not None and S-Q>EPS else x
        if (norms[:,H]<=0).any(): audits.append({'week':str(weeks[t].date()),'reason':'zero future oracle'});continue
        T=fut/norms[:,H,None]; delta=np.array([[opt(V[f,l]-T[f],g,b,c) for l in range(H)] for f in range(3)])
        width=delta+np.array([[opt(T[f]-V[f,l],g,b,c) for l in range(H)] for f in range(3)])
        assert np.all(width>=-EPS)
        Z=float(np.min(T@(dx-x))); residual=S-Z
        if calibrated:
            # Check exact realized width condition and conditional certificate validity
            pactual=envelope(V,width+V@x,px); assert pactual<=np.min(T@(px-x))+1e-7
            assert envelope(V,delta,dx)<=np.min(T@dx)+1e-7
        for m,sel in choices.items():
            v=T@sel; ids=np.flatnonzero(mask)[np.flatnonzero(sel)]; change=None if m not in prev else 1-len(set(ids)&set(prev[m]))/b; prev[m]=ids
            rows.append({'label':label,'week':str(weeks[t].date()),'b':b,'c':c,'method':m,'cohort':int(mask.sum()),'eligible_faults':float(fut[2].sum()),'worst':float(v.min()),'energy':float(v[0]),'sessions':float(v[1]),'fault':float(v[2]),'fault_share':float(fut[2]@sel/fut[2].sum()),'min_pair':float(np.min(T@(sel-x))),'changed':int(not np.array_equal(sel,x)),'replacement':change})
        audits.append({'week':str(weeks[t].date()),'calibrated':calibrated,'ddeo_bound':None if L is None else max(0,L),'ddeo_actual':float(np.min(T@dx)),'ddeo_drift_breaches':None if q is None else int((delta>q+EPS).sum()),'pair_bound':pair,'pair_actual':float(np.min(T@(px-x))),'pair_drift_breaches':None if pw is None else int((width>pw+EPS).sum()),'optimism':S,'residual':residual,'q90':Q,'empirical_lower':None if Q is None else S-Q,'ddeo_min_pair':Z,'tuple_solves':ns,'pair_tuple_solves':npair})
        drifts.append(delta); widths.append(width); resid.append(residual)
    return rows,audits
def main():
    arr,weeks,g,meta=load(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True); (out/'intake.json').write_text(json.dumps(meta,indent=2)); print(json.dumps(meta,indent=2),flush=True)
    R=[]; A=[]
    for b,c,label in [(5,2,'system_pile'),(3,2,'system_pile'),(10,2,'system_pile'),(20,3,'system_pile'),(5,5,'system_pile'),(5,2,'all_abnormal')]:
        ts=time.time(); r,a=replay(arr,weeks,g,b,c,label); R+=r; A += [dict(x,b=b,c=c,label=label) for x in a]; pd.DataFrame(R).to_csv(out/'origins.csv',index=False);pd.DataFrame(A).to_csv(out/'audit.csv',index=False); print(b,c,label,len(r),round(time.time()-ts,2),flush=True)
    df=pd.DataFrame(R); summary=df.groupby(['label','b','c','method']).agg(n=('worst','size'),worst=('worst','mean'),energy=('energy','mean'),sessions=('sessions','mean'),fault=('fault','mean'),fault_share=('fault_share','mean'),min_pair=('min_pair','mean'),losses=('min_pair',lambda x:int((x<-EPS).sum())),switches=('changed','sum'),replacement=('replacement','mean')).reset_index()
    summary.to_csv(out/'summary.csv',index=False)
if __name__=='__main__': main()
