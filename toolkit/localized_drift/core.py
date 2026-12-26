"""Domain-neutral reference-local drift bounds for partition-capped portfolios.

The support calculation is discrete-exact; for floating point inputs comparisons
are subject to arithmetic tolerance. No statistical extrapolation is performed.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import isfinite, fsum
from numbers import Real
from typing import Sequence

@dataclass(frozen=True)
class Portfolio:
    ids: tuple[str, ...]
    groups: tuple[str, ...]
    budget: int
    cap: int

    def __post_init__(self):
        object.__setattr__(self,"ids",tuple(self.ids))
        object.__setattr__(self,"groups",tuple(self.groups))
        if not self.ids or len(self.ids)!=len(self.groups):
            raise ValueError("ids and groups must have equal nonzero length")
        if any(not isinstance(v,str) or not v.strip() for v in self.ids+self.groups):
            raise ValueError("ids and groups must be nonempty strings")
        if len(set(self.ids))!=len(self.ids):
            raise ValueError("item ids must be unique")
        if type(self.budget) is not int or type(self.cap) is not int or self.budget<1 or self.cap<1:
            raise ValueError("budget and cap must be positive integers")
        if self.budget>sum(min(self.cap,m) for m in Counter(self.groups).values()):
            raise ValueError("infeasible budget under group caps")

    def indices(self, ids: Sequence[str]) -> tuple[int,...]:
        if len(ids)!=self.budget or len(set(ids))!=self.budget:
            raise ValueError("list must contain exactly budget distinct items")
        ix={v:i for i,v in enumerate(self.ids)}
        if any(v not in ix for v in ids):
            raise ValueError("unknown item id")
        result=tuple(sorted(ix[v] for v in ids))
        if max(Counter(self.groups[i] for i in result).values())>self.cap:
            raise ValueError("list violates group cap")
        return result

    def weights(self, weights: Sequence[float], nonnegative=False) -> tuple[float,...]:
        if len(weights)!=len(self.ids):
            raise ValueError("one weight per item is required")
        if any(type(v) is bool or not isinstance(v,Real) for v in weights):
            raise ValueError("weights must be real numbers")
        v=tuple(float(x) for x in weights)
        if any(not isfinite(x) or (nonnegative and x<0) for x in v):
            raise ValueError("invalid weights: expected finite"+(" nonnegative" if nonnegative else ""))
        return v

    def oracle(self, weights: Sequence[float]) -> dict:
        w=self.weights(weights)
        used=Counter(); selected=[]
        for i in sorted(range(len(w)),key=lambda i:(-w[i],i)):
            if used[self.groups[i]]<self.cap:
                selected.append(i); used[self.groups[i]]+=1
                if len(selected)==self.budget: break
        return {"value":fsum(w[i] for i in selected),"list":[self.ids[i] for i in sorted(selected)]}

    def normalize(self, weights: Sequence[float]) -> tuple[float,...]:
        w=self.weights(weights,True); M=self.oracle(w)["value"]
        if not isfinite(M) or M<=0:
            raise ValueError("zero or nonfinite oracle: normalized retention undefined")
        return tuple(x/M for x in w)

def localized_supports(portfolio: Portfolio, drift, anchor, max_k: int|None=None):
    """Return all sharp support subtractions for radii 0..max_k, and witnesses.
    The DP stores optimal scores plus a backpointer per reachable group state.
    max_k defaults to b; to compute only small radii set it explicitly.
    A list of original IDs is returned for each maximizer.
    """
    p=portfolio; w=p.weights(drift); old=frozenset(p.indices(anchor)); b=p.budget
    k=b if max_k is None else max_k
    if type(k) is not int or not 0<=k<=b: raise ValueError("radius must be an integer in [0,budget]")
    groups=defaultdict(list)
    for i,g in enumerate(p.groups): groups[g].append(i)
    # Store predecessor pointers as linked tuples: (previous_node, chosen_indices).
    # Only reachable states are represented, without enumerating all portfolios.
    dp={(0,0):(0.0,None)}
    for items in groups.values():
        a=sorted((i for i in items if i in old),key=lambda i:(-w[i],i))[:p.cap]
        z=sorted((i for i in items if i not in old),key=lambda i:(-w[i],i))[:p.cap]
        tuples=[]
        for i in range(len(a)+1):
            for j in range(min(len(z),p.cap-i,k)+1):
                chosen=tuple(a[:i]+z[:j]); tuples.append((i+j,j,fsum(w[q] for q in chosen),chosen))
        nxt={}
        for (n,h),(val,node) in dp.items():
            for s,j,score,chosen in tuples:
                state=(n+s,h+j)
                if state[0]>b or state[1]>k:continue
                new=val+score
                if state not in nxt or new>nxt[state][0]:nxt[state]=(new,(node,chosen))
        dp=nxt
    base=fsum(w[i] for i in old); best=None; ans=[]
    for r in range(k+1):
        cand=dp.get((b,r))
        if cand is not None and (best is None or cand[0]>best[0]):best=cand
        if best is None:raise ArithmeticError("reference should make radius zero feasible")
        _,node=best; idx=[]
        while node is not None: node,chosen=node;idx.extend(chosen)
        # Recompute on witness, not accumulated intermediary score.
        value=fsum(w[i] for i in idx)-base
        if not isfinite(value):raise ValueError("nonfinite support")
        ans.append({"k":r,"bound":max(0.0,value),"witness":[p.ids[i] for i in sorted(idx)]})
    return ans

def audit(portfolio: Portfolio, historical, current, anchor, candidate, k:int):
    """Retrospective audit of one family on the same feasible set at two times.
    Both inputs contain nonnegative additive item scores; normalize separately.
    This is an observed sharp bound, not a forecast or uncertainty interval.
    """
    p=portfolio; y=set(p.indices(anchor)); x=set(p.indices(candidate))
    if type(k) is not int or not 0<=k<=p.budget:raise ValueError("invalid radius")
    adds=len(x-y)
    if adds>k:raise ValueError("candidate exceeds replacement allowance")
    h=p.normalize(historical); t=p.normalize(current); d=tuple(x-y for x,y in zip(h,t))
    loc=localized_supports(p,d,anchor)
    G=p.oracle(d)["value"]+p.oracle(tuple(-i for i in d))["value"]
    A=p.oracle(d)["value"]-fsum(d[i] for i in y)
    past=fsum(h[i] for i in x)-fsum(h[i] for i in y)
    present=fsum(t[i] for i in x)-fsum(t[i] for i in y)
    B=loc[k]["bound"]
    if past-present>B+1e-9 or abs(loc[-1]["bound"]-A)>1e-9 or A>G+1e-9 or any(a["bound"]>b["bound"]+1e-9 for a,b in zip(loc,loc[1:])):
        raise ArithmeticError("mathematical invariant failed")
    return {"global_width":G,"anchor_bound":A,"local_bound":B,"radius":k,
            "additions":adds,"supports":loc,"historical_gain":past,"observed_gain":present,
            "realized_pair_drift":past-present,"conditional_lower_bound":past-B,
            "slack":present-(past-B),"certificate_kind":"retrospective_exact_conditional_not_forecast"}

def audit_case(case: dict) -> dict:
    p=Portfolio(tuple(case["ids"]),tuple(case["groups"]),case["budget"],case["cap"])
    return audit(p,case["historical"],case["current"],case["anchor"],case["candidate"],case["k"])
