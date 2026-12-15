import unittest
import numpy as np
from confianca3d import assess

class QualityTests(unittest.TestCase):
    def test_accept_and_missing(self):
        labels=np.array([[1,1,2,2,0]])
        r=np.array([[2.,2.,3.,3.,1.]])
        c=np.array([[2.,2.,3.,np.nan,1.]])
        a,b=assess(labels,r,c,min_samples=2)
        self.assertEqual(a['accepted_z_m'],2.)
        self.assertIsNone(b['accepted_z_m'])
        self.assertEqual(set(b['reasons']),{'insufficient_samples','low_agreement_coverage'})
    def test_shift_spread(self):
        labels=np.ones((1,3),int);r=np.array([[1.,1.,1.]])
        c=np.array([[2.,3.,4.]])
        a=assess(labels,r,c,min_samples=1)[0]
        self.assertEqual(set(a['reasons']),{'median_shift','depth_dispersion'})
        self.assertIsNone(a['accepted_z_m'])
    def test_no_data_and_invalid(self):
        labels=np.ones((1,1),int);d=np.full((1,1),np.nan)
        self.assertIsNone(assess(labels,d,d)[0]['accepted_z_m'])
        self.assertEqual(assess(labels*0,d,d),[])
        with self.assertRaises(ValueError): assess(labels,d,d,min_fraction=0)
        with self.assertRaises(ValueError): assess(labels,d,d[:0])

if __name__=='__main__': unittest.main()
