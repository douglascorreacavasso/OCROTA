"""Real scanned document OCR + deterministic layer rules; real stereo smoke test."""
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from PIL import Image
from skimage import data
from ocr_camadas import associate, run
from visao3d import stereo, metric_depth, save_report


class LayerTests(unittest.TestCase):
    def test_layers(self):
        mask = np.array([[255,255,0,0,127,127],[255,255,0,0,127,127]], np.uint8)
        words = [{'text': 'x', 'box': [x,0,x+2,2]} for x in (0,2,4,1)]
        meters = np.array([[2,4,8,10,np.nan,np.nan]]*2)
        results = associate(words, mask, meters)
        self.assertEqual([r['layer'] for r in results], ['foreground','background','unknown','unknown'])
        self.assertEqual([r['median_distance_m'] for r in results], [3.,9.,None,None])
        self.assertIsNone(associate(words,mask)[0]['median_distance_m'])
        with self.assertRaises(ValueError): associate(words, mask, min_fraction=.5)
        with self.assertRaises(ValueError): associate(words, np.ones_like(mask))
        with self.assertRaises(ValueError): associate([{'box':[-1,0,2,2]}],mask)
        with self.assertRaises(ValueError): associate(words,mask,np.ones((1,1)))

    def test_real_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp); im = Image.fromarray(data.page()).convert('RGB')
            im.save(p/'antes.png')
            Image.fromarray(np.full((im.height,im.width),255,np.uint8)).save(p/'mascara.png')
            (p/'resultado.json').write_text('{"distance_kind":"relative_nearness_0_far_1_near"}')
            # Deliberately stale metric data must not be read for a relative report.
            np.save(p/'distancia_m.npy', np.ones((1,1)))
            result = run(p,p/'out',lang='eng',psm=6)
            self.assertGreater(result['counts']['foreground'], 5)
            self.assertTrue(all(w['median_distance_m'] is None for w in result['words']))

    def test_real_stereo(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp); l,r,_ = data.stereo_motorcycle(); d = stereo(l,r)
            save_report(l,d,p,metric_depth(d,994.978,.193001,31.086),3.)
            result = run(p,p/'out',lang='eng')
            self.assertEqual(sum(result['counts'].values()),len(result['words']))
            self.assertTrue(all(w['median_distance_m'] is None for w in result['words'] if w['layer']=='unknown'))
            self.assertTrue((p/'out'/'ocr_comparativo.png').is_file())


if __name__ == '__main__': unittest.main()
