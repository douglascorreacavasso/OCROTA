import tempfile
import unittest
from pathlib import Path
import cv2
import numpy as np
from biblioteca_geometrica import ShapeLibrary,describe
def mask(kind,dx=0):
    a=np.zeros((96,96),np.uint8)
    if kind=="circle":cv2.circle(a,(45+dx,48),20,1,-1)
    else:cv2.rectangle(a,(20+dx,40),(70+dx,55),1,-1)
    return a.astype(bool)
class ShapeLibraryTest(unittest.TestCase):
    def test_native_descriptor_and_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"shapes.sqlite"
            a=mask("circle")
            with ShapeLibrary(p,max_items=2) as m:
                digest=m.add(a,"circle",reviewed=True)
                m.add(mask("rectangle"),"rectangle",reviewed=True)
                self.assertEqual(m.add(a,"circle",reviewed=True),digest)
                with self.assertRaises(ValueError):m.add(a,"other",reviewed=True)
                with self.assertRaises(ValueError):m.add(mask("circle",1),"circle",reviewed=False)
            with ShapeLibrary(p,max_items=2) as m:
                for i in range(10):
                    r=m.query(mask("circle",i))
                    self.assertEqual(r["matches"][0]["label"],"circle")
                    self.assertFalse(r["neural_training_performed"])
                self.assertEqual(m.query(mask("rectangle"))["matches"][0]["label"],"rectangle")
    def test_clipped(self):
        a=mask("circle");a[0,0]=True
        with self.assertRaises(ValueError):describe(a)
