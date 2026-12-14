import unittest
import numpy as np
from fusao_fotometrica import fuse


class FusionTests(unittest.TestCase):
    def test_recovery_and_disagreement(self):
        a=np.array([[2.,np.nan,5.,np.nan,2.,0.]])
        b=np.array([[2.2,3.,7.,np.nan,3.,0.]])
        c=np.array([[8.,3.1,9.,6.,4.,0.]])
        d,v,s=fuse(dict(none=a,percentile=b,clahe=c))
        np.testing.assert_allclose(d,[[2.,3.,np.nan,np.nan,3.,np.nan]],equal_nan=True)
        self.assertEqual(v.tolist(),[[2,2,1,1,3,0]])
        self.assertEqual(s.tolist(),[[1,2,0,0,2,0]])
    def test_invalid(self):
        a=np.ones((2,2))
        with self.assertRaises(ValueError):fuse(dict(none=a,percentile=a,clahe=a[:1]))
        with self.assertRaises(ValueError):fuse(dict(none=a,percentile=a,clahe=a),-1)
    def test_no_data(self):
        a=np.full((2,2),np.nan)
        d,v,s=fuse(dict(none=a,percentile=a,clahe=a))
        self.assertTrue(np.isnan(d).all());self.assertFalse(v.any());self.assertFalse(s.any())

if __name__=='__main__':unittest.main()
