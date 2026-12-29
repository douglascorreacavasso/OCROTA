import tempfile
import unittest
from pathlib import Path
from PIL import Image
from colmap_denso import prepare,densify
try:
    import pycolmap
except ImportError:
    pycolmap=None

@unittest.skipIf(pycolmap is None,"Optional PyCOLMAP")
class DenseWorkspaceTest(unittest.TestCase):
    def test_real_undistortion_and_cpu_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);source=p/"images";source.mkdir();model=p/"model";model.mkdir()
            options=pycolmap.SyntheticDatasetOptions()
            options.num_points3D=200
            rec=pycolmap.synthesize_dataset(options)
            rec.write(str(model))
            for i in rec.reg_image_ids():
                im=rec.image(i);camera=rec.camera(im.camera_id)
                path=source/im.name;path.parent.mkdir(parents=True,exist_ok=True)
                Image.new("RGB",(camera.width,camera.height),(90,120,150)).save(path)
            out=p/"dense"
            r=prepare(source,model,out,max_side=512)
            self.assertEqual(r["status"],"prepared")
            self.assertTrue((out/"stereo"/"patch-match.cfg").is_file())
            self.assertFalse(r["dense_cloud_created"])
            if not pycolmap.has_cuda:
                self.assertEqual(densify(out)["status"],"cuda_unavailable")
                self.assertFalse((out/"dense.ply").exists())
    def test_missing_workspace(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):densify(d)
