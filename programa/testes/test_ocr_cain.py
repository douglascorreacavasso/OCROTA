import hashlib,json,os,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image,ImageDraw,ImageFont
from ocr_cain import compare,request,profile_db
from contextlib import closing

ENTRY=Path(__file__).resolve().parents[1]/'motores'/'iniciar_ocrota.py'
class CainDocumentTests(unittest.TestCase):
    def test_native_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); source=p/'scan.png'; out=p/'result'; db=p/'cain.sqlite'; other=p/'other.sqlite'
            im=Image.new('L',(1400,260),255); d=ImageDraw.Draw(im)
            font=ImageFont.truetype('DejaVuSans.ttf',50) if os.name!='nt' else ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',50)
            d.text((40,45),'DOCUMENT TEST ALPHA',font=font,fill=20)
            d.text((40,130),'TOTAL ITEMS 123',font=font,fill=20)
            im.save(source); sha=hashlib.sha256(source.read_bytes()).hexdigest()
            cmd=[sys.executable,'-B',str(ENTRY),'--tool','ocr_cain']
            args=[str(source),'--out',str(out),'--db',str(db),'--lang','eng','--authorized-document']
            denied=subprocess.run(cmd+args[:-1],capture_output=True)
            self.assertNotEqual(denied.returncode,0);self.assertFalse(out.exists());self.assertFalse(db.exists())
            subprocess.run(cmd+args,check=True,capture_output=True)
            report=json.loads((out/'ocr-cain.json').read_text('utf-8'))
            self.assertEqual(report['route'],'base_no_evidence');self.assertFalse(report['auto_selected'])
            self.assertGreaterEqual(len(report['alternatives']),5)
            self.assertIn('DOCUMENT',' '.join(w['text'] for w in report['baseline']['words']))
            self.assertTrue(any('123' in ' '.join(w['text'] for w in c['words']) for c in report['alternatives']))
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),sha)
            chosen,second=report['alternatives'][:2]
            fb=['--db',str(db),'--feedback',chosen['receipt'],'--verdict','accept']
            subprocess.run(cmd+fb,check=True,capture_output=True)
            self.assertNotEqual(subprocess.run(cmd+fb,capture_output=True).returncode,0)
            subprocess.run(cmd+['--db',str(db),'--feedback',second['receipt'],'--verdict','reject'],check=True,capture_output=True)
            with closing(profile_db(db)) as dbase:
                graph=json.loads(dbase.execute('SELECT state FROM cain_graph').fetchone()[0])
                self.assertEqual(sum(a['acertos'] for a in graph['arestas']),2)
                self.assertEqual(sum(a['erros'] for a in graph['arestas']),2)
                self.assertEqual(graph['projeto'],'ocrota-cain-document')
                q=request(dbase)
            with closing(profile_db(other)) as dbase:
                self.assertIsNone(dbase.execute('SELECT state FROM cain_graph').fetchone())
                self.assertEqual(dbase.execute('SELECT COUNT(*) FROM receipts').fetchone()[0],0)
            with patch('ocr_cain.propose',side_effect=ValueError('test failure')):
                result=compare(source,p/'fallback',other,'eng')
                self.assertEqual(result['route'],'baseline_fallback')
                self.assertFalse(result['alternatives'])
            self.assertNotEqual(subprocess.run(cmd+args,capture_output=True).returncode,0)
if __name__=='__main__': unittest.main()
