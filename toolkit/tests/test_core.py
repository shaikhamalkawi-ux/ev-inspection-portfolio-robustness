import itertools,json,math,random,unittest
from pathlib import Path
from localized_drift import Portfolio, localized_supports, audit, audit_case, certified_select

def possibilities(p):
    for x in itertools.combinations(p.ids,p.budget):
        try:p.indices(x)
        except ValueError:continue
        yield x
def score(p,w,x):return math.fsum(w[i] for i in p.indices(x))

class TestCore(unittest.TestCase):
    def test_fixtures(self):
        for file in sorted((Path(__file__).parents[1]/"examples").glob("*.json")):
            if file.stem=="expected_results":continue
            with self.subTest(file=file):self.assertGreaterEqual(audit_case(json.loads(file.read_text()))["slack"],-1e-9)
    def test_exhaustive(self):
        rng=random.Random(20261227);count=0;pair_count=0
        for trial in range(160):
            n=rng.randrange(4,11);g=tuple(str(rng.randrange(4)) for _ in range(n));cap=rng.randrange(1,4)
            b=rng.randrange(1,min(5,sum(min(cap,g.count(u)) for u in set(g)))+1)
            p=Portfolio(tuple(map(str,range(n))),g,b,cap);xs=list(possibilities(p));y=rng.choice(xs)
            d=[rng.randrange(-9,10)/7 for _ in range(n)]
            B=localized_supports(p,d,y);base=score(p,d,y)
            G=max(score(p,d,x) for x in xs)-min(score(p,d,x) for x in xs)
            self.assertAlmostEqual(p.oracle(d)["value"],max(score(p,d,x) for x in xs))
            for r,v in enumerate(B):
                elig=[x for x in xs if len(set(x)-set(y))<=r]
                self.assertAlmostEqual(v["bound"],max(score(p,d,x)-base for x in elig))
                self.assertAlmostEqual(score(p,d,v["witness"])-base,v["bound"])
                self.assertLessEqual(len(set(v["witness"])-set(y)),r)
                self.assertLessEqual(v["bound"],G+1e-9)
                self.assertAlmostEqual(localized_supports(p,d,y,r)[-1]["bound"],v["bound"])
                count+=1
                for x in elig:
                    self.assertLessEqual(score(p,d,x)-base,v["bound"]+1e-9);pair_count+=1
        print("Enumeration:",160,"instances;",count,"radius checks;",pair_count,"localized inequalities")
    def test_bad_inputs(self):
        p=Portfolio(("a","b","c"),("x","x","y"),2,1)
        invalid=[lambda: Portfolio(("a","a"),("x","y"),1,1),lambda: Portfolio(("a","b"),("x","x"),2,1),lambda: p.indices(["a","b"]),lambda: p.indices(["a","a"]),lambda: p.normalize([0,0,0]),lambda: p.normalize([1,-1,2]),lambda: p.weights([float("nan"),0,1]),lambda: p.weights([True,0,1]),lambda: localized_supports(p,[1,2,3],["a","c"],3),lambda: audit(p,[1,2,3],[2,3,1],["a","c"],["b","c"],0)]
        for f in invalid:
            with self.assertRaises(ValueError):f()
    def test_exact_lag_solver(self):
        rng=random.Random(642);n_cases=24;switches=0
        for trial in range(n_cases):
            n=7;p=Portfolio(tuple(map(str,range(n))),("a","a","b","b","c","c","d"),3,2)
            xs=list(possibilities(p));y=rng.choice(xs);k=rng.randrange(0,4);F=rng.choice([2,3]);H=2
            raw=[[[rng.randint(1,12) for _ in range(n)] for _ in range(H)] for _ in range(F)]
            V=[[p.normalize(x) for x in f] for f in raw]
            q=[[rng.choice([0.,.025,.1,.25]) for _ in range(H)] for _ in range(F)];tau=.10
            def C(x):return [max(score(p,V[f][j],x)-score(p,V[f][j],y)-q[f][j] for j in range(H)) for f in range(F)]
            best=0.
            for x in xs:
                if len(set(x)-set(y))<=k:
                    c=C(x)
                    if min(c[:-1])>=-tau-1e-9:best=max(best,c[-1])
            got=certified_select(p,raw,q,y,k,tau)
            self.assertAlmostEqual(got["conditional_risk_gain"],best,places=7)
            self.assertLessEqual(len(set(got["list"])-set(y)),k)
            if got["switch"]:
                switches+=1;self.assertGreater(got["conditional_risk_gain"],0);self.assertGreaterEqual(min(got["conditional_gains"][:-1]),-tau-1e-7)
        print("Exact lag solver:",n_cases,"enumerated instances;",switches,"positive conditional switches (synthetic)")
if __name__=="__main__":unittest.main()
