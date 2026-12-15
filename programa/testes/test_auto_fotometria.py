import unittest
import numpy as np
from auto_fotometria import select

class AutoTests(unittest.TestCase):
    def test_gain_and_preservation(self):
        a=np.array([[2.,np.nan,0.,np.nan]])
        b=np.array([[3.,4.,np.nan,np.nan]])
        c=np.array([[1.,np.nan,np.nan,np.nan]])
        m=dict(none=a,percentile=b,clahe=c)
        chosen,d,scores=select(m)
        self.assertEqual(chosen,'percentile')
        np.testing.assert_allclose(d,b,equal_nan=True)
        self.assertEqual(scores['none'],.25)
        self.assertEqual(select(m,.3)[0],'none')
    def test_ties_and_no_data(self):
        a=np.full((2,2),np.nan)
        chosen,d,scores=select(dict(none=a,percentile=a,clahe=a))
        self.assertEqual(chosen,'none')
        self.assertTrue(np.isnan(d).all())
    def test_invalid(self):
        a=np.ones((2,2))
        m=dict(none=a,percentile=a,clahe=a[:1])
        with self.assertRaises(ValueError):select(m)
        with self.assertRaises(ValueError):select(dict(none=a,percentile=a,clahe=a),-1)

if __name__=='__main__': unittest.main()
