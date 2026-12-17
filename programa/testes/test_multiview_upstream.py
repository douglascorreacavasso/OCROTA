import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from colmap_multivista import reconstruct
from uv_atlas import unwrap
try:
    import pycolmap
except ImportError:
    pycolmap=None
try:
    import xatlas
except ImportError:
    xatlas=None
@unittest.skipIf(xatlas is None,"Optional xatlas")
class AtlasTest(unittest.TestCase):
    def test_real_uv(self):
        v=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0]],np.float32)
        f=np.array([[0,1,2],[0,2,3]],np.uint32)
        r=unwrap(v,f)
        self.assertEqual(r["faces"].shape,(2,3))
        np.testing.assert_array_equal(r["source_vertex_indices"][r["faces"]],f)
        self.assertTrue(np.isfinite(r["uv"]).all())
        self.assertFalse(r["texture_baked"])
@unittest.skipIf(pycolmap is None,"Optional PyCOLMAP")
class ColmapTest(unittest.TestCase):
    def test_real_pipeline_negative(self):
        # Real SIFT/matching/mapper on featureless inputs must not invent a model.
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/"images";source.mkdir()
            for i in range(3):Image.new("RGB",(128,128),(120,120,120)).save(source/f"{i}.png")
            result=reconstruct(source,root/"result")
            self.assertEqual(result["status"],"no_model")
            self.assertFalse(result["full_360_coverage_verified"])
    def test_upstream_synthetic_reconstruction(self):
        # Exercise native reconstruction/PLY API with upstream known 3D geometry.
        with tempfile.TemporaryDirectory() as d:
            options=pycolmap.SyntheticDatasetOptions()
            options.num_points3D=200
            r=pycolmap.synthesize_dataset(options)
            self.assertGreater(r.num_points3D(),0)
            p=Path(d)/"cloud.ply";r.export_PLY(str(p))
            self.assertTrue(p.is_file())
class InputTest(unittest.TestCase):
    def test_too_few_images(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):reconstruct(d,Path(d)/"out")
    def test_degenerate(self):
        with self.assertRaises(ValueError):unwrap([[0,0,0],[1,0,0],[2,0,0]],[[0,1,2]])
