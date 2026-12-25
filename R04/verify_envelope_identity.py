"""Pre-experiment finite identity check; synthetic only, not evidence of EV performance."""
from itertools import combinations,product
from random import Random
import json
R=Random(20261226)
N=240; tol=1e-12; largest=0; checks=0; dominance=0; clipping=0
for case in range(N):
    n=R.randint(5,10); b=R.randint(1,min(4,n)); g=R.randint(2,4); c=R.randint(1,b)
    groups=[i%g for i in range(n)]
    X=[S for S in combinations(range(n),b) if all(sum(groups[i]==j for i in S)<=c for j in range(g))]
    if not X: continue
    F=2; H=4
    util=[[[R.random() for _ in range(n)] for _ in range(H)] for _ in range(F)]
    # Exact normalization by same-policy oracle, separately for every past family and lag.
    normalized=[[[u/max(sum(v[i] for i in S) for S in X) for u in v] for v in f] for f in util]
    delta=[[R.random()*1.25 for _ in range(H)] for _ in range(F)]
    def q(S,f,h):return sum(normalized[f][h][i] for i in S)-delta[f][h]
    def env(S):return min(max(0,max(q(S,f,h) for h in range(H))) for f in range(F))
    direct=max(map(env,X)); alternative=max(0,max(max(min(q(S,f,hs[f]) for f in range(F)) for S in X) for hs in product(range(H),repeat=F)))
    largest=max(largest,abs(direct-alternative)); assert abs(direct-alternative)<=tol
    mean=max(X,key=lambda S:sum(sum(normalized[f][h][i] for i in S) for f in range(F) for h in range(H)))
    maximin=max(X,key=lambda S:min(sum(normalized[f][h][i] for i in S) for f in range(F) for h in range(H)))
    assert direct+tol>=max(env(mean),env(maximin)); dominance+=1;clipping+=int(direct==0);checks+=1
print(json.dumps({'seed':20261226,'constructed_cases':N,'feasible_cases':checks,'identity_pass':checks,'envelope_dominance_pass':dominance,'zero_clipped_cases':clipping,'largest_absolute_difference':largest,'scope':'synthetic exhaustive check, no new EV dataset experiments'},indent=2))
