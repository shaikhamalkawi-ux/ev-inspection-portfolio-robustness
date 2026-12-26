"""R07 anchored EVSE benchmark. No raw records are published."""
import itertools,sys,json,time,math,hashlib,zipfile
from pathlib import Path
import numpy as np,pandas as pd
from scipy.optimize import milp,Bounds,LinearConstraint
from sklearn.ensemble import HistGradientBoostingRegressor
H=3; EPS=1e-8; TAU=.10; K=2
CORE=('AC Input Failure','AC switching device failure','DC Output Fault','DC switching device failure','Failure of non-system control loop components and assemblies','Power conversion unit failure')
EXT=CORE+('Other faults of the charging pile','System communications failure')
def oracle(w,g,b,c):
 order=np.argsort(-w,kind='stable');sel=[];num={}
 for i in order:
  if num.get(g[i],0)<c:
   sel.append(i);num[g[i]]=num.get(g[i],0)+1
   if len(sel)==b:break
 if len(sel)!=b:raise ValueError('infeasible')
 x=np.zeros(len(w));x[sel]=1;return x
def opt(w,g,b,c):return float(w@oracle(w,g,b,c))
def local_supports(w,g,b,c,y):
 """Exact objective maxima for each allowance 0..b. Polynomial group DP."""
 dp=np.full((b+1,b+1),-np.inf);dp[0,0]=0
 for group in np.unique(g):
  z=g==group;old=np.sort(w[z&(y>0.5)])[::-1][:c];new=np.sort(w[z&(y<.5)])[::-1][:c]
  oc=np.r_[0,np.cumsum(old)];nc=np.r_[0,np.cumsum(new)]
  prev=dp;dp=prev.copy()
  for i in range(len(oc)):
   for j in range(len(nc)):
    a=i+j
    if not a or a>c or a>b:continue
    dp[a:,j:]=np.maximum(dp[a:,j:],prev[:b+1-a,:b+1-j]+oc[i]+nc[j])
 ans=np.maximum.accumulate(dp[b]);assert np.isfinite(ans).all()
 return ans
def bound(d,g,b,c,y):
 loc=local_supports(d,g,b,c,y)-d@y
 anchored=opt(d,g,b,c)-d@y; uniform=opt(d,g,b,c)+opt(-d,g,b,c)
 assert loc[0]>=-1e-7 and np.all(np.diff(loc)>=-1e-7) and abs(loc[-1]-anchored)<1e-7 and anchored<=uniform+1e-7
 return np.maximum(loc,0),anchored,uniform
def constraints(g,b,c,y=None,k=None,A=None,lb=None):
 n=len(g);ug=np.unique(g)
 M=[np.ones(n),*(g==u for u in ug)];L=[b,*[-np.inf for u in ug]];U=[b,*[c for u in ug]]
 if y is not None and k is not None:M.append(1-y);L.append(-np.inf);U.append(k)
 if A is not None:
  for a,l in zip(A,lb):M.append(a);L.append(l);U.append(np.inf)
 return np.asarray(M,float),np.asarray(L,float),np.asarray(U,float)
def solve_linear(w,g,b,c,y=None,k=None,A=None,lb=None):
 M,L,U=constraints(g,b,c,y,k,A,lb)
 res=milp(-w,integrality=np.ones(len(w)),bounds=Bounds(np.zeros(len(w)),np.ones(len(w))),constraints=LinearConstraint(M,L,U),options={'mip_rel_gap':1e-9})
 if res.status==2:return None
 if not res.success:raise RuntimeError(res.message)
 x=np.rint(res.x);assert np.all(M@x>=L-2e-6) and np.all(M@x<=U+2e-6)
 return x
def maximin(V,g,b,c):
 A=V.reshape(-1,len(g));M,L,U=constraints(g,b,c)
 M=np.vstack([np.column_stack([M,np.zeros(len(M))]),np.column_stack([A,-np.ones(len(A))])]);L=np.r_[L,np.zeros(len(A))];U=np.r_[U,np.full(len(A),np.inf)]
 res=milp(np.r_[np.zeros(len(g)),-1.],integrality=np.r_[np.ones(len(g)),0],bounds=Bounds(np.zeros(len(g)+1),np.ones(len(g)+1)),constraints=LinearConstraint(M,L,U),options={'mip_rel_gap':1e-9})
 if not res.success:raise RuntimeError(res.message)
 x=np.rint(res.x[:-1]);assert abs((A@x).min()-res.x[-1])<2e-6;return x
def epsilon(P,y,g,b,c,k):
 # anchor is feasible; risk first with the predeclared activity tolerance
 x=solve_linear(P[-1],g,b,c,y,k,P[:-1],P[:-1]@y-TAU)
 assert x is not None
 return x
def cert_select(V,q,y,g,b,c,k):
 # exact max of risk envelope subject to activity envelopes (finite disjunction).
 # The reference itself has exactly zero gain regardless of loose lower bound.
 F,H,n=V.shape; bsl=V@y;qscore=np.zeros((F,H))
 for f in range(F):
  for j in range(H):qscore[f,j]=opt(V[f,j],g,b,c)-bsl[f,j]-q[f,j]
 best=y.copy();score=0.;solves=0
 for tup in sorted(itertools.product(range(H),repeat=F),key=lambda t:-qscore[-1,t[-1]]):
  if qscore[-1,tup[-1]]<=score+EPS:break
  if any(qscore[f,tup[f]] < -TAU-EPS for f in range(F-1)):continue
  A=np.array([V[f,tup[f]] for f in range(F-1)]);lb=np.array([bsl[f,tup[f]]+q[f,tup[f]]-TAU for f in range(F-1)])
  x=solve_linear(V[-1,tup[-1]],g,b,c,y,k,A,lb);solves+=1
  if x is None:continue
  B=np.max(V@(x-y)-q,axis=1)
  if np.all(B[:-1]>=-TAU-2e-6) and B[-1]>score+EPS:best,score=x,float(B[-1])
 return best,score,solves
def jiaxing(path):
 h=hashlib.md5(Path(path).read_bytes()).hexdigest();assert h=='d2f43f19a3cfd5d364f97225e5f5d3ab'
 with zipfile.ZipFile(path) as z:d=pd.read_csv(z.open('Dataset/Charging_Data.csv'),encoding='ISO-8859-1',low_memory=False)
 t=pd.to_datetime(d['End Time'].str.strip(),errors='coerce');start=pd.to_datetime(d['Start Time'].str.strip(),errors='coerce');e=d['Transaction power/kwh']
 good=t.notna()&start.notna()&(t>=start)&np.isfinite(e)&(e>=0)&d.is_abnormal.isin([0,1])&d.is_system_issue.isin([0,1])&d.is_other_fault.isin([0,1])
 a=pd.DataFrame({'end':t,'id':d['Charging Post ID'],'g':d['Location Information'].str.strip(),'energy':e,'transactions':1,'core':d.end_cause.isin(CORE).astype(int),'extended':d.end_cause.isin(EXT).astype(int),'broad':d.is_abnormal,'legacy':(d.is_system_issue.astype(bool)|d.is_other_fault.astype(bool)).astype(int),'cause':d.end_cause}).loc[good].copy()
 a['week']=a.end.dt.normalize()-pd.to_timedelta(a.end.dt.weekday,unit='D');lo=a.week.min()+pd.Timedelta(days=7);hi=a.week.max()-pd.Timedelta(days=7);a=a[a.week.between(lo,hi)]
 weeks=pd.date_range(lo,hi,freq='7D');ids=np.sort(a.id.unique());assert a.groupby('id').g.nunique().max()==1;g=a.groupby('id').g.first().reindex(ids).astype('category').cat.codes.to_numpy()
 cols=['energy','transactions','core','extended','broad','legacy'];arr=np.array([a.pivot_table(index='week',columns='id',values=k,aggfunc='sum',fill_value=0).reindex(index=weeks,columns=ids,fill_value=0).to_numpy(float) for k in cols])
 assert np.all(arr[2]<=arr[3]) and np.all(arr[3]<=arr[4])
 return arr,weeks,g,{'source_rows':len(d),'valid_rows':int(good.sum()),'interior_rows':len(a),'posts':len(ids),'locations':len(set(g)),'weeks':len(weeks),'scope_counts':{k:int(arr[cols.index(k)].sum()) for k in cols[2:]},'causes':a.cause.value_counts().to_dict(),'source_md5':h}
def feat(arr,t):
 # features exclusively from past periods, never use future labels.
 prior=arr[:,t-H:t,:];z=np.log1p(prior).transpose(2,0,1).reshape(arr.shape[-1],-1)
 rates=np.log1p((prior[-1].sum(0)+1)/(prior[0].sum(0)+1))
 return np.column_stack([z,rates,np.full(len(rates),math.sin(2*math.pi*t/52)),np.full(len(rates),math.cos(2*math.pi*t/52))])
def replay(arr,weeks,groups,eligible,valid_future,dataset,label,b,c,first):
 F,T,n=arr.shape; forecasts={}; rows=[];audit=[];past_bounds=[];past_resid=[];prev={};model=None;train_at=None;training=[]
 for t in range(H,T):
  ft=feat(arr,t); mask=eligible[t];g=groups[mask]
  # strictly earlier completed weeks provide training examples.
  if t>=first and (model is None or t%4==0) and t>=H+8 and training:
   X=np.vstack([a for a,y in training]);Y=np.concatenate([y for a,y in training])
   if len(Y)>=100 and Y.sum()>0:
    model=HistGradientBoostingRegressor(loss='poisson',max_iter=35,max_leaf_nodes=15,min_samples_leaf=25,l2_regularization=1,random_state=20261227).fit(X,Y);train_at=t
  if t<first:
   ok=mask&valid_future[t];training.append((ft[ok],arr[-1,t,ok]));continue
  if sum(min(c,int((g==i).sum())) for i in np.unique(g))<b:
   audit.append(dict(week=str(weeks[t].date()),reason='infeasible')); continue
  raw=arr[:,t-H:t+1,mask];past=raw[:,:H];future=raw[:,H]
  N=np.array([[opt(v,g,b,c) for v in x] for x in past])
  if (N<=0).any():
   audit.append(dict(week=str(weeks[t].date()),reason='zero history oracle'));ok=mask&valid_future[t];training.append((ft[ok],arr[-1,t,ok]));continue
  V=past/N[:,:,None];vmean=V.mean((0,1));y=oracle(vmean,g,b,c)
  risk=arr[-1,t-1,mask].copy() if model is None else np.maximum(model.predict(ft[mask]),0)
  rw=past[-1].sum(0);ex=past[0].sum(0);pred_rate=(rw+20*(rw.sum()/max(ex.sum(),1)))/(ex+20)*past[0,-1]
  P=np.vstack([(past[f]*np.arange(1,H+1)[:,None]).sum(0)/6 for f in range(F-1)]+[risk])
  PN=np.array([opt(z,g,b,c) for z in P]);P=P/np.where(PN>0,PN,1)[:,None]
  cand=epsilon(P,y,g,b,c,K);c1=epsilon(P,y,g,b,c,1);globalx=epsilon(P,y,g,b,c,b)
  anchor=y.copy();ids=np.flatnonzero(mask);repair=0
  if 'sticky' in prev:
   overlap=np.isin(ids,prev['sticky']).astype(float);anchor=oracle(2*overlap+vmean,g,b,c);repair=b-int(overlap@anchor)
  sticky=epsilon(P,anchor,g,b,c,K)
  q=np.max(past_bounds[-12:],axis=0) if len(past_bounds)>=4 else None
  cert,cs,ns=cert_select(V,q,y,g,b,c,K) if q is not None else (y,0.,0)
  dpred=P@(cand-y);Q=None
  if len(past_resid)>=12:
   v=sorted(past_resid[-26:]);idx=math.ceil(.9*(len(v)+1))
   if idx<=len(v):Q=v[idx-1]
  emp=cand if Q is not None and dpred[-1]-Q>EPS and np.all(dpred[:-1]-Q>=-TAU) else y
  choices={'mean':y,'activity':oracle(V[0].mean(0),g,b,c),'risk_recent':oracle(past[-1,-1],g,b,c),'risk_mean':oracle(past[-1].mean(0),g,b,c),'shrunk_rate':oracle(pred_rate,g,b,c),'maximin':maximin(V,g,b,c),'forecast_risk':oracle(P[-1],g,b,c),'local1':c1,'local2':cand,'global_epsilon':globalx,'sticky':sticky,'certificate_gate':cert,'empirical_gate':emp}
  fN=np.array([opt(v,g,b,c) for v in future]);full_risk=arr[-1,t].sum();elig_risk=future[-1].sum()
  # outcome visibility logged after choices, common across every policy
  coverage=float(valid_future[t,mask].mean()) if len(g) else 0
  # valid_future indicates individual >=80% known. For Swiss discard when <80% of cohort pass.
  if (dataset=='swiss' and coverage<.8) or (fN<=0).any():
   audit.append(dict(week=str(weeks[t].date()),reason='future reporting or zero oracle',valid_fraction=coverage,full_risk=full_risk,eligible_risk=elig_risk));ok=mask&valid_future[t];training.append((ft[ok],arr[-1,t,ok]));continue
  R=future/fN[:,None];L=np.zeros((F,H));A=L.copy();W=L.copy();L1=L.copy()
  for f in range(F):
   for l in range(H):
    v,aa,ww=bound(V[f,l]-R[f],g,b,c,y);L[f,l]=v[K];L1[f,l]=v[1];A[f,l]=aa;W[f,l]=ww
  # all method outcomes event-weighted and weekly share available; no fabricated reliability
  for m,x in choices.items():
   r=R@x;dx=R@(x-y);selected=ids[np.flatnonzero(x)];rep=None if m not in prev else 1-len(set(selected)&set(prev[m]))/b;prev[m]=selected
   rows.append(dict(week=str(weeks[t].date()),method=m,dataset=dataset,label=label,b=b,c=c,cohort=int(mask.sum()),full_risk=float(full_risk),eligible_risk=float(elig_risk),selected_risk=float(future[-1]@x),fault_share=float(future[-1]@x/elig_risk),full_share=float(future[-1]@x/full_risk),worst=float(r.min()),activity=float(r[0]),second_activity=None if F==2 else float(r[1]),risk=float(r[-1]),risk_gain=float(dx[-1]),min_activity_gain=float(dx[:-1].min()),noninferior=int(np.all(dx[:-1]>=-TAU-EPS)),changed=int(not np.array_equal(x,y)),replacement=rep,anchor_repair=repair if m=='sticky' else 0,reference_replacements=int((x*(1-y)).sum()),forecast_trained=int(model is not None)))
  actual=R@(cand-y);certdelta=R@(cert-y)
  audit.append(dict(week=str(weeks[t].date()),reason='ok',cohort=int(mask.sum()),full_risk=full_risk,eligible_risk=elig_risk,valid_fraction=coverage,width=float(W.mean()),anchored=float(A.mean()),local1=float(L1.mean()),local2=float(L.mean()),local_reduction=float((W-L).mean()),calibrated=int(q is not None),drift_breaches=None if q is None else int((L>q+EPS).sum()),cert_gain=cs,cert_actual=float(certdelta[-1]),cert_activity_min=float(certdelta[:-1].min()),cert_switch=int(not np.array_equal(cert,y)),cert_solves=ns,emp_q=Q,emp_switch=int(not np.array_equal(emp,y)),emp_actual_gain=float((R@(emp-y))[-1]),emp_activity_min=float((R@(emp-y))[:-1].min()),forecast_joint_error=float(np.max(dpred-actual))))
  past_bounds.append(L);past_resid.append(float(np.max(dpred-actual)))
  ok=mask&valid_future[t];training.append((ft[ok],arr[-1,t,ok]))
 return rows,audit
def main():
 mode=sys.argv[1];out=Path(sys.argv[3]);out.mkdir(exist_ok=True,parents=True)
 if mode=='jiaxing':
  arr,weeks,g,meta=jiaxing(sys.argv[2]);(out/'jiaxing_intake.json').write_text(json.dumps(meta,indent=2));print(meta,flush=True)
  eligible=np.zeros_like(arr[1],bool)
  for t in range(H,len(weeks)):eligible[t]=np.all(arr[1,t-H:t]>0,axis=0)
  valid=np.ones_like(eligible)
  settings=[('extended',3,5,2),('core',2,5,2),('broad',4,5,2),('legacy',5,5,2),('extended',3,3,2),('extended',3,10,3)]
  first=H
 else:
  z=np.load(sys.argv[2]);arr=z['arr'][:2];weeks=pd.DatetimeIndex(z['weeks']);g=z['groups'];valid=z['known']>=.8*2016
  eligible=np.zeros_like(valid)
  for t in range(H,len(weeks)):eligible[t]=np.all(valid[t-H:t],axis=0)
  settings=[('outofservice',1,5,2),('outofservice',1,3,2),('outofservice',1,10,3)];first=int(weeks.get_loc('2025-02-03'))
 R=[];A=[]
 for label,idx,b,c in settings:
  t0=time.time();raw=arr[[0,1,idx]] if mode=='jiaxing' else arr
  r,a=replay(raw,weeks,g,eligible,valid,mode,label,b,c,first);R+=r;A += [dict(x,dataset=mode,label=label,b=b,c=c) for x in a]
  pd.DataFrame(R).to_csv(out/(mode+'_origins.csv'),index=False);pd.DataFrame(A).to_csv(out/(mode+'_audit.csv'),index=False)
  print(mode,label,b,c,len(r),len(a),round(time.time()-t0,2),flush=True)
if __name__=='__main__':main()
