import unittest
import numpy as np
from regioes3d import regions

class RegionsTests(unittest.TestCase):
    def test_layers_and_gaps(self):
        m=np.array([[255,255,255,0,127],[255,255,255,0,127]])
        d=np.array([[1.,1.,3.,3.,3.],[1.,1.,3.,3.,3.]])
        labels,rows=regions(m,d,.1,1,True)
        self.assertEqual(len(rows),3)
        self.assertEqual(sorted(r['pixels'] for r in rows),[2,2,4])
        self.assertTrue((labels[:,4]==0).all())
        self.assertNotEqual(labels[0,1],labels[0,2])
        self.assertNotEqual(labels[0,2],labels[0,3])
        self.assertEqual(len(regions(m,d,.1,3,True)[1]),1)
    def test_relative(self):
        m=np.full((1,5),255); d=np.array([[0.,.02,np.nan,.8,2.]])
        labels,rows=regions(m,d,.05,1)
        self.assertEqual(len(rows),2)
        self.assertEqual(labels.tolist(),[[1,1,0,2,0]])
    def test_empty_and_invalid(self):
        m=np.full((2,2),127); d=np.ones((2,2))
        self.assertEqual(regions(m,d)[1],[])
        with self.assertRaises(ValueError): regions(m,d,-1)
        with self.assertRaises(ValueError): regions(m,d[:1])

if __name__=='__main__': unittest.main()
