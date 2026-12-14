import unittest
import numpy as np
from superficies_local import render

class StyleTests(unittest.TestCase):
    def setUp(self):
        self.model=dict(xyz=np.array([[-.8,-.8,0],[.8,-.8,0],[0,.8,0],[-.8,-.8,.5],[.8,-.8,.5],[0,.8,.5]]),rgb=np.array([[255,0,0],[0,255,0],[0,0,255],[255,255,255],[255,255,255],[255,255,255]],np.uint8),layer=np.array([255]*3+[0]*3),tri=np.array([[0,1,2],[3,4,5]]))
    def test_smooth_and_occlusion(self):
        a,sa=render(self.model,100,100);b,sb=render(self.model,100,100,style='smooth')
        self.assertEqual(sa,sb);self.assertEqual(sa['visible_faces'],1)
        self.assertEqual(a.getpixel((50,50)),(85,85,85))
        self.assertNotEqual(b.getpixel((50,50)),b.getpixel((40,30)))
        self.assertEqual(b.getpixel((50,50)),(61,65,129))
    def test_relief_and_filter(self):
        a,sa=render(self.model,100,100,style='smooth',by_layer=True,layer='0')
        b,sb=render(self.model,100,100,style='relief',by_layer=True,layer='0')
        self.assertEqual(sa,sb);self.assertEqual(a.getpixel((50,50)),(65,150,255))
        self.assertTrue(all(0<c<d for c,d in zip(b.getpixel((50,50)),a.getpixel((50,50)))))
        self.assertEqual(b.getpixel((0,0)),(16,32,52))
    def test_preserve_geometry_and_validate(self):
        xyz=self.model['xyz'].copy();rgb=self.model['rgb'].copy()
        stats=[render(self.model,100,100,yaw=.4,style=s)[1] for s in ('flat','smooth','relief')]
        self.assertEqual(stats[0],stats[1]);self.assertEqual(stats[1],stats[2])
        np.testing.assert_array_equal(xyz,self.model['xyz']);np.testing.assert_array_equal(rgb,self.model['rgb'])
        with self.assertRaises(ValueError):render(self.model,style='unknown')

if __name__=='__main__':unittest.main()
