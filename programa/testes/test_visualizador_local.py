import tempfile
import unittest
from pathlib import Path
import numpy as np
from visualizador_local import load_ply,render,VERTEX,PROPERTIES

class ViewerTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.path=Path(tmp.name)/'cloud.ply'
        v=np.zeros(3,dtype=VERTEX);v['x']=[-1,0,1];v['z']=[2,3,2];v['r']=255;v['layer']=[0,255,255]
        header='\n'.join(['ply','format binary_little_endian 1.0','element vertex 3',*PROPERTIES,'end_header',''])
        self.path.write_bytes(header.encode()+v.tobytes())
    def test_model_and_filters(self):
        m=load_ply(self.path);self.assertEqual(m['vertices'],3)
        a,n=render(m,300,200);self.assertEqual(n,3)
        b,n=render(m,300,200,layer='255',by_layer=True);self.assertEqual(n,2)
        self.assertNotEqual(a.tobytes(),b.tobytes())
        self.assertNotEqual(a.tobytes(),render(m,300,200,yaw=.7)[0].tobytes())
        self.assertNotEqual(a.tobytes(),render(m,300,200,zoom=2)[0].tobytes())
    def test_truncation(self):
        self.path.write_bytes(self.path.read_bytes()[:-1])
        with self.assertRaises(ValueError):load_ply(self.path)
    def test_invalid(self):
        self.path.write_bytes(b'ply\nend_header\n')
        with self.assertRaises(ValueError):load_ply(self.path)

if __name__=='__main__':unittest.main()
