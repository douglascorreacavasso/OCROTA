import tempfile
import unittest
from pathlib import Path
import cv2
import numpy as np
from memoria_superficies import SurfaceMemory,describe
class SurfaceMemoryTest(unittest.TestCase):
    def test_reopen_and_multimodal(self):
        m=np.zeros((96,96),np.uint8);cv2.circle(m,(48,48),30,1,-1);m=m.astype(bool)
        a=np.zeros((96,96,3),np.uint8);a[m]=[150,80,40]
        b=a.copy();b[m]=[40,120,180];b[::5,m.any(axis=0)]=[180,180,180]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"surface.sqlite"
            with SurfaceMemory(p) as s:
                digest=s.add(a,m,"warm reference",reviewed=True)
                s.add(b,m,"striped reference",reviewed=True)
                self.assertEqual(s.add(a,m,"warm reference",reviewed=True),digest)
                with self.assertRaises(ValueError):s.add(a,m,"conflict",reviewed=True)
                with self.assertRaises(ValueError):s.add(a,m,"unreviewed",reviewed=False)
            with SurfaceMemory(p) as s:
                r=s.query(a,m)
                self.assertEqual(r["matches"][0]["digest"],digest)
                self.assertEqual(r["matches"][0]["distance"],0.)
                self.assertGreater(r["matches"][1]["distances"]["appearance"],0.)
                self.assertFalse(r["material_identity_verified"])
                self.assertFalse(r["neural_training_performed"])
    def test_invalid(self):
        with self.assertRaises(ValueError):describe(np.zeros((32,32,3),np.uint8),np.ones((32,32),bool))
