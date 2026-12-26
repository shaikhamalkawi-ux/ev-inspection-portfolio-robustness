"""Generate deterministic parity fixture without source datasets."""
import random,json,itertools,sys
from localized_drift import Portfolio,audit_case
r=random.Random(20261227);o=[]
for i in range(160):
 n=r.randint(4,10);ids=[str(j) for j in range(n)];g=[str(r.randrange(4)) for _ in ids];c=r.randrange(1,4);b=r.randint(1,min(5,sum(min(c,g.count(u)) for u in set(g))));p=Portfolio(ids,g,b,c)
 fs=[]
 for x in itertools.combinations(ids,b):
  try:p.indices(x);fs.append(x)
  except ValueError:pass
 y=r.choice(fs);x=r.choice(fs);k=len(set(x)-set(y));a={'ids':ids,'groups':g,'budget':b,'cap':c,'k':k,'anchor':y,'candidate':x,'historical':[r.randint(1,15) for j in ids],'current':[r.randint(1,15) for j in ids]}
 o.append({'case':str(i),'inputs':a,'result':audit_case(a)})
print(json.dumps(o,indent=2))
