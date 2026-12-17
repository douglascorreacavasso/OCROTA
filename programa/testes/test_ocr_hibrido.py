import unittest
from PIL import Image
from ocr_hibrido import run
class HybridTest(unittest.TestCase):
    def setUp(self):
        self.image=Image.new("RGB",(100,80))
    def test_agree_and_conflict(self):
        for seed in range(100):
            text=str(seed)+",90"
            def tess(im,**kw): return [{"text":text,"confidence":88,"box":[10,20,40,30]}]
            for other in (text,text.replace(",",".")):
                def rapid(im): return [([[10,20],[40,20],[40,30],[10,30]],other,.9)],0
                r=run(self.image,tesseract=tess,rapid_engine=rapid)
                self.assertEqual(r["status"],"complete")
                self.assertEqual(r["comparisons"][0]["status"],"exact_agreement" if other==text else "conflict")
                self.assertEqual(r["comparisons"][0]["text"],text if other==text else None)
    def test_failure_and_unmatched(self):
        def tess(im,**kw): return [{"text":"A","confidence":88,"box":[1,1,9,9]}]
        def bad(im): raise RuntimeError("not installed")
        r=run(self.image,tesseract=tess,rapid_engine=bad)
        self.assertEqual(r["status"],"partial")
        self.assertEqual(r["unmatched"]["tesseract"],[0])
        self.assertIn("rapidocr",r["errors"])
    def test_no_words(self):
        r=run(self.image,tesseract=lambda *a,**k:[],rapid_engine=lambda x:(None,0))
        self.assertEqual(r["status"],"complete")
        self.assertEqual(r["comparisons"],[])
