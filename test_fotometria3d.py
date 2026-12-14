import unittest
import numpy as np
from fotometria3d import normalize, match


class PhotometryTests(unittest.TestCase):
    def test_constant_and_input(self):
        rgb=np.full((16,16,3),40,np.uint8)
        original=rgb.copy()
        np.testing.assert_array_equal(normalize(rgb),rgb)
        np.testing.assert_array_equal(rgb,original)
        with self.assertRaises(ValueError): normalize(rgb.astype(float))
        with self.assertRaises(ValueError): normalize(rgb,'invalid')

    def test_ramp(self):
        rgb=np.repeat(np.tile(np.arange(30,130,dtype=np.uint8),(16,1))[...,None],3,axis=2)
        for method in ('percentile','clahe'):
            out=normalize(rgb,method)
            self.assertEqual(out.shape,rgb.shape)
            self.assertEqual(out.dtype,np.uint8)
            self.assertGreater(out.max(),out.min())
        self.assertEqual(normalize(rgb).min(),0)
        self.assertEqual(normalize(rgb).max(),255)

    def test_real_photo(self):
        from skimage import data
        l,r,gt=data.stereo_motorcycle()
        d=match(l,np.rint(r*.55).astype(np.uint8),'percentile')
        self.assertEqual(d.shape,gt.shape)
        self.assertTrue(np.isfinite(d).any())
        self.assertTrue(np.isnan(d).any())


if __name__=='__main__': unittest.main()
