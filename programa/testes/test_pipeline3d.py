import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import numpy as np
from pipeline3d import run


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.l=self.root/'a.png';self.r=self.root/'b.png'
        self.l.write_bytes(b'left');self.r.write_bytes(b'right')
        self.out=self.root/'out'
        self.modules={name:SimpleNamespace(run=Mock()) for name in ('auto_fotometria','recuperacao3d','regioes3d','medidas3d','nuvem3d','malha3d')}
        self.modules['ocr_espacial']=SimpleNamespace(report=Mock())
        self.modules['visao3d']=SimpleNamespace(load_rgb=lambda p:np.zeros((40,128,3),np.uint8))
    def execute(self,**kwargs):
        with patch.dict(sys.modules,self.modules):
            return run(self.l,self.r,self.out,100,100,60,20,.2,**kwargs)
    def test_auto_and_manifest(self):
        result=self.execute(ocr=True,lang='eng')
        self.assertEqual(result['status'],'completed')
        self.assertEqual(list(result['stages']),['depth','regions','measurements','cloud','mesh','ocr'])
        self.assertEqual((self.out/'left.png').read_bytes(),b'left')
        self.assertEqual(json.loads((self.out/'manifest.json').read_text())['status'],'completed')
        self.modules['regioes3d'].run.assert_called_once_with(self.out/'profundidade',self.out/'regioes')
        self.modules['ocr_espacial'].report.assert_called_once()
        with self.assertRaises(FileExistsError): self.execute()
    def test_recovery_and_failure(self):
        self.modules['medidas3d'].run.side_effect=RuntimeError('measurement failed')
        with self.assertRaisesRegex(RuntimeError,'measurement failed'):self.execute(mode='recovery')
        manifest=json.loads((self.out/'manifest.json').read_text())
        self.assertEqual(manifest['status'],'failed')
        self.assertEqual(manifest['stages']['measurements']['status'],'failed')
        self.modules['regioes3d'].run.assert_called_once_with(self.out/'profundidade'/'depois',self.out/'regioes')
        self.modules['malha3d'].run.assert_not_called()
    def test_strict_stereo_rejects(self):
        self.modules['diagnostico_estereo']=SimpleNamespace(run=Mock(return_value={'status':'review','reasons':['vertical_misalignment']}))
        with self.assertRaisesRegex(ValueError,'vertical_misalignment'):self.execute(strict_stereo=True)
        manifest=json.loads((self.out/'manifest.json').read_text())
        self.assertEqual(manifest['status'],'failed')
        self.assertEqual(manifest['stages']['stereo_diagnostic']['status'],'failed')
        self.assertEqual(manifest['stereo_diagnostic']['status'],'review')
        self.modules['auto_fotometria'].run.assert_not_called()
    def test_strict_stereo_accepts(self):
        self.modules['diagnostico_estereo']=SimpleNamespace(run=Mock(return_value={'status':'compatible','reasons':[]}))
        result=self.execute(strict_stereo=True)
        self.assertEqual(result['status'],'completed')
        self.assertEqual(list(result['stages'])[0],'stereo_diagnostic')
        self.modules['auto_fotometria'].run.assert_called_once()
    def test_alignment_adjusts_intrinsics(self):
        def fake(l,r,out,disparities):
            out.mkdir();(out/'esquerda.png').write_bytes(b'aligned-left');(out/'direita.png').write_bytes(b'aligned-right')
            return dict(status='corrected',reason='integer_vertical_translation',crop_left_top_px=4,output_height=36)
        self.modules['alinhamento_estereo']=SimpleNamespace(run=Mock(side_effect=fake))
        self.modules['visao3d'].load_rgb=lambda path:np.zeros((36 if path.parent.name=='alinhamento' else 40,128,3),np.uint8)
        result=self.execute(align_stereo=True)
        self.assertEqual(result['calibration']['cy'],20)
        self.assertEqual(result['effective_calibration']['cy'],16)
        self.assertEqual(list(result['stages'])[0],'stereo_alignment')
        self.assertEqual(result['effective_inputs']['left']['path'],'alinhamento/esquerda.png')
        self.modules['auto_fotometria'].run.assert_called_once()
        self.assertEqual(self.modules['auto_fotometria'].run.call_args.args[0],self.out/'alinhamento'/'esquerda.png')
        self.modules['nuvem3d'].run.assert_called_once_with(self.out/'profundidade',self.out/'nuvem',100,100,60,16,2)
        self.assertEqual(self.l.read_bytes(),b'left')
    def test_alignment_rejects(self):
        self.modules['alinhamento_estereo']=SimpleNamespace(run=Mock(return_value=dict(status='review',reason='not_vertical_only')))
        with self.assertRaisesRegex(ValueError,'not_vertical_only'):self.execute(align_stereo=True)
        data=json.loads((self.out/'manifest.json').read_text())
        self.assertEqual(data['status'],'failed')
        self.assertEqual(data['stages']['stereo_alignment']['status'],'failed')
        self.modules['auto_fotometria'].run.assert_not_called()
    def test_contours_optional_stage(self):
        import cv2
        def fake(l,r,out,**kwargs):
            out.mkdir()
            mask=np.zeros((40,128),np.uint8)
            mask[5:15,10:20]=255
            mask[5:15,9]=127
            self.assertTrue(cv2.imwrite(str(out/'mascara.png'),mask))
        self.modules['auto_fotometria'].run.side_effect=fake
        result=self.execute(contours=True)
        self.assertEqual(result['stages']['visible_contours']['status'],'completed')
        report=json.loads((self.out/'contornos.json').read_text())
        self.assertEqual(report['regions'][0]['area_px'],100)
        self.assertTrue(report['regions'][0]['touches_unknown'])
    def test_contours_failure_is_explicit(self):
        with self.assertRaises(ValueError):self.execute(contours=True)
        report=json.loads((self.out/'manifest.json').read_text())
        self.assertEqual(report['stages']['visible_contours']['status'],'failed')
        self.modules['regioes3d'].run.assert_not_called()
    def test_structure_stage(self):
        from PIL import Image
        def fake(l,r,out,**kwargs):
            out.mkdir();a=np.full((40,128,3),160,np.uint8);a[:,64:]=75
            Image.fromarray(a).save(out/'antes.png')
            Image.fromarray(np.full(a.shape[:2],255,np.uint8)).save(out/'mascara.png')
            np.save(out/'distancia_m.npy',np.full(a.shape[:2],2.,np.float32))
        self.modules['auto_fotometria'].run.side_effect=fake
        r=self.execute(structure=True)
        self.assertEqual(r['stages']['structure']['status'],'completed')
        report=json.loads((self.out/'estrutura'/'mesh_evidence.json').read_text())
        self.assertEqual(report['surface']['kind'],'planar_candidate')
        self.assertFalse(report['geometry_observations'])
        self.assertTrue(report['appearance_observations'])
    def test_duplicate_input(self):
        self.r.write_bytes(self.l.read_bytes())
        with self.assertRaisesRegex(ValueError,'Identical'):self.execute()
        self.assertFalse(self.out.exists())


if __name__=='__main__':unittest.main()
