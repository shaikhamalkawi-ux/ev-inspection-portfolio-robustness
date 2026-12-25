import unittest
import numpy as np
from r03 import normal,delta,envelope,feasible
from run import greedy
class Edges(unittest.TestCase):
    def test_zero_oracle_is_undefined(self):
        g=np.array(['A','B','C'])
        v,o=normal(np.column_stack([np.zeros(3),np.ones(3)]),g,2,1)
        self.assertEqual(o[0],0);self.assertTrue(np.isnan(v[:,0]).all());self.assertTrue(np.isfinite(v[:,1]).all())
    def test_signed_exact_cardinality(self):
        g=np.array(['A','A','B','B'])
        self.assertEqual(set(greedy(np.array([-3.,-1.,-4.,-2.]),g,2,1)),{1,3})
        self.assertFalse(feasible(g,3,1))
        self.assertRaises(ValueError,greedy,np.ones(4),g,3,1)
    def test_envelope_clipped(self):
        r=np.array([.9,.8,.6,.7,.8,.8,.5,.4]);d=np.full((4,2),.15)
        np.testing.assert_allclose(envelope(r,d),[.75,.65])
        np.testing.assert_allclose(envelope(r,np.ones((4,2))),[0,0])
    def test_positive_scale_invariance(self):
        g=np.array(['A','B','C']);u=np.array([[3.,1.],[2.,4.],[1.,2.]])
        v,_=normal(u,g,2,1);w,_=normal(u*np.array([2.,11.]),g,2,1)
        np.testing.assert_allclose(v,w);self.assertAlmostEqual(delta(v[:,0],w[:,0],g,2,1),0.)
if __name__=='__main__':unittest.main(verbosity=2)
