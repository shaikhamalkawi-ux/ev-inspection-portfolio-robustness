"""Small exhaustive checks independent of the full experiment."""
import itertools, unittest
import numpy as np
from run import greedy, normalize, solve, family_weights

class Verification(unittest.TestCase):
    def test_exhaustive(self):
        rng=np.random.default_rng(20261225)
        for k in range(12):
            n=8; b=3; cap=2
            g=np.array(["a","a","a","b","b","c","c","c"])
            U=rng.uniform(.01,20,(n,4))
            F=np.array(["one","one","two","three"])
            V,O=normalize(U,g,b,cap)
            admissible=[np.array(x) for x in itertools.combinations(range(n),b) if max(np.unique(g[list(x)],return_counts=True)[1])<=cap]
            brute=np.array([U[x].sum(axis=0) for x in admissible]).max(axis=0)
            np.testing.assert_allclose(O,brute,rtol=1e-12)
            target=max(V[x].sum(axis=0).min() for x in admissible)
            sol,certificate=solve(V,g,b,cap,F)
            self.assertAlmostEqual(V[sol].sum(axis=0).min(),target,places=6)
            self.assertLess(certificate["gap"],1e-5)
            self.assertAlmostEqual(V[sol].sum(axis=0).min(),certificate["primary_lower"],places=10)
            weights=family_weights(F)
            np.testing.assert_allclose(normalize(U*np.array([9.,1.,7.,.03]),g,b,cap)[0],V,atol=1e-12)
            self.assertAlmostEqual(weights.sum(),1)
    def test_infeasible(self):
        with self.assertRaises(ValueError): greedy(np.ones(3),np.array(["a"]*3),2,1)
if __name__=="__main__": unittest.main(verbosity=2)
