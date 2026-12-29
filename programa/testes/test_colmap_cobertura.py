import tempfile
import unittest
from pathlib import Path
import numpy as np
from colmap_cobertura import audit,audit_model
try:
    import pycolmap
except ImportError:
    pycolmap=None
class CoverageTest(unittest.TestCase):
    def test_full_ring_and_gap(self):
        theta=np.radians(np.arange(24)*15+7.5)
        x=np.column_stack((np.cos(theta),np.sin(theta),np.zeros(24)))
        r=audit(x,object_center=[0,0,0],up_axis=[0,0,1])
        self.assertEqual(r["angular_bin_fraction"],1.)
        self.assertAlmostEqual(r["largest_azimuth_gap_deg"],15.)
        self.assertEqual(r["upper_view_count"],0)
        self.assertFalse(r["full_360_coverage_verified"])
        r=audit(x[:8],object_center=[0,0,0],up_axis=[0,0,1])
        self.assertGreater(r["largest_azimuth_gap_deg"],180)
        self.assertLess(r["angular_bin_fraction"],1.)
    def test_invalid(self):
        with self.assertRaises(ValueError):audit([[0,0,0]]*3,object_center=[0,0,0],up_axis=[0,0,1])
        with self.assertRaises(ValueError):audit([[1,0,0]]*3,object_center=[0,0,0],up_axis=[0,0,2])
    @unittest.skipIf(pycolmap is None,"Optional PyCOLMAP")
    def test_native_model(self):
        with tempfile.TemporaryDirectory() as d:
            r=pycolmap.synthesize_dataset(pycolmap.SyntheticDatasetOptions())
            r.write(d)
            report=audit_model(d,object_center=[0,0,0],up_axis=[0,0,1])
            self.assertEqual(report["registered_camera_count"],len(r.reg_image_ids()))
            self.assertFalse(report["metric_scale_verified"])
