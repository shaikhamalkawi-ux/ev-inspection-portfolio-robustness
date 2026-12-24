"""131c EV R01: deterministic finite-scenario inspection portfolios."""
import argparse, hashlib, json, urllib.request, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import csr_matrix, hstack, vstack

PARENT_URL="https://raw.githubusercontent.com/shaikhamalkawi-ux/WEVJ-Dubai-EV-Charging-Siting-Reproducibility/055521a47f265ed9f3775abf8a3464419a239532/release/WEVJ_Dubai_EVCS_Reproducibility_PublicSafe_v1.0.0.zip"
PALO_URL="https://data.paloalto.gov/datasets/194693-electric-vehicle-charging-station-usage-july-2011-dec-2020.download/"
HASHES={"parent.zip":"37b7e24863f0a349db0d475deb9196c07ed6a00d3c7c979f20a5f55ca5567be7","palo.csv":"e65f5f5d3861cdd6bf3da2de97aabe590d7708e001db1532202eec52081ba82c"}

def filehash(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def load_sources(cache):
    cache.mkdir(parents=True,exist_ok=True)
    for n,url in [("parent.zip",PARENT_URL),("palo.csv",PALO_URL)]:
        p=cache/n
        if not p.exists(): urllib.request.urlretrieve(url,p)
        if filehash(p)!=HASHES[n]: raise ValueError(f"Hash mismatch: {n}; archive original snapshot rather than silently updating.")
    return cache/"parent.zip",cache/"palo.csv"

def greedy(v, groups, b, cap):
    idx=np.argsort(-v,kind="stable")
    used={}; chosen=[]
    for i in idx:
        g=groups[i]
        if used.get(g,0)>=cap: continue
        chosen.append(i); used[g]=used.get(g,0)+1
        if len(chosen)==b: return np.array(chosen,dtype=int)
    raise ValueError("Infeasible budget")

def family_weights(families):
    f=np.asarray(families); uniq=np.unique(f)
    return np.array([1/len(uniq)/sum(f==x) for x in f])

def normalize(U,groups,b,cap):
    O=np.array([v[greedy(v,groups,b,cap)].sum() for v in U.T])
    if (O<=0).any(): raise ValueError("Zero oracle")
    return U/O, O

def solve(V,groups,b,cap,families):
    """Lexicographic maximin retention then family-balanced expected retention."""
    n,s=V.shape; gs, gi=np.unique(groups,return_inverse=True)
    G=csr_matrix((np.ones(n),(gi,np.arange(n))),shape=(len(gs),n))
    A=vstack([csr_matrix(np.ones((1,n+1))),hstack([G,csr_matrix((len(gs),1))]),csr_matrix(np.column_stack([V.T,-np.ones(s)]))]).tolil()
    A[0,n]=0; A=A.tocsr()
    lb=np.r_[b,np.full(len(gs),-np.inf),np.zeros(s)]
    ub=np.r_[b,np.full(len(gs),cap),np.full(s,np.inf)]
    bounds=Bounds(np.zeros(n+1),np.ones(n+1))
    integ=np.r_[np.ones(n),0]
    opt={"mip_rel_gap":1e-9,"time_limit":60}
    c=np.r_[np.zeros(n),-1.]
    r=milp(c,integrality=integ,bounds=bounds,constraints=LinearConstraint(A,lb,ub),options=opt)
    if not r.success: raise RuntimeError(r.message)
    x=np.flatnonzero(r.x[:n]>.5)
    z=V[x].sum(axis=0).min()
    assert len(x)==b and max(pd.Series(groups[x]).value_counts())<=cap
    assert z>=r.x[-1]-2e-6, (z,r.x[-1])
    upper=-r.mip_dual_bound
    # Secondary stage keeps primary optimum within numeric tolerance.
    bounds2=Bounds(np.r_[np.zeros(n),max(0,z-1e-8)],np.ones(n+1))
    mean=V@family_weights(families)
    r2=milp(np.r_[-mean,0.],integrality=integ,bounds=bounds2,constraints=LinearConstraint(A,lb,ub),options=opt)
    if not r2.success: raise RuntimeError(r2.message)
    x2=np.flatnonzero(r2.x[:n]>.5)
    z2=V[x2].sum(axis=0).min()
    assert len(x2)==b and max(pd.Series(groups[x2]).value_counts())<=cap and z2>=z-2e-6
    return x2, {"primary_lower":float(z2),"primary_upper":float(upper),"gap":float(max(0,upper-z2))}

def dubai(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        def read(n): return pd.read_csv(z.open("robust_candidate_sets/"+n))
        r=read("candidate_rank_matrix_available_scenarios.csv")
        g=read("candidate_community_join.csv")
        meta=read("scenario_registry.csv")
    assert len(r)==5097 and r.site_id.is_unique and g.site_id.is_unique
    g=r.merge(g,on="site_id",validate="one_to_one")
    cols=meta.scenario_id.tolist()
    assert set(cols)==set(r.columns)-{"site_id"}
    keep=(g.road_network<=5090)&g.COMM_NUM.notna()
    d=g.loc[keep].sort_values("site_id").reset_index(drop=True)
    R=d[cols].to_numpy(float)
    assert (R>=1).all() and np.isfinite(R).all()
    return d.site_id.to_numpy(),d.COMM_NUM.astype(int).astype(str).to_numpy(),1/np.log2(1+R),np.array(meta.scenario_family),cols,{"original":len(g),"eligible":len(d),"unmatched_road":int((g.road_network>5090).sum()),"unmatched_community":int(g.COMM_NUM.isna().sum()),"groups":int(d.COMM_NUM.nunique()),"all_baseline_top15_communities":int(g.nsmallest(15,"baseline").COMM_NUM.nunique())}

def palo(csv_path):
    d=pd.read_csv(csv_path,usecols=["Station Name","Start Date","Energy (kWh)","Address 1"],low_memory=False)
    date=pd.to_datetime(d["Start Date"],format="%m/%d/%Y %H:%M",errors="coerce")
    kwh=pd.to_numeric(d["Energy (kWh)"],errors="coerce")
    valid=date.notna()&kwh.notna()&np.isfinite(kwh)&(kwh>0)&d["Station Name"].notna()&d["Address 1"].notna()
    x=pd.DataFrame({"station":d["Station Name"].str.strip().str.upper(),"address":d["Address 1"].str.strip().str.upper(),"quarter":date.dt.to_period("Q").astype(str),"kwh":kwh})[valid]
    qtrain=[str(p) for p in pd.period_range("2018Q1","2019Q4",freq="Q")]
    qtest=[str(p) for p in pd.period_range("2020Q1","2020Q4",freq="Q")]
    train=x[x.quarter.isin(qtrain)]
    eligible=train.groupby("station").quarter.nunique()
    # Stable address grouping derived ONLY from training observations.
    address_counts=train.groupby("station").address.nunique()
    ids=sorted(eligible[(eligible==8)&(address_counts==1)].index)
    addr=train.drop_duplicates("station").set_index("station").loc[ids,"address"].to_numpy()
    pool=x[x.station.isin(ids)&x.quarter.isin(qtrain+qtest)]
    agg=pool.groupby(["station","quarter"]).kwh.agg(["size","sum"]).rename(columns={"size":"sessions","sum":"energy_kwh"})
    agg=agg.reindex(pd.MultiIndex.from_product([ids,qtrain+qtest],names=["station","quarter"]),fill_value=0)
    U=np.column_stack([agg[m].unstack()[q].to_numpy() for q in qtrain+qtest for m in ["energy_kwh","sessions"]])
    scen=[q+":"+m for q in qtrain+qtest for m in ["energy_kwh","sessions"]]
    fam=np.array([m for q in qtrain+qtest for m in ["energy_kwh","sessions"]])
    info={"raw_rows":len(d),"valid_rows":len(x),"training_rows_eligible":int(agg.loc[(slice(None),qtrain),"sessions"].sum()),"test_rows_eligible":int(agg.loc[(slice(None),qtest),"sessions"].sum()),"eligible_stations":len(ids),"eligible_address_groups":len(set(addr)),"training_quarters":qtrain,"test_quarters":qtest}
    return np.array(ids),addr,U,fam,scen,info,agg.reset_index()

def run(archive,raw,out):
    out.mkdir(parents=True,exist_ok=True); summary=[]; portfolios=[]; cases=[]; held=[]
    def evaluate(dataset,ids,groups,U,families,scens,b,cap,train,test,nominal):
        V,O=normalize(U,groups,b,cap)
        Vtr=V[:,train]; F=families[train]
        methods={"nominal":greedy(U[:,nominal],groups,b,cap),"family_mean":greedy(Vtr@family_weights(F),groups,b,cap)}
        methods["maximin"], certificate=solve(Vtr,groups,b,cap,F)
        for m,idx in methods.items():
            retention=V[idx].sum(axis=0)
            for split,cols in [("train",train),("test",test)]:
                if len(cols)==0: continue
                w=family_weights(families[cols])
                summary.append(dict(dataset=dataset,budget=b,cap=cap,method=m,split=split,worst=float(retention[cols].min()),family_mean=float(retention[cols]@w),communities_or_addresses=len(set(groups[idx])),primary_gap=certificate["gap"] if m=="maximin" else None))
            for i in idx: portfolios.append(dict(dataset=dataset,budget=b,cap=cap,method=m,candidate=ids[i],group=groups[i]))
            for j,sc in enumerate(scens):
                cases.append(dict(dataset=dataset,budget=b,cap=cap,method=m,scenario=sc,family=families[j],split="train" if j in train else "test",retention=float(retention[j]),oracle=float(O[j]),utility=float(U[idx,j].sum())))
        print(dataset,b,cap,certificate,flush=True); assert certificate["gap"]<=1e-5
        return V
    ids,groups,U,F,scens,di=dubai(archive)
    for b in [5,10,15]:
        for cap in [1,3,b]:
            evaluate("Dubai",ids,groups,U,F,scens,b,cap,np.arange(len(F)),np.array([],int),0)
    # Source-family exclusion test: select without each non-baseline family.
    for family in sorted(set(F)-{"baseline"}):
        tr=np.flatnonzero(F!=family); te=np.flatnonzero(F==family)
        V,O=normalize(U,groups,10,3); x,cert=solve(V[:,tr],groups,10,3,F[tr])
        for method,ix in [("nominal",greedy(U[:,0],groups,10,3)),("family_mean",greedy(V[:,tr]@family_weights(F[tr]),groups,10,3)),("maximin",x)]:
            v=V[ix].sum(axis=0)
            held.append(dict(held_family=family,method=method,train_worst=float(v[tr].min()),held_worst=float(v[te].min()),held_mean=float(v[te].mean())))
    ids2,groups2,U2,F2,scens2,pi,agg=palo(raw)
    # Address-group cap: one or two named EVSEs per street address; not a feeder limit.
    for b in [3,5,8]:
        for cap in [1,2,b]:
            evaluate("Palo Alto",ids2,groups2,U2,F2,scens2,b,cap,np.arange(16),np.arange(16,24),14)
    for name,rows in [("summary.csv",summary),("portfolios.csv",portfolios),("scenario_results.csv",cases),("dubai_held_family.csv",held)]:
        pd.DataFrame(rows).to_csv(out/name,index=False)
    agg.to_csv(out/"palo_station_quarter_aggregates.csv",index=False)
    info={"Dubai":di,"Palo Alto":pi,"source_hashes":HASHES,"utility":"Dubai 1/log2(1+published rank); Palo Alto positive-kWh session totals and counts","scope":"finite scenario inspection/monitoring priorities; not siting or demand validation","solver":"SciPy HiGHS MILP; relative gap 1e-9; independently recomputed feasible solution; reported bounds"}
    (out/"metadata.json").write_text(json.dumps(info,indent=2))
    print(json.dumps(info,indent=2))
    print(pd.DataFrame(summary).to_string(index=False))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--cache",type=Path,default=Path("cache"));p.add_argument("--out",type=Path,default=Path("results"));args=p.parse_args()
    run(*load_sources(args.cache),args.out)
