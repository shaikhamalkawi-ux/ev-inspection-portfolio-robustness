"""R04 exact directional-envelope optimization and chronological replay."""
from pathlib import Path
from collections import defaultdict
from itertools import combinations,product
import hashlib, math, time, json, argparse
import numpy as np
import pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import csr_matrix
from concurrent.futures import ProcessPoolExecutor
TOL=1e-8; CHECK=3e-6; SEED=20261226
OPTIONS={'mip_rel_gap':1e-9,'time_limit':30}
def greedy(v,g,b,c):
    used={};ix=[]
    for i in np.argsort(-v,kind='stable'):
        if used.get(g[i],0)<c:
            ix.append(i);used[g[i]]=used.get(g[i],0)+1
            if len(ix)==b:return np.array(ix)
    raise ValueError('infeasible')
def norm(u,g,b,c):
    o=np.array([u[greedy(v,g,b,c),j].sum() for j,v in enumerate(u.T)])
    return np.divide(u,o,out=np.full_like(u,np.nan),where=o>0),o
def score(v,x):return v[x].sum(axis=0)
def env(v,x,d):return np.maximum(0,(score(v,x).reshape(-1,2)-d).max(axis=0))
def direct_distance(v,z,g,b,c):
    return np.array([[max(0,(v[:,2*j+f]-z[:,f])[greedy(v[:,2*j+f]-z[:,f],g,b,c)].sum()) for f in range(2)] for j in range(v.shape[1]//2)])
def feasible(g,b,c):return sum(min(c,int(n)) for n in np.unique(g,return_counts=True)[1])>=b
def subsets(g,b,c):
    if math.comb(len(g),b)>20000:return None
    return np.array([x for x in combinations(range(len(g)),b) if max(np.unique(g[list(x)],return_counts=True)[1])<=c],dtype=int)
class Solver:
    def __init__(self,v,g,b,c,enum=True):
        self.v=v;self.g=g;self.b=b;self.c=c;self.n=len(g);self.avg=v.mean(1);self.mips=0;self.gaps=[];self.enum=subsets(g,b,c) if enum else None
        self.gmatrix=np.array([(g==t).astype(float) for t in sorted(set(g))])
        self.base=np.vstack([np.ones(self.n),self.gmatrix]);self.lb=np.r_[b,np.full(len(self.gmatrix),-np.inf)];self.ub=np.r_[b,np.full(len(self.gmatrix),c)]
        self.S=v[self.enum].sum(axis=1) if self.enum is not None else None
    def solve(self,cost,extra,lo,hi,vl,vu,integ):
        k=len(cost)-self.n;A=np.vstack([np.column_stack([self.base,np.zeros((len(self.base),k))]),extra])
        r=milp(cost,integrality=integ,bounds=Bounds(vl,vu),constraints=LinearConstraint(csr_matrix(A),np.r_[self.lb,lo],np.r_[self.ub,hi]),options=OPTIONS)
        self.mips+=1
        if not r.success:raise RuntimeError(f'HiGHS {r.status}: {r.message}')
        gap=abs(float(r.fun-r.mip_dual_bound));self.gaps.append(gap)
        x=np.flatnonzero(r.x[:self.n]>.5);assert len(x)==self.b and max(np.unique(self.g[x],return_counts=True)[1])<=self.c
        return x,r
    def maxmin(self,W,d):
        # z unrestricted below zero, upper 1, two/eight/etc scenarios.
        s=W.shape[1];n=self.n
        x,r=self.solve(np.r_[np.zeros(n),-1],np.column_stack([W.T,-np.ones(s)]),d,np.full(s,np.inf),np.r_[np.zeros(n),-2],np.ones(n+1),np.r_[np.ones(n),0])
        val=(score(W,x)-d).min()
        assert val>=r.x[-1]-CHECK
        return x,float(val),max(float(val),float(-r.mip_dual_bound))
    def mean_at(self,W,d,value):
        n=self.n
        x,r=self.solve(-self.avg,W.T,d+value,np.full(W.shape[1],np.inf),np.zeros(n),np.ones(n),np.ones(n))
        assert (score(W,x)-d).min()>=value-CHECK
        return x
    def objective_enum(self,values):
        z=values.max();keep=np.flatnonzero(values>=z-TOL);k=keep[np.argmax(self.S[keep].mean(1))]
        return self.enum[k],float(values[k]),float(z)
    def robust(self):
        if self.enum is not None:return self.objective_enum(self.S.min(1))
        x,z,ub=self.maxmin(self.v,np.zeros(self.v.shape[1]))
        x=self.mean_at(self.v,np.zeros(self.v.shape[1]),z-TOL)
        return x,float(score(self.v,x).min()),ub
    def tail(self):
        # Bottom two scenario mean = max_t[t - 1/2 sum max(t-r_s,0)].
        if self.enum is not None:return self.objective_enum(np.sort(self.S,axis=1)[:,:2].mean(1))
        n=self.n;s=self.v.shape[1]
        A=np.column_stack([self.v.T,-np.ones(s),np.eye(s)])
        cost=np.r_[np.zeros(n),-1,np.full(s,.5)];integ=np.r_[np.ones(n),np.zeros(s+1)]
        x,r=self.solve(cost,A,np.zeros(s),np.full(s,np.inf),np.zeros(n+s+1),np.ones(n+s+1),integ)
        val=np.sort(score(self.v,x))[:2].mean();ub=-r.mip_dual_bound
        # secondary mean; retain primary via auxiliary score constraint.
        A2=np.vstack([A,-cost]);x,r2=self.solve(np.r_[-self.avg,np.zeros(s+1)],A2,np.r_[np.zeros(s),val-TOL],np.full(s+1,np.inf),np.zeros(n+s+1),np.ones(n+s+1),integ)
        return x,float(np.sort(score(self.v,x))[:2].mean()),float(ub)
    def ddeo(self,d,mean,robust,tail):
        h=self.v.shape[1]//2
        if self.enum is not None:
            values=np.maximum(0,(self.S.reshape(-1,h,2)-d).max(axis=1)).min(axis=1)
            x,z,ub=self.objective_enum(values)
            return (mean,0.,0.,0,0) if ub<=TOL else (x,z,ub,0,0)
        # Exact enumeration; bound per tuple <= min condition-specific perfect retention - drift.
        pairs=list(product(range(h),repeat=2))
        pairs.sort(key=lambda p: (max(d[p[0],0],d[p[1],1]),p))
        x=max([mean,robust,tail],key=lambda x:env(self.v,x,d).min())
        best=float(env(self.v,x,d).min());upper=best;solved=0;skips=0;eligible=[]
        for j,k in pairs:
            ds=np.array([d[j,0],d[k,1]]);W=self.v[:,[2*j,2*k+1]]
            ub0=1.-ds.max()
            if ub0<best-TOL:skips+=1;continue
            candidates=[x,greedy(W[:,0],self.g,self.b,self.c),greedy(W[:,1],self.g,self.b,self.c)]
            cand=max(candidates,key=lambda a:(score(W,a)-ds).min());lb=float((score(W,cand)-ds).min())
            if ub0-lb<=TOL:y,z,ub=cand,lb,ub0
            else:y,z,ub=self.maxmin(W,ds);solved+=1
            upper=max(upper,ub);eligible.append((W,ds,z,ub))
            if z>best:best=z;x=y
        if best<=TOL:return mean,0.,max(0.,upper),solved,skips
        # All tuples whose primary optimum could meet the optimal envelope.
        # Greedy mean shortcut if it already meets the optimal envelope.
        if env(self.v,mean,d).min()>=best-TOL: x=mean
        else:
            candidates=[x]
            for W,ds,z,ub in eligible:
                if z>=best-TOL and ub>=best-TOL:
                    y=self.mean_at(W,ds,best-TOL)
                    if env(self.v,y,d).min()>=best-CHECK:candidates.append(y)
            x=max(candidates,key=lambda a:self.avg[a].sum())
        return x,float(env(self.v,x,d).min()),float(max(best,upper)),solved,skips

def group_run(job):
    city,gate,h,a,old,baseout=job;start=time.monotonic();h=int(h)
    rows=defaultdict(list);hist=defaultdict(list);prev={};seq=sorted(a.quarter.unique())
    for q in seq:
        aa=a[a.quarter.eq(q)];units=sorted(aa.unit.unique());g=aa.drop_duplicates('unit').set_index('unit').loc[units].group.to_numpy(str)
        ps=sorted(aa.scenario_quarter.unique());assert len(ps)==h+1 and ps[-1]==q
        u=np.column_stack([aa[aa.scenario_quarter.eq(p)].set_index('unit').loc[units,f].to_numpy(float) for p in ps for f in ['kwh','count']])
        cfg=[(b,c) for b in ([1,2,3] if city=='Norway' else [3,5,8]) for c in ([b] if city=='Norway' else [1,2,b])]
        if h!=4:cfg=[(5,5)]
        for b,c in cfg:
            base=dict(city=city,gate=gate,h=h,quarter=q,budget=b,cap=c,units=len(units),groups=len(set(g)))
            if old is not None and not ((old.quarter==q)&(old.budget==b)&(old.cap==c)).any():
                rows['solver_skips'].append(dict(**base,reason='R03 previously excluded/non-eligible configuration'));continue
            if not feasible(g,b,c):
                rows['solver_skips'].append(dict(**base,reason='infeasible training cohort'));continue
            v,o=norm(u[:,:2*h],g,b,c)
            if not np.isfinite(v).all():
                rows['solver_skips'].append(dict(**base,reason='zero training oracle'));continue
            H=hist[b,c];cal=len(H)>=2
            d=np.max(np.stack([x[1] for x in H]),axis=0) if cal else None
            assert all(t<q for t,_ in H)
            sm=Solver(v,g,b,c)
            mean=greedy(v.mean(1),g,b,c);nom=greedy(u[:,2*h-2],g,b,c);rec=greedy(v@np.repeat(np.arange(1,h+1),2),g,b,c)
            methods={'mean':mean,'nominal':nom,'recency':rec};cvals={}; t0=time.monotonic()
            try:
                robust,zr,ur=sm.robust();tail,zt,ut=sm.tail()
                assert ur-zr<=CHECK and ut-zt<=CHECK
                methods.update(maximin=robust,lower_tail=tail)
                cvals.update(maximin=(zr,ur,0,0),lower_tail=(zt,ut,0,0))
                for mult in [.75,1.,1.25]:
                    label=str(mult)
                    sw=robust if cal and env(v,robust,d*mult).min()>env(v,mean,d*mult).min()+TOL else mean
                    methods['switch_'+label]=sw
                    if cal:
                        x,z,ub,npair,nprune=sm.ddeo(d*mult,mean,robust,tail)
                        assert ub-z<=CHECK,(city,q,b,c,mult,ub,z)
                        assert z+CHECK>=max(env(v,mean,d*mult).min(),env(v,robust,d*mult).min())
                        methods['ddeo_'+label]=x;cvals['ddeo_'+label]=(z,ub,npair,nprune)
                    else:methods['ddeo_'+label]=mean
                # On a limited real small-instance subset, force independent MILP instead of exhaustive evaluation.
                if cal and sm.enum is not None and len(rows['independent'])<3 and b==5 and c==b:
                    alt=Solver(v,g,b,c,enum=False);xx,z,ub,_,_=alt.ddeo(d,mean,robust,tail)
                    assert abs(z-cvals['ddeo_1.0'][0])<=CHECK
                    rows['independent'].append(dict(**base,enumerated=len(sm.enum),enumeration_value=cvals['ddeo_1.0'][0],milp_value=z,gap=abs(z-cvals['ddeo_1.0'][0]),milp_calls=alt.mips))
            except Exception as e:
                rows['solver_skips'].append(dict(**base,reason=f'optimization withheld: {e}'));continue
            z,ot=norm(u[:,2*h:],g,b,c);_,ou=norm(u[:,2*h:],g,b,b)
            if not np.isfinite(z).all():
                rows['solver_skips'].append(dict(**base,reason='zero holdout oracle'));continue
            actual=direct_distance(v,z,g,b,c)
            for j in range(h):
                for f in range(2):
                    rows['drift'].append(dict(**base,lag=h-j,family=['kwh','count'][f],calibration_n=len(H),last_calibration=H[-1][0] if H else '',empirical_delta=d[j,f] if cal else np.nan,actual_delta=actual[j,f],breach=bool(actual[j,f]>d[j,f]+TOL) if cal else None))
            for m,idx in methods.items():
                assert len(idx)==b and max(np.unique(g[idx],return_counts=True)[1])<=c
                r=score(z,idx);exact=env(v,idx,actual);assert (exact<=r+CHECK).all() and (r<=1+CHECK).all()
                mul=float(m.split('_')[-1]) if m.startswith(('ddeo_','switch_')) else 1.
                est=env(v,idx,d*mul) if cal else np.full(2,np.nan)
                cert=cvals.get(m,(np.nan,np.nan,0,0));chosen=set(np.array(units)[idx]);last=prev.get((b,c,m))
                freq='M' if city=='Norway' else 'Q'
                repl=1-len(chosen&last[1])/b if last and pd.Period(q,freq)-1==pd.Period(last[0],freq) else np.nan
                prev[b,c,m]=(q,chosen)
                rows['metrics'].append(dict(**base,method=m,calibrated=cal,calibration_n=len(H),retention_kwh=r[0],retention_count=r[1],worst=r.min(),mean=r.mean(),empirical_bound=est.min(),empirical_failure=bool((est>r+TOL).any()) if cal else None,scalar_failure=bool(est.min()>r.min()+TOL) if cal else None,exact_bound=exact.min(),estimated_kwh=est[0],estimated_count=est[1],unrestricted_worst=(score(u[:,2*h:],idx)/ou).min(),cap_ratio_kwh=ot[0]/ou[0],cap_ratio_count=ot[1]/ou[1],replacement=repl,objective_lower=cert[0],objective_upper=cert[1],tuple_solves=cert[2],tuple_pruned=cert[3],zero_certificate=bool(est.min()<=TOL) if cal else None))
                for i in idx:rows['portfolios'].append(dict(**base,method=m,unit=units[i],group=g[i]))
            rng=np.random.default_rng(int(hashlib.sha256(f'{SEED}/{city}/{gate}/{h}/{q}/{b}/{c}'.encode()).hexdigest()[:16],16))
            rr=np.array([score(z,greedy(rng.random(len(g)),g,b,c)) for _ in range(100)])
            rows['metrics'].append(dict(**base,method='random100',calibrated=cal,calibration_n=len(H),retention_kwh=rr[:,0].mean(),retention_count=rr[:,1].mean(),worst=rr.min(1).mean(),mean=rr.mean(),random_p05=np.quantile(rr.min(1),.05),random_p95=np.quantile(rr.min(1),.95)))
            rows['runtime'].append(dict(**base,optimization_seconds=time.monotonic()-t0,milp_calls=sm.mips,enumerated=0 if sm.enum is None else len(sm.enum),max_milp_absolute_gap=max(sm.gaps,default=0)))
            H.append((q,actual))
        print(city,gate,h,q,'n',len(units),'rows',len(rows['metrics']),flush=True)
    out=Path(baseout)/f'{city.replace(" ","_")}_{gate}_h{h}';out.mkdir(parents=True,exist_ok=True)
    for k,v in rows.items():
        if v:pd.DataFrame(v).to_csv(out/(k+'.csv'),index=False)
    (out/'done.json').write_text(json.dumps({'city':city,'gate':gate,'h':h,'wall_seconds':time.monotonic()-start,'metrics':len(rows['metrics']),'skips':len(rows['solver_skips'])}))
    return str(out)
def main(root):
    root=Path(root);r=root/'results';jobs=[];legacy=root/'legacy/R03/results'
    for path in [legacy,legacy/'monthly']:
        a=pd.read_csv(path/'aggregates.csv');m=pd.read_csv(path/'metrics.csv')
        for city,d in a.groupby('city'):
            if city=='Norway' and path==legacy:continue
            jobs.append((city,'legacy',4,d,m[m.city.eq(city)],r/'jobs'))
    a=pd.read_csv(r/'external_aggregates.csv')
    for (city,gate,h),d in a.groupby(['city','gate','h']):
        jobs.append((city,gate,h,d,None,r/'jobs'))
    with ProcessPoolExecutor(max_workers=7) as ex:
        for p in ex.map(group_run,jobs):print('COMPLETE',p,flush=True)
    for fn in ['metrics','portfolios','drift','solver_skips','runtime','independent']:
        files=sorted((r/'jobs').glob(f'*/{fn}.csv'))
        if files:pd.concat([pd.read_csv(p) for p in files],ignore_index=True).to_csv(r/(fn+'.csv'),index=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();main(a.root)
