import tempfile
import unittest
from pathlib import Path
import numpy as np
from superficies_local import load_mesh,render,VERTEX,FACE,PROPS


class SurfaceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.path=Path(tmp.name)/'mesh.ply'
        v=np.zeros(6,dtype=VERTEX);v['x']=[-1,1,0]*2;v['y']=[-1,-1,1]*2;v['z']=[2,2,2,3,3,3];v['r'][:3]=255;v['b'][3:]=255;v['layer'][:3]=255
        self.v=v;self.f=np.zeros(2,dtype=FACE);self.f['count']=3;self.f['indices']=[[0,1,2],[3,4,5]]
        self.write()
    def write(self):
        header='\n'.join(['ply','format binary_little_endian 1.0','element vertex 6',*PROPS,'element face 2','property list uchar int vertex_indices','end_header',''])
        self.path.write_bytes(header.encode()+self.v.tobytes()+self.f.tobytes())
    def test_occlusion_and_filter(self):
        m=load_mesh(self.path);im,stats=render(m,100,100)
        self.assertEqual(im.getpixel((50,50)),(255,0,0));self.assertEqual(stats['visible_faces'],1)
        im,stats=render(m,100,100,layer='0');self.assertEqual(im.getpixel((50,50)),(0,0,255));self.assertEqual(stats['faces_considered'],1)
        self.assertNotEqual(render(m,100,100,yaw=.6)[0].tobytes(),render(m,100,100)[0].tobytes())
    def test_crossing_depth(self):
        self.v['z'][:3]=[1,4,2.5];self.v['z'][3:]=2.5;self.write()
        im,stats=render(load_mesh(self.path),100,100)
        self.assertEqual(im.getpixel((42,45)),(255,0,0));self.assertEqual(im.getpixel((57,45)),(0,0,255));self.assertEqual(stats['visible_faces'],2)
    def test_bad_faces(self):
        for indices in ([0,1,6],[0,1,3],[0,1,1]):
            self.f['indices'][0]=indices;self.write()
            with self.assertRaises(ValueError):load_mesh(self.path)
    def test_truncated_and_invalid_view(self):
        m=load_mesh(self.path)
        with self.assertRaises(ValueError):render(m,zoom=5)
        self.path.write_bytes(self.path.read_bytes()[:-1])
        with self.assertRaises(ValueError):load_mesh(self.path)

if __name__=='__main__':unittest.main()
