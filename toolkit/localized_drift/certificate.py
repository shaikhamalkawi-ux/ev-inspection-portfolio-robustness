"""Exact finite-lag risk-first certificate, optional SciPy backend.
All q values are externally supplied drift assumptions; they are NOT estimates.
"""
from itertools import product
from math import isfinite
from .core import Portfolio

def certified_select(p:Portfolio, raw_history, q, anchor, k:int, tau=.10, max_tuples=10000):
    """Return the reference or a feasible positive conditional risk-gain list.
    raw_history[f][ell][i] contains nonnegative additive historical item scores.
    Last family = risk; others = activities. q[f][ell] >= 0 must bound future
    reference-local drift at the chosen radius. No future data are read.
    MILP exactness is subject to solver numerical tolerance. No heuristic fallback
    when the solver fails. No certificate if any required historical oracle is zero.
    """
    import numpy as np
    from scipy.optimize import milp, Bounds, LinearConstraint
    yix=p.indices(anchor); n=len(p.ids); b=p.budget
    if type(k) is not int or not 0<=k<=b:raise ValueError("invalid radius")
    if not isfinite(tau) or tau<0:raise ValueError("tau must be finite and nonnegative")
    if len(raw_history)<2 or not raw_history[0]:raise ValueError("need activity and risk families and at least one lag")
    F=len(raw_history); H=len(raw_history[0])
    if any(len(h)!=H for h in raw_history):raise ValueError("inconsistent lags")
    if H**F>max_tuples:raise ValueError("lag tuple limit exceeded; adjust max_tuples explicitly")
    V=np.asarray([[p.normalize(x) for x in h] for h in raw_history],float); Q=np.asarray(q,float)
    if Q.shape!=(F,H) or not np.isfinite(Q).all() or (Q<0).any():raise ValueError("invalid q matrix")
    y=np.zeros(n);y[list(yix)]=1; common=[np.ones(n)]; low=[b];up=[b]
    for group in dict.fromkeys(p.groups):
        common.append(np.asarray([g==group for g in p.groups],float));low.append(-np.inf);up.append(p.cap)
    common.append(1-y);low.append(-np.inf);up.append(k)
    best=y; score=0.; solves=0; eps=1e-8
    for ell in product(range(H),repeat=F):
        rows=list(common);lo=list(low);hi=list(up)
        for f in range(F-1):
            w=V[f,ell[f]];rows.append(w);lo.append(float(w@y+Q[f,ell[f]]-tau));hi.append(np.inf)
        w=V[-1,ell[-1]]
        upper=p.oracle(w.tolist())["value"]-float(w@y)-Q[-1,ell[-1]]
        if upper<=score+eps:continue
        res=milp(-w,integrality=np.ones(n),bounds=Bounds(0.,1.),constraints=LinearConstraint(np.asarray(rows),lo,hi),options={"mip_rel_gap":1e-9})
        solves+=1
        if res.status==2:continue
        if not res.success:raise RuntimeError("MILP did not solve: "+res.message)
        x=np.rint(res.x)
        if np.any(np.asarray(rows)@x<np.asarray(lo)-1e-6) or np.any(np.asarray(rows)@x>np.asarray(hi)+1e-6):
            raise ArithmeticError("solver returned infeasible list")
        C=(V@(x-y)-Q).max(axis=1)
        if all(C[:-1]>=-tau-1e-7) and C[-1]>score+eps:
            score=float(C[-1]);best=x
    selected=[p.ids[i] for i in range(n) if best[i]>0.5]
    switched=selected!=[p.ids[i] for i in yix]
    return {"list":selected,"switch":switched,"conditional_risk_gain":score,
            "conditional_gains":((V@(best-y)-Q).max(axis=1).tolist() if switched else [0.]*F),
            "solves":solves,"assumption":"all supplied q bound future local drift; not statistical coverage"}
