import unittest
import cv2
import numpy as np
from nitidez3d import balance,sharpness

class BlurTests(unittest.TestCase):
    def setUp(self):
        self.a=np.random.default_rng(42).integers(0,256,(80,100,3),dtype=np.uint8)
    def test_matching_blur(self):
        b=cv2.GaussianBlur(self.a,(0,0),1.3)
        before=self.a.copy(); second=b.copy()
        l,r,info=balance(self.a,b)
        self.assertEqual(info['side'],'left')
        self.assertLess(abs(np.log(sharpness(l)/sharpness(b))),abs(np.log(sharpness(self.a)/sharpness(b))))
        np.testing.assert_array_equal(self.a,before);np.testing.assert_array_equal(r,second)
        self.assertEqual(balance(b,self.a)[2]['side'],'right')
    def test_equal_and_flat(self):
        self.assertEqual(balance(self.a,self.a)[2]['status'],'unchanged')
        flat=np.zeros_like(self.a)
        self.assertIsNone(sharpness(flat));self.assertEqual(balance(flat,self.a)[2]['status'],'insufficient_texture')
    def test_invalid(self):
        with self.assertRaises(ValueError): balance(self.a,self.a[:2])
        with self.assertRaises(ValueError): balance(self.a,self.a,1)
        with self.assertRaises(ValueError): balance(self.a,self.a,sigmas=(0,))
        with self.assertRaises(ValueError): sharpness(self.a.astype(float))

if __name__=='__main__':unittest.main()
