import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from multivista import run
from fusao_multivista import SceneFusion,Camera

class MultiView(unittest.TestCase):
    def test_registered_views_and_support(self):
        rgb=np.full((32,32,3),120,np.uint8)
        z=np.full((32,32),2.,np.float32)
        c=Camera(100,100,16,16)
        f=SceneFusion(.08)
        f.add(rgb,z,c,np.eye(4),"a",stride=1)
        p=np.eye(4);p[0,3]=.16
        f.add(rgb,z,c,p,"b",stride=1)
        xyz,colors,hits=f.points(2)
        self.assertGreater(len(xyz),0)
        self.assertTrue(np.allclose(xyz[:,2],2.))
        self.assertTrue(np.all(hits==2))
        self.assertTrue(np.all(colors==120))
        with self.assertRaises(ValueError):f.add(rgb,z,c,p,"b")
    def test_manifest_and_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);views=[]
            for i in range(2):
                p=root/str(i);p.mkdir()
                Image.fromarray(np.zeros((32,32,3),np.uint8)).save(p/"antes.png")
                mask=np.full((32,32),127,np.uint8);mask[8:24,8:24]=255
                Image.fromarray(mask).save(p/"mascara.png")
                np.save(p/"distancia_m.npy",np.full(mask.shape,2.,np.float32))
                (p/"resultado.json").write_text(json.dumps(dict(distance_kind="calibrated_stereo_m")))
                views.append(dict(id=str(i),source=str(i),intrinsics=[100,100,16,16],world_from_camera=np.eye(4).tolist()))
            m=root/"views.json";spec=dict(units="m",static_scene_declared=True,views=views)
            m.write_text(json.dumps(spec));r=run(m,root/"result",.04,1)
            self.assertGreater(r["observed_voxels"],0)
            self.assertEqual(r["observed_voxels"],r["multiple_view_voxels"])
            self.assertEqual(r["views"][0]["stats"]["sampled_valid"],256)
            self.assertTrue((root/"result"/"multivista.ply").is_file())
            with self.assertRaises(FileExistsError):run(m,root/"result")
            spec["views"][1]["source"]="0";m.write_text(json.dumps(spec))
            with self.assertRaises(ValueError):run(m,root/"bad")
            self.assertFalse((root/"bad").exists())
    def test_capacity_and_invalid_pose(self):
        f=SceneFusion(.01,1)
        rgb=np.zeros((32,32,3),np.uint8);z=np.ones((32,32),np.float32)
        with self.assertRaises(OverflowError):f.add(rgb,z,Camera(100,100,16,16),np.eye(4),"a")
        self.assertEqual(len(f.points()[0]),0)
        pose=np.eye(4);pose[0,0]=-1
        with self.assertRaises(ValueError):f.add(rgb,z,Camera(100,100,16,16),pose,"b")

if __name__=="__main__":unittest.main()
