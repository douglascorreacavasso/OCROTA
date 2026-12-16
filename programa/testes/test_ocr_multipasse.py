import unittest
import subprocess
from PIL import Image
from ocr_multipasse import run

class MultipassTest(unittest.TestCase):
    def test_exact_agreement_and_coordinates(self):
        def reader(im,**kw):
            s=im.width//100
            return [{"text":"R$ 1,90","confidence":85,"box":[10*s,20*s,40*s,30*s]}]
        r=run(Image.new("RGB",(100,80)),recognizer=reader)
        self.assertEqual(r["status"],"complete")
        self.assertEqual(len(r["regions"]),1)
        x=r["regions"][0]
        self.assertEqual(x["box"],[10,20,40,30])
        self.assertEqual(x["text"],"R$ 1,90")
        self.assertEqual(len(x["observations"]),3)
    def test_conflict_not_silently_resolved(self):
        def reader(im,**kw):
            s=im.width//100
            return [{"text":"1.90" if s==2 else "1,90","confidence":90,"box":[10*s,20*s,40*s,30*s]}]
        x=run(Image.new("RGB",(100,80)),recognizer=reader)["regions"][0]
        self.assertEqual(x["status"],"conflict")
        self.assertIsNone(x["text"])
    def test_failure_is_explicit(self):
        def reader(im,**kw): raise RuntimeError("missing")
        r=run(Image.new("RGB",(100,80)),recognizer=reader)
        self.assertEqual(r["status"],"failed")
        self.assertEqual(len(r["errors"]),3)
    def test_single_pass_is_unconfirmed(self):
        def reader(im,**kw):
            if im.mode=="L" or im.width!=100: return []
            return [{"text":"abc","confidence":90,"box":[1,1,9,9]}]
        self.assertEqual(run(Image.new("RGB",(100,80)),recognizer=reader)["regions"][0]["status"],"single_pass")

    def test_subprocess_timeout(self):
        def reader(im,**kw): raise subprocess.TimeoutExpired("tesseract",120)
        r=run(Image.new("RGB",(100,80)),recognizer=reader)
        self.assertEqual(r["status"],"failed")
        self.assertEqual(len(r["errors"]),3)
