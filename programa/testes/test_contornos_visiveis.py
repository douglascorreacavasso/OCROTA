import unittest
import numpy as np
from contornos_visiveis import trace

class Contours(unittest.TestCase):
    def test_100_regions_with_hole(self):
        for seed in range(100):
            with self.subTest(seed=seed):
                rng=np.random.default_rng(seed)
                x,y=map(int,rng.integers(4,30,2))
                m=np.zeros((80,80),np.uint8)
                m[y:y+24,x:x+24]=255
                m[y+7:y+13,x+7:x+13]=0
                r=trace(m)["regions"][0]
                self.assertEqual(r["area_px"],540)
                self.assertEqual(r["bbox_px"],[x,y,24,24])
                self.assertEqual(sum(p["hole"] for p in r["paths"]),1)
                self.assertFalse(r["touches_unknown"])
                m[y:y+24,x-1]=127
                r=trace(m)["regions"][0]
                self.assertTrue(r["touches_unknown"])
                self.assertEqual(r["status"],"incomplete_visible_boundary")
    def test_empty_invalid_border(self):
        m=np.full((30,30),127,np.uint8)
        self.assertEqual(trace(m)["regions"],[])
        m[:10,:10]=255
        self.assertTrue(trace(m)["regions"][0]["touches_image_border"])
        m[20,20]=128
        with self.assertRaises(ValueError):trace(m)

if __name__=="__main__": unittest.main()
