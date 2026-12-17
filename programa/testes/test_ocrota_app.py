import tempfile
import unittest
from pathlib import Path
from ocrota_app import command

class CommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        p=Path(self.tmp.name);l=p/'left space.png';r=p/'right.png';l.touch();r.touch()
        self.v=dict(left=str(l),right=str(r),out=str(p/'new'),fx='100',fy='100',cx='20',cy='20',baseline_m='0,2',offset_px='0',near_m='3')
    def test_command(self):
        args,out=command(self.v,'recovery',True,'eng')
        self.assertIn(str(Path(self.v['left']).resolve()),args);self.assertIn(str(Path(self.v['right']).resolve()),args);self.assertEqual(out,Path(self.v['out']).resolve());self.assertIn('0.2',args);self.assertIn('--ocr',args);self.assertIn('recovery',args);self.assertFalse(out.exists())
    def test_paths_with_unicode_and_spaces(self):
        p=Path(self.tmp.name)
        l=p/'imagem esquerda ação.png';r=p/'imagem direita visão.png';l.touch();r.touch()
        args,out=command(dict(self.v,left=str(l),right=str(r),out=str(p/'resultado 3D')))
        self.assertIn(str(l.resolve()),args);self.assertIn(str(r.resolve()),args)
        self.assertEqual(out,(p/'resultado 3D').resolve())
        self.assertIn(str(out),args)
    def test_output_and_input(self):
        Path(self.v['out']).mkdir()
        with self.assertRaises(ValueError):command(self.v)
        with self.assertRaises(ValueError):command(dict(self.v,out='',right=self.v['left']))
    def test_stereo_policy(self):
        for policy,flag in [('check','--strict-stereo'),('correct','--align-stereo')]:
            args,_=command(self.v,stereo_policy=policy)
            self.assertIn(flag,args)
        args,_=command(self.v)
        self.assertNotIn('--strict-stereo',args);self.assertNotIn('--align-stereo',args)
        with self.assertRaises(ValueError):command(self.v,stereo_policy='bad')
    def test_contours_toggle(self):
        args,_=command(self.v,contours=True,stereo_policy='correct',ocr=True)
        self.assertIn('--contours',args)
        self.assertIn('--align-stereo',args)
        self.assertIn('--ocr',args)
        args,_=command(self.v)
        self.assertNotIn('--contours',args)
    def test_calibration(self):
        for k,v in [('fx','nan'),('baseline_m','0'),('near_m','-1')]:
            with self.assertRaises(ValueError):command(dict(self.v,**{k:v}))
        with self.assertRaises(ValueError):command(self.v,'invalid')

if __name__=='__main__':unittest.main()
