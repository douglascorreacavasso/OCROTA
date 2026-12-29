import unittest
import numpy as np
from PIL import Image
from ocr_perspectiva import rectify,run

class PerspectiveTest(unittest.TestCase):
    def test_roundtrip(self):
        im=Image.new("RGB",(200,160))
        for seed in range(100):
            rng=np.random.default_rng(seed)
            a=int(rng.integers(5,20))
            corners=[[a,10],[170,20],[185,130],[10,145]]
            def reader(p,**kw):
                return [{"text":"R$ 12,90","confidence":90,"box":[0,0,p.width,p.height]}]
            r=run(im,corners,recognizer=reader)
            np.testing.assert_allclose(r["words"][0]["source_polygon_px"],corners,atol=1e-5)
            self.assertEqual(r["words"][0]["text"],"R$ 12,90")
            self.assertFalse(r["orientation_verified"])
    def test_rotated_plane(self):
        a=np.zeros((100,100,3),np.uint8)
        a[10:30,60:80]=[255,0,0]
        # 90-degree clockwise source orientation; selected top-left is upper-right.
        p,_=rectify(Image.fromarray(a),[[79,10],[79,89],[10,89],[10,10]])
        self.assertGreater(np.asarray(p)[:10,:10,0].mean(),240)
    def test_reject(self):
        im=Image.new("RGB",(100,100))
        for p in ([[0,0],[80,80],[80,0],[0,80]],[[0,0],[2,0],[2,2],[0,2]],[[0,0],[110,0],[90,90],[0,90]]):
            with self.assertRaises(ValueError): rectify(im,p)
        with self.assertRaises(ValueError): rectify(im,[[0,0],[99,0],[99,99],[0,99]],max_pixels=64)
    def test_invalid_observation(self):
        im=Image.new("RGB",(100,100))
        with self.assertRaises(ValueError):
            run(im,[[0,0],[99,0],[99,99],[0,99]],recognizer=lambda *a,**k:[{"text":"A","confidence":90,"box":[-1,0,10,10]}])
