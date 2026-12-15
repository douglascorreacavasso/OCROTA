import unittest
import numpy as np
from programa.motores.material_curvature import observe
class MaterialCurvature(unittest.TestCase):
    def test_assumed_depth(self):
        r=observe(np.full((100,100,3),90,np.uint8))
        self.assertEqual(r['patch'].shape,(256,256,3))
        self.assertTrue(np.all(r['patch']==90))
        self.assertGreater(r['prior_depth'][50,50],r['prior_depth'][50,90])
        self.assertEqual(r['depth_kind'],'assumed_sphere_not_measured')
