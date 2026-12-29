import unittest
import numpy as np
from evidencia_optica import inspect
class OpticalEvidenceTest(unittest.TestCase):
    def test_controlled_pairs(self):
        for protocol in ("fixed_view_lighting_change","fixed_view_polarization_change","known_background_change"):
            for i in range(20):
                a=np.full((64,80,3),150,np.uint8);b=a.copy();x=5+i;b[10:25,x:x+15]=80
                r=inspect(a,b,protocol=protocol)
                self.assertEqual(r["regions"][0]["box_xyxy"],[x,10,x+15,25])
                self.assertFalse(r["transparency_verified"])
                self.assertFalse(r["reflection_verified"])
    def test_no_evidence_and_invalid(self):
        a=np.full((32,32,3),150,np.uint8)
        self.assertEqual(inspect(a,a,protocol="known_background_change")["regions"],[])
        with self.assertRaises(ValueError):inspect(a,a,protocol="unknown")
        with self.assertRaises(ValueError):inspect(a,a[:16],protocol="known_background_change")
