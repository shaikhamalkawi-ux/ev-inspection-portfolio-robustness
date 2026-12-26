import itertools,json,numpy as np
from r07 import oracle,local_supports,bound,cert_select,epsilon,TAU
rng=np.random.default_rng(20261227);cases=60;checks={'local_supports':0,'ordered_pair_inequalities':0,'certified_optimizer':0,'epsilon_optimizer':0,'strict_improvement_instances':0}
for case in range(cases):
 n=8+(case%2);b=3;c=2;g=np.arange(n)%3
 X=np.array([np.isin(np.arange(n),s).astype(float) for s in itertools.combinations(range(n),b) if np.bincount(g[list(s)],minlength=3).max()<=c])
 y=X[rng.integers(len(X))];d=rng.normal(size=n);v=local_supports(d,g,b,c,y);B,A,W=bound(d,g,b,c,y)
 for k in range(b+1):
  Z=X[(X@(1-y))<=k];truth=(Z@d).max();assert abs(v[k]-truth)<1e-8;checks['local_supports']+=1
  assert abs(B[k]-(truth-d@y))<1e-8;assert np.all(Z@d-d@y<=B[k]+1e-9);checks['ordered_pair_inequalities']+=len(Z)
 if B[1]+1e-8<W:checks['strict_improvement_instances']+=1
 F=2+case%2;H=3;k=1+case%2;V=rng.uniform(0,1,(F,H,n));V=V/np.array([[max(X@V[f,l]) for l in range(H)] for f in range(F)])[:,:,None];P=V[:,0,:];q=rng.uniform(0,.15,(F,H))
 Z=X[(X@(1-y))<=k];x,score,_=cert_select(V,q,y,g,b,c,k);a=np.array([np.max(V@(z-y)-q,axis=1) for z in Z]);ok=np.all(a[:,:-1]>=-TAU-1e-8,axis=1);true=max(0.,a[ok,-1].max(initial=-np.inf));assert abs(score-true)<2e-6;checks['certified_optimizer']+=1
 x=epsilon(P,y,g,b,c,k);valid=Z[np.all((Z-y)@P[:-1].T>=-TAU-1e-8,axis=1)];assert abs(P[-1]@x-max(valid@P[-1]))<2e-6;checks['epsilon_optimizer']+=1
print(json.dumps(checks,indent=2))
