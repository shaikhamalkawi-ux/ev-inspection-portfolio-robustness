import itertools,unittest
import numpy as np
from run import normalize,greedy,solve
from r02 import directional
class DriftVerification(unittest.TestCase):
    def test_exact_directional(self):
        rng=np.random.default_rng(20261225)
        for case in range(30):
            g=np.array(['a','a','b','b','c','c','d','d'])
            b=3;c=1+case%2; U=rng.uniform(.01,10,(8,5));V,_=normalize(U,g,b,c)
            feasible=[x for x in itertools.combinations(range(8),b) if max(np.unique(g[list(x)],return_counts=True)[1])<=c]
            for s in range(3):
                for t in range(3,5):
                    D=directional(V[:,s],V[:,t],g,b,c)
                    exact=max((V[list(x),s]-V[list(x),t]).sum() for x in feasible)
                    self.assertAlmostEqual(D,exact,places=12)
                    self.assertGreaterEqual(D,-1e-12)
                    for x in feasible:
                        self.assertGreaterEqual(V[list(x),t].sum()+1e-12,V[list(x),s].sum()-D)
            for x in feasible:
                z=V[list(x),:3].sum(0)
                for t in range(3,5):
                    bound=max(0.,max(z[s]-directional(V[:,s],V[:,t],g,b,c) for s in range(3)))
                    self.assertGreaterEqual(V[list(x),t].sum()+1e-12,bound)
    def test_signed_greedy(self):
        self.assertEqual(set(greedy(np.array([-5.,-2.,-3.,-4.]),np.array(['a','a','b','b']),2,1)),{1,2})
if __name__=='__main__': unittest.main(verbosity=2)
