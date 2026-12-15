import unittest
import numpy as np
from regularizacao3d import regularize

class RegularizationTests(unittest.TestCase):
    def test_outlier(self):
        z=np.full((5,5),2.,np.float32);z[2,2]=2.4;m=np.full(z.shape,255,np.uint8)
        a,c=regularize(z,m);self.assertEqual(c.sum(),1);self.assertEqual(a[2,2],2.);self.assertEqual(z[2,2],np.float32(2.4))
    def test_boundaries_unknown(self):
        z=np.full((5,5),2.);z[2,2]=2.4;m=np.full(z.shape,255,np.uint8)
        for value in (0,127):
            m[1,1]=value;self.assertFalse(regularize(z,m)[1].any())
        m[:]=255;z[1,1]=np.nan;self.assertFalse(regularize(z,m)[1].any())
        self.assertTrue(np.isnan(regularize(z,m)[0][1,1]))
    def test_sloped_or_flat(self):
        z=np.tile(np.arange(5)*.1+2,(5,1));m=np.zeros_like(z,np.uint8)
        a,c=regularize(z,m);np.testing.assert_array_equal(a,z);self.assertFalse(c.any())
        self.assertFalse(regularize(np.ones((1,1)),np.zeros((1,1)))[1].any())
    def test_invalid(self):
        with self.assertRaises(ValueError):regularize(np.ones((3,3)),np.ones((3,3)))
        with self.assertRaises(ValueError):regularize(np.ones((3,3)),np.zeros((3,3)),max_spread=-1)

if __name__=='__main__':unittest.main()
