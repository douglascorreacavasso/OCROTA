import unittest
import tempfile
from pathlib import Path
import numpy as np
from malha3d import build_mesh, write_mesh, run


class MeshTests(unittest.TestCase):
    def mesh(self, z, mask):
        return build_mesh(np.zeros((*z.shape,3),np.uint8),z,mask,2,2,0,0,1)

    def test_flat(self):
        xyz,rgb,labels,faces,stats=self.mesh(np.ones((2,2)),np.full((2,2),255,np.uint8))
        self.assertEqual(len(faces),2)
        self.assertEqual(stats['foreground_faces'],2)
        self.assertEqual(len(set(faces[0])),3)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.ply'; write_mesh(p,xyz,rgb,labels,faces)
            head,body=p.read_bytes().split(b'end_header\n',1)
            self.assertIn(b'element face 2',head)
            self.assertEqual(len(body),16*4+13*2)

    def test_layer_gap_and_unknown(self):
        z=np.ones((2,2)); m=np.array([[255,0],[255,0]],np.uint8)
        self.assertEqual(len(self.mesh(z,m)[3]),0)
        m[:]=255; z[:,1]=3
        self.assertEqual(len(self.mesh(z,m)[3]),0)
        z[:]=1; m[0,0]=127
        self.assertEqual(len(self.mesh(z,m)[3]),1)
        z[:]=np.nan
        self.assertEqual(len(self.mesh(z,m)[3]),0)

    def test_relative_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'resultado.json').write_text('{"distance_kind":"relative"}')
            with self.assertRaises(ValueError): run(p,p/'out',2,2,0,0)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError): self.mesh(np.ones((2,2)),np.ones((2,2)))
        with self.assertRaises(ValueError): build_mesh(np.zeros((2,2,3),np.uint8),np.ones((2,2)),np.zeros((2,2)),0,2,0,0)


if __name__=='__main__': unittest.main()
