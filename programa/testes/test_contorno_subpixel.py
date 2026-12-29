import unittest
import numpy as np
from contorno_subpixel import trace

class SubpixelTests(unittest.TestCase):
    def test_100_analytic_circles(self):
        yy,xx=np.mgrid[:96,:96]
        for seed in range(100):
            with self.subTest(seed=seed):
                rng=np.random.default_rng(seed)
                cx,cy=rng.uniform(38,55,2);radius=rng.uniform(8,25)
                a=np.hypot(xx-cx,yy-cy)-radius
                r=trace(a,0)
                self.assertEqual(len(r["contours"]),1)
                c=r["contours"][0];p=np.asarray(c["points_xy_px"])
                self.assertTrue(c["closed"])
                err=np.abs(np.hypot(p[:,0]-cx,p[:,1]-cy)-radius)
                self.assertLess(float(err.max()),.04)
                self.assertLess(abs(c["length_px"]-2*np.pi*radius)/(2*np.pi*radius),.01)
    def test_unknown_gap_not_closed(self):
        yy,xx=np.mgrid[:80,:80]
        a=np.hypot(xx-40.2,yy-40.1)-20
        mask=np.ones(a.shape,bool);mask[:,39:43]=False
        r=trace(a,0,mask)
        self.assertEqual(len(r["contours"]),2)
        self.assertTrue(all(not x["closed"] for x in r["contours"]))
        self.assertTrue(all(not any(39<=p[0]<=42 for p in x["points_xy_px"]) for x in r["contours"]))
    def test_reject_binary_and_invalid(self):
        with self.assertRaises(ValueError):trace(np.eye(10),.5)
        with self.assertRaises(ValueError):trace(np.arange(100).reshape(10,10),np.nan)
        with self.assertRaises(ValueError):trace(np.arange(100).reshape(10,10),50,np.ones((10,10),np.uint8))

if __name__=="__main__":unittest.main()
