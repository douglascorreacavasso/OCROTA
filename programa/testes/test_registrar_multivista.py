import tempfile
import json
import unittest
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from registrar_multivista import register
from multivista import run

class RegisterTests(unittest.TestCase):
    def fixture(self,root,blank=False):
        a=cv2.GaussianBlur(np.random.default_rng(17).integers(0,256,(240,320,3),dtype=np.uint8),(3,3),0)
        views=[]
        for i in range(3):
            p=root/str(i);p.mkdir()
            b=cv2.warpAffine(a,np.float32([[1,0,8*i],[0,1,0]]),(320,240))
            if blank and i==1:b=np.zeros_like(b)
            Image.fromarray(b).save(p/"antes.png")
            Image.fromarray(np.full((240,320),255,np.uint8)).save(p/"mascara.png")
            np.save(p/"distancia_m.npy",np.full((240,320),2.,np.float32))
            (p/"resultado.json").write_text(json.dumps(dict(distance_kind="calibrated_stereo_m")))
            views.append(dict(id=str(i),source=str(i),intrinsics=[220,220,160,120]))
        spec=root/"input.json";spec.write_text(json.dumps(dict(units="m",static_scene_declared=True,views=views)))
        return spec
    def test_real_registration_and_fusion(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=self.fixture(root)
            r=register(spec,root/"poses.json")
            self.assertEqual(len(r["checks"]),2)
            self.assertAlmostEqual(r["views"][2]["world_from_camera"][0][3],-16*2/220,delta=.075)
            f=run(root/"poses.json",root/"fusion",.08,4)
            self.assertGreater(f["multiple_view_voxels"],0)
            self.assertEqual(f["registration_basis_declared"],"ordered_adjacent_metric_pose")
    def test_rejection_does_not_publish(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=self.fixture(root,True)
            with self.assertRaisesRegex(ValueError,"rejected"):register(spec,root/"poses.json")
            self.assertFalse((root/"poses.json").exists())

if __name__=="__main__":unittest.main()
