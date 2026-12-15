import unittest
import numpy as np
from medidas3d import measure


class MeasurementTests(unittest.TestCase):
    def test_plane_and_radial(self):
        r=measure(np.ones((2,2),np.int32),np.full((2,2),2.),2,2,0,0)[0]
        np.testing.assert_allclose(r['center_xyz_m'],[.5,.5,2.])
        np.testing.assert_allclose(r['span_p10_p90_xyz_m'],[1.,1.,0.])
        self.assertGreater(r['radial_median_m'],r['z_median_m'])

    def test_unknown_and_invalid(self):
        rows=measure(np.array([[0,1,1,2]]),np.array([[1.,2.,np.nan,-1.]]),2,2,0,0)
        self.assertEqual(rows[0]['valid_fraction'],.5)
        self.assertIsNone(rows[1]['center_xyz_m'])
        self.assertEqual(measure(np.zeros((1,1),int),np.ones((1,1)),1,1,0,0),[])
        with self.assertRaises(ValueError): measure(np.ones((1,1),int),np.ones((1,1)),0,1,0,0)
        with self.assertRaises(ValueError): measure(np.ones((1,2),int),np.ones((1,1)),1,1,0,0)


if __name__=='__main__': unittest.main()
