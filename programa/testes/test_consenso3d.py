import unittest
import numpy as np
from consenso3d import consensus, block_disparity

class ConsensusTests(unittest.TestCase):
    def test_no_invented_depth(self):
        a=np.array([[1.,2.,np.nan,4.,0.,6.]])
        b=np.array([[1.5,4.,3.,np.nan,0.,7.]])
        np.testing.assert_allclose(consensus(a,b,1),[[1.,np.nan,np.nan,np.nan,np.nan,6.]],equal_nan=True)
    def test_invalid(self):
        a=np.ones((2,2))
        with self.assertRaises(ValueError):consensus(a,a,-1)
        with self.assertRaises(ValueError):consensus(a,a[:1])
        with self.assertRaises(ValueError):block_disparity(np.zeros((4,4,3),np.uint8),np.zeros((4,4,3),np.uint8))
    def test_real_photo(self):
        from skimage import data
        a,b,gt=data.stereo_motorcycle()
        d=block_disparity(a,b)
        self.assertEqual(d.shape,gt.shape)
        self.assertTrue(np.isfinite(d).any())
        self.assertTrue(np.isnan(d).any())

if __name__=='__main__':unittest.main()
