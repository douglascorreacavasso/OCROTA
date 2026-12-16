import unittest
from ocr_temporal import fuse
def frame(t,*words):
    return {"timestamp_s":t,"size_px":[200,100],"words":[{"text":s,"box":b,"confidence":90} for s,b in words]}
class TemporalTest(unittest.TestCase):
    def test_literal_and_spatial_separation(self):
        for i in range(100):
            s=str(i)+",90";a=[10,10,60,25];b=[100,10,150,25]
            r=fuse([frame(0,(s,a),(s,b)),frame(.5,(s,[11,10,61,25]),(s,b))],(200,100))
            self.assertEqual(len(r["regions"]),2)
            self.assertTrue(all(x["text"]==s for x in r["regions"]))
    def test_conflict_and_gap(self):
        b=[10,10,60,25]
        r=fuse([frame(0,("1,90",b)),frame(.5,("1.90",b)),frame(3,("1,90",b))],(200,100))
        self.assertEqual([x["status"] for x in r["regions"]],["text_conflict","single_observation"])
        self.assertTrue(all(x["text"] is None for x in r["regions"]))
    def test_ambiguous(self):
        b=[10,10,60,25]
        r=fuse([frame(0,("A",b)),frame(.5,("A",b),("B",b))],(200,100))
        self.assertTrue(all(x["status"]=="ambiguous_association" for x in r["regions"]))
    def test_limits(self):
        with self.assertRaises(ValueError): fuse([frame(0),frame(0)],(200,100))
        with self.assertRaises(ValueError): fuse([frame(0)],(100,100))
        with self.assertRaises(ValueError): fuse([frame(0),frame(1)],(200,100),max_frames=1)
