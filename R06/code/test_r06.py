import itertools,numpy as np
from r06 import oracle,opt,direct,envelope
rng=np.random.default_rng(20261227); checks={'oracle':0,'sharp_pair':0,'transfer':0,'tuple':0}
for i in range(40):
    n=8;b=3;c=2;g=np.arange(n)%3
    X=np.array([np.isin(np.arange(n),z).astype(float) for z in itertools.combinations(range(n),b) if max(np.bincount(g[list(z)],minlength=3))<=c])
    w=rng.normal(size=n); assert abs(opt(w,g,b,c)-max(X@w))<1e-10;checks['oracle']+=1
    a=rng.uniform(size=n);v=rng.uniform(size=n);a/=opt(a,g,b,c);v/=opt(v,g,b,c);d=a-v
    W=opt(d,g,b,c)+opt(-d,g,b,c); delta=X@d; assert abs(W-(delta[:,None]-delta).max())<1e-10;checks['sharp_pair']+=1
    assert np.all((X@v)[:,None]-(X@v)[None,:]>=(X@a)[:,None]-(X@a)[None,:]-W-1e-10);checks['transfer']+=len(X)**2
    V=rng.uniform(size=(3,3,n)); V/=np.array([[opt(x,g,b,c) for x in v] for v in V])[:,:,None]
    q=rng.uniform(0,.5,size=(3,3));seed=oracle(V.mean((0,1)),g,b,c)
    x,val,_=direct(V,q,g,b,c,seed); exact=max(envelope(V,q,z) for z in X);assert abs(exact-val)<1e-6;checks['tuple']+=1
print(checks)
