import unittest
import cv2
import numpy as np
from silhueta_medial import analyze
class SilhouetteTest(unittest.TestCase):
    def test_actual_medial_axis_and_hole(self):
        a=np.zeros((100,100),np.uint8)
        cv2.circle(a,(50,50),30,1,-1);cv2.circle(a,(50,50),10,0,-1)
        r=analyze(a.astype(bool))
        self.assertEqual(len(r["contours"]),2)
        self.assertEqual(sum(c["hole_candidate"] for c in r["contours"]),1)
        self.assertGreater(r["medial_axis"].sum(),0)
        self.assertAlmostEqual(r["diameter_summary_px"]["median"],20,delta=3)
        self.assertFalse(r["physical_thickness_verified"])
    def test_rectangle_and_clipping(self):
        a=np.zeros((80,100),bool);a[20:40,10:90]=True
        r=analyze(a)
        self.assertAlmostEqual(r["diameter_summary_px"]["max"],20,delta=2)
        self.assertEqual(len(r["contours"][0]["polygon_px"]),4)
        a[:20,10:90]=True
        r=analyze(a)
        self.assertTrue(r["touches_image_boundary"]);self.assertIsNone(r["diameter_summary_px"])
    def test_invalid(self):
        with self.assertRaises(ValueError):analyze(np.zeros((20,20),bool))
        with self.assertRaises(ValueError):analyze(np.ones((20,20),np.uint8))
        with self.assertRaises(ValueError):analyze(np.ones((20,20),bool),max_pixels=100)
