import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from explorar_regioes import load,inspect,isolate,export,from_display

class ExplorerTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.p=Path(tmp.name)
        self.labels=np.array([[1,1,0],[2,0,1]],np.int32)
        self.mask=np.array([[255,255,127],[0,0,255]],np.uint8)
        self.depth=np.array([[2.,2.1,np.nan],[4.,4.,2.2]])
        Image.fromarray(np.full((2,3,3),150,np.uint8)).save(self.p/'antes.png')
        self.write()
    def write(self):
        Image.fromarray(self.mask).save(self.p/'mascara.png');np.save(self.p/'regioes.npy',self.labels);np.save(self.p/'distancia_m.npy',self.depth)
        (self.p/'resultado.json').write_text('{"distance_kind":"calibrated_stereo_m"}')
    def test_selection_export(self):
        m=load(self.p,self.p);info=inspect(m,1,0);self.assertEqual(info['pixels'],3);self.assertEqual(info['layer'],'foreground');self.assertAlmostEqual(info['depth_p10_median_p90'][1],2.1)
        overlay,crop=isolate(m,info);self.assertEqual(np.count_nonzero(np.asarray(crop)[...,3]),3)
        self.assertIsNone(inspect(m,2,0));self.assertIsNone(inspect(m,-1,0));self.assertEqual(inspect(m,0,1)['layer'],'background')
        export(m,info,self.p/'out');self.assertEqual(json.loads((self.p/'out'/'regiao.json').read_text()),info)
        with self.assertRaises(FileExistsError):export(m,info,self.p/'out')
    def test_invalid(self):
        self.labels[0,2]=1;self.write()
        with self.assertRaises(ValueError):load(self.p,self.p)
        self.labels[0,2]=0;self.labels[1,0]=1;self.write()
        with self.assertRaises(ValueError):load(self.p,self.p)
    def test_display(self):
        self.assertEqual(from_display(149,99,150,100,(2,3)),(2,1));self.assertIsNone(from_display(150,0,150,100,(2,3)))
    def test_relative(self):
        np.save(self.p/'profundidade_relativa.npy',self.depth/5)
        (self.p/'resultado.json').write_text('{"distance_kind":"relative_nearness_0_far_1_near"}')
        info=inspect(load(self.p,self.p),0,0);self.assertEqual(info['depth_kind'],'relative_nearness_0_far_1_near');self.assertAlmostEqual(info['depth_p10_median_p90'][1],.42)

if __name__=='__main__':unittest.main()
