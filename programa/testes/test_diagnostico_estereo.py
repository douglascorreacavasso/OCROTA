import unittest
import numpy as np
from diagnostico_estereo import evaluate,diagnose

class StereoDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.a=np.array([(x,y) for x in range(40,160,15) for y in range(20,100,15)],float)
    def test_aligned_and_reversed(self):
        b=self.a-[12,0];self.assertEqual(evaluate(self.a,b,(120,200))['status'],'compatible')
        self.assertIn('disparity_direction_or_range',evaluate(b,self.a,(120,200))['reasons'])
    def test_vertical(self):
        b=self.a+[-12,4];r=evaluate(self.a,b,(120,200));self.assertEqual(r['p90_abs_vertical_px'],4);self.assertIn('vertical_misalignment',r['reasons'])
    def test_insufficient(self):
        self.assertEqual(evaluate(self.a[:3],self.a[:3],(120,200))['status'],'insufficient_evidence')
        self.assertEqual(diagnose(np.zeros((100,200,3),np.uint8),np.zeros((100,200,3),np.uint8))[0]['status'],'insufficient_evidence')
    def test_invalid(self):
        with self.assertRaises(ValueError):evaluate(self.a,self.a+500,(120,200))
        with self.assertRaises(ValueError):diagnose(np.zeros((100,200,3),np.uint8),np.zeros((100,100,3),np.uint8))

if __name__=='__main__':unittest.main()
