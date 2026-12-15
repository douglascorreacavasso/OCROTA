import unittest
import numpy as np
from multiescala3d import vote, multiscale


class MultiScaleTests(unittest.TestCase):
    def test_votes_and_unknown(self):
        a=np.array([[2.,3.,4.,np.nan,0.]])
        b=np.array([[2.,8.,4.,5.,1.]])
        c=np.array([[2.1,3.,8.,5.,1.]])
        d=np.array([[8.,3.2,np.nan,5.,1.]])
        out,votes=vote(a,[b,c,d],.5,2)
        np.testing.assert_allclose(out,[[2.,3.,np.nan,np.nan,np.nan]],equal_nan=True)
        self.assertEqual(votes.tolist(),[[2,2,1,0,0]])

    def test_invalid(self):
        a=np.ones((2,2))
        with self.assertRaises(ValueError): vote(a,[a],min_votes=2)
        with self.assertRaises(ValueError): vote(a,[a[:1]],min_votes=1)
        with self.assertRaises(ValueError): vote(a,[a],tolerance=-1,min_votes=1)
        with self.assertRaises(ValueError): multiscale(np.zeros((2,2,3)),np.zeros((2,2,3)),a,blocks=(9,9))

if __name__=='__main__': unittest.main()
