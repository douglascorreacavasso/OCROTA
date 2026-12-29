import unittest
from PIL import Image
from ocr_microtexto import run
class MicrotextTest(unittest.TestCase):
    def test_overlap_and_coordinates(self):
        for n in range(100):
            calls=[0]
            def reader(im,**kw):
                i=calls[0];calls[0]+=1
                # 100x64 source; tiles start at x=0 and x=36.
                x=42 if i==0 else 6
                return [{"text":str(n)+",90","confidence":88,"box":[x*3,30,(x+8)*3,48]}]
            r=run(Image.new("RGB",(100,64)),tile=64,overlap=28,recognizer=reader)
            self.assertEqual(r["tile_count"],2)
            self.assertEqual(len(r["regions"]),1)
            self.assertEqual(r["regions"][0]["box"],[42,10,50,16])
            self.assertEqual(len(r["regions"][0]["observations"]),2)
    def test_conflict(self):
        calls=[0]
        def reader(im,**kw):
            i=calls[0];calls[0]+=1;x=42 if i==0 else 6
            return [{"text":"1,90" if i==0 else "1.90","confidence":88,"box":[x*3,30,(x+8)*3,48]}]
        r=run(Image.new("RGB",(100,64)),tile=64,overlap=28,recognizer=reader)
        self.assertEqual(r["regions"][0]["status"],"conflict")
        self.assertIsNone(r["regions"][0]["text"])
    def test_budget_and_failure(self):
        with self.assertRaises(ValueError): run(Image.new("RGB",(200,200)),tile=64,overlap=16,max_tiles=1)
        def fail(*a,**k): raise RuntimeError("unavailable")
        r=run(Image.new("RGB",(32,32)),recognizer=fail)
        self.assertEqual(r["status"],"failed")
    def test_internal_edge(self):
        def reader(im,**kw): return [{"text":"A","confidence":90,"box":[0,30,6,45]}]
        r=run(Image.new("RGB",(100,64)),tile=64,overlap=28,recognizer=reader)
        self.assertEqual(r["regions"][1]["status"],"clipped_only")
