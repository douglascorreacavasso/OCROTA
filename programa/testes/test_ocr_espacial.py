import unittest
import numpy as np
from ocr_espacial import locate


class SpatialTests(unittest.TestCase):
    def test_geometry_and_unknown(self):
        mask=np.array([[255,255,0,127],[255,255,0,127]],np.uint8)
        depth=np.array([[2.,2.,4.,np.nan],[2.,2.,4.,np.nan]])
        def word(box,layer,confidence=90):
            return dict(box=box,layer=layer,confidence=confidence,text='test')
        rows=locate([word([0,0,2,2],'foreground'),word([2,0,3,2],'background'),word([3,0,4,2],'unknown'),word([0,0,2,2],'foreground',10)],mask,depth,2,2,0,0,min_samples=2)
        np.testing.assert_allclose(rows[0]['xyz_m'],[.5,.5,2])
        np.testing.assert_allclose(rows[1]['xyz_m'],[4,1,4])
        self.assertEqual([r['status'] for r in rows],['located','located','unknown_layer','low_ocr_confidence'])
        self.assertIsNone(rows[2]['xyz_m']); self.assertIsNone(rows[3]['xyz_m'])
        self.assertEqual(locate([word([0,0,2,2],'foreground')],mask,depth,2,2,0,0)[0]['status'],'insufficient_depth')

    def test_invalid(self):
        with self.assertRaises(ValueError): locate([],np.zeros((2,2)),np.zeros((2,2)),0,2,0,0)
        with self.assertRaises(ValueError): locate([],np.zeros((2,2)),np.zeros((3,2)),2,2,0,0)


if __name__=='__main__': unittest.main()
