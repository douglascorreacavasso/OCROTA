import unittest
import tempfile
import json
from pathlib import Path
import numpy as np
from PIL import Image
from regioes3d import run
from vision_common.material import MATERIALS
class MaterialRegion(unittest.TestCase):
    def test_actual_region_export(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/"depth";src.mkdir()
            Image.fromarray(np.full((40,40,3),120,np.uint8)).save(src/"antes.png")
            Image.fromarray(np.full((40,40),255,np.uint8)).save(src/"mascara.png")
            np.save(src/"distancia_m.npy",np.full((40,40),2.,np.float32))
            (src/"resultado.json").write_text(json.dumps(dict(distance_kind="calibrated_stereo_m")))
            m=dict(feature_version=1,materials=list(MATERIALS),w=np.zeros((537,32)).tolist(),b=[0]*32,v=np.zeros((32,4)).tolist(),c=[5,0,0,0])
            a=run(src,root/"plain")
            b=run(src,root/"model",material_model=m)
            self.assertEqual(a["regions"][0]["pixels"],b["regions"][0]["pixels"])
            self.assertEqual(b["regions"][0]["material_appearance"]["material_candidate"],"paper")
            self.assertNotIn("material_appearance",a["regions"][0])
            self.assertFalse(b["regions"][0]["material_appearance"]["composition_verified"])
            self.assertEqual(json.loads((root/"model"/"regioes.json").read_text()),b)
if __name__=="__main__":unittest.main()
