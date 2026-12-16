import unittest
import numpy as np
from shape_rules_r14 import build,emission
from scene_r14 import render
class Tests(unittest.TestCase):
    def setUp(self):
        y,x=np.indices((64,64));self.m=(x-31)**2+(y-31)**2<25**2;self.rgb=np.full((64,64,3),80,np.uint8);self.rgb[self.m]=[120,90,60]
    def test_closed(self):
        for k in ('shield','disk','pillar','banner'):
            v,f,c,m,r=build(self.rgb,self.m,k,detail=32);self.assertTrue(r['watertight']);self.assertGreater(r['volume'],0)
    def test_rear(self):
        v,f,c,_,_=build(self.rgb,self.m,'shield',detail=32);w,g,d,_,_=build(self.rgb,self.m,'shield',rear='mirror',detail=32);np.testing.assert_array_equal(v,w);np.testing.assert_array_equal(f,g);self.assertGreater(np.abs(c-d).mean(),.001)
    def test_shadow(self):
        v,f,c,_,_=build(self.rgb,self.m,'disk',detail=32);a,m,s=render(v,f,c,size=96);b,n,t=render(v,f,c,size=96,shadow=False);np.testing.assert_array_equal(m,n);self.assertGreater(s['receiver_shadow_pixels'],0);self.assertEqual(t['receiver_shadow_pixels'],0);self.assertGreater(np.abs(a.astype(float)-b)[~m].mean(),1)
    def test_emission(self):
        self.rgb[:]=[40,30,20];self.rgb[3,4]=[255,200,40];a,_=emission(self.rgb,self.m);self.assertGreater(a[3,4],.05);self.assertFalse(self.m[3,4])
if __name__=='__main__':unittest.main(verbosity=2)
