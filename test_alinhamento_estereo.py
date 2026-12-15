import unittest
from unittest.mock import patch
import numpy as np
from alinhamento_estereo import propose,align

class AlignmentTests(unittest.TestCase):
    def setUp(self):
        self.a=np.array([(x,y) for x in range(30,150,5) for y in range(20,100,5)],float)
        self.report=dict(status='review',reasons=['vertical_misalignment'],matches=len(self.a),p90_abs_vertical_px=4.)
    def test_translation(self):
        for offset in (-4,4):
            b=self.a+[-10,offset]
            self.assertEqual(propose(self.report,self.a,b,(120,200))[0],offset)
    def test_rejection(self):
        b=self.a+[-10,4];b[::2,1]+=3
        self.assertIsNone(propose(self.report,self.a,b,(120,200))[0])
        self.assertIsNone(propose(self.report,self.a,self.a+[-10,20],(120,200))[0])
        self.assertIsNone(propose(dict(self.report,reasons=['vertical_misalignment','disparity_direction_or_range']),self.a,b,(120,200))[0])
    def test_crop_and_postcheck(self):
        l=np.arange(120*200*3,dtype=np.uint8).reshape(120,200,3);r=l.copy()
        after=dict(status='compatible',matches=len(self.a),p90_abs_vertical_px=.2)
        for offset in (-4,4):
            with patch('alinhamento_estereo.diagnose',side_effect=[(self.report,self.a,self.a+[-10,offset]),(after,self.a,self.a)]):
                a,b,m=align(l,r)
            self.assertEqual(m['status'],'corrected');self.assertEqual(a.shape,(116,200,3));np.testing.assert_array_equal(a,l[max(0,-offset):max(0,-offset)+116]);np.testing.assert_array_equal(b,r[max(0,offset):max(0,offset)+116])
        with patch('alinhamento_estereo.diagnose',side_effect=[(self.report,self.a,self.a+[-10,4]),(self.report,self.a,self.a)]):
            a,b,m=align(l,r)
        self.assertIsNone(a);self.assertEqual(m['reason'],'postcheck_failed')
    def test_unchanged(self):
        l=np.zeros((120,200,3),np.uint8)
        with patch('alinhamento_estereo.diagnose',return_value=(dict(status='compatible'),self.a,self.a)):
            a,b,m=align(l,l)
        self.assertEqual(m['status'],'unchanged');np.testing.assert_array_equal(a,l)

if __name__=='__main__':unittest.main()
