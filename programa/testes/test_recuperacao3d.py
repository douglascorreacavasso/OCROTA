import unittest
import numpy as np
from recuperacao3d import recover

class RecoveryTests(unittest.TestCase):
    def test_preserve_and_recover(self):
        p=np.array([[2.,2.,2.],[2.,np.nan,2.],[2.,2.,2.]])
        a=np.full((3,3),2.125);b=np.full((3,3),2.25)
        d,s=recover(dict(none=p,percentile=a,clahe=b),'none')
        np.testing.assert_array_equal(d[np.isfinite(p)],p[np.isfinite(p)])
        self.assertAlmostEqual(float(d[1,1]),2.125,places=5)
        self.assertEqual(s[1,1],2)
    def test_disagreement_and_no_propagation(self):
        p=np.array([[2.,np.nan,np.nan,np.nan]])
        a=np.array([[2.,2.,2.,2.]]);b=np.array([[2.,2.,2.,8.]])
        d,s=recover(dict(none=p,percentile=a,clahe=b),'none',min_neighbors=1)
        np.testing.assert_allclose(d,[[2.,2.,np.nan,np.nan]],equal_nan=True)
        self.assertEqual(s.tolist(),[[1,2,0,0]])
    def test_depth_edge_and_invalid(self):
        p=np.array([[2.,np.nan,2.]])
        a=np.full_like(p,9.);b=a.copy()
        d,s=recover(dict(none=p,percentile=a,clahe=b),'none')
        self.assertTrue(np.isnan(d[0,1]))
        with self.assertRaises(ValueError):recover(dict(none=p,percentile=a,clahe=b),'none',min_neighbors=9)
        with self.assertRaises(ValueError):recover(dict(none=p,percentile=a,clahe=b[:,:1]),'none')
    def test_empty_support(self):
        p=np.full((2,2),np.nan)
        d,s=recover(dict(none=p,percentile=p,clahe=p),'none')
        self.assertTrue(np.isnan(d).all());self.assertFalse(s.any())

if __name__=='__main__':unittest.main()
