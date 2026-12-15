import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from nuvem3d import points, run


class CloudTests(unittest.TestCase):
    def test_geometry(self):
        rgb = np.zeros((2,3,3), np.uint8)
        d = np.array([[2.,2.,np.nan],[2.,2.,2.]])
        m = np.array([[255,0,127],[127,255,0]], np.uint8)
        xyz, _, labels = points(rgb,d,m,2,2,1,0,1)
        np.testing.assert_allclose(xyz,[[-1,0,2],[0,0,2],[0,1,2],[1,1,2]])
        self.assertEqual(labels.tolist(),[255,0,255,0])
        self.assertEqual(len(points(rgb,d,m,2,2,1,0,1,'foreground')[0]),2)
        with self.assertRaises(ValueError): points(rgb,d,m,0,2,1,0)
        with self.assertRaises(ValueError): points(rgb,d,m,2,2,1,0,0)

    def test_relative_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'resultado.json').write_text('{"distance_kind":"relative_nearness_0_far_1_near"}')
            with self.assertRaises(ValueError): run(p,p/'out',1,1,0,0)

    def test_real_stereo(self):
        from skimage import data
        from visao3d import stereo, metric_depth, save_report
        l,r,gt=data.stereo_motorcycle()
        d=stereo(l,r); z=metric_depth(d,994.978,.193001,31.086)
        ref=metric_depth(gt,994.978,.193001,31.086)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); mask=save_report(l,d,p,z,3.)
            stats=run(p,p/'cloud',994.978,994.978,311.193,254.877,2)
            xyz,_,labels=points(l,z,mask,994.978,994.978,311.193,254.877,2)
            self.assertEqual(stats['vertices'],len(xyz)); self.assertGreater(len(xyz),50000)
            self.assertEqual(stats['foreground']+stats['background'],len(xyz))
            v,u=np.where(np.isfinite(z[::2,::2]) & (z[::2,::2]>0) & (mask[::2,::2]!=127))
            np.testing.assert_allclose(xyz[:,0]*994.978/xyz[:,2]+311.193,u*2,atol=.0001)
            np.testing.assert_allclose(xyz[:,1]*994.978/xyz[:,2]+254.877,v*2,atol=.0001)
            truth=ref[v*2,u*2]; valid=np.isfinite(truth)
            stats['depth_mae_m']=float(np.abs(xyz[valid,2]-truth[valid]).mean())
            self.assertLess(stats['depth_mae_m'],.15)
            blob=(p/'cloud'/'nuvem.ply').read_bytes(); head,payload=blob.split(b'end_header\n',1)
            self.assertIn(f'element vertex {len(xyz)}'.encode(),head)
            self.assertEqual(len(payload),16*len(xyz))
            print(json.dumps(stats,indent=2))


if __name__ == '__main__': unittest.main()
