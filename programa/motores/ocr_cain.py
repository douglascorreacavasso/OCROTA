"""OCROTA optional CAIN R24 for local, authorized document OCR only."""
import argparse, hashlib, json, os, re, sqlite3, subprocess, sys
from contextlib import closing
from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
from ocr_camadas import recognize

ENGINE = Path(__file__).resolve().parent / 'cain24'
FILTERS = {'identity': lambda im: im, 'autocontrast': ImageOps.autocontrast,
           'contrast': lambda im: ImageEnhance.Contrast(im).enhance(1.4),
           'sharp': lambda im: im.filter(ImageFilter.UnsharpMask(radius=1, percent=110, threshold=3))}
PSMS = {'psm6': 6, 'psm11': 11}
MAX_PIXELS = 8000000

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',',':')).encode()).hexdigest()

def profile_db(path):
    db = sqlite3.connect(path, timeout=5)
    db.execute('CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, plan TEXT NOT NULL, verdict INTEGER CHECK(verdict IN (0,1)))')
    db.execute('CREATE TABLE IF NOT EXISTS cain_graph (id INTEGER PRIMARY KEY CHECK(id=1), state TEXT NOT NULL)')
    return db

def request(db):
    # Host feedback changes search ordering, but never bypasses baseline/replay validation.
    votes = {}
    row=db.execute('SELECT state FROM cain_graph WHERE id=1').fetchone()
    if row:
        for edge in json.loads(row[0])['arestas']:
            act=edge['acao']
            votes[act]=edge['acertos']-edge['erros']
    filters = sorted(FILTERS, key=lambda x:(-votes.get(x,0),x))
    psm = sorted(PSMS, key=lambda x:(-votes.get(x,0),x))
    acts = []
    for i, name in enumerate(filters,1):
        acts.append(dict(id=name,role=name,requires=[[0,0,0]],delta=[],assign=[[0,i]]))
    for i, name in enumerate(psm,1):
        acts.append(dict(id=name,role=name,requires=[[0,1,len(filters)],[1,0,0]],delta=[],assign=[[1,i]]))
    return {'version':3,'goal':'plan','id':'document-ocr','context':{
          'domain':'ocrota-document','initial':[0,0],'limits':[len(filters),len(psm)],
          'target':[[0,1,len(filters)],[1,1,len(psm)]],'actions':acts,'horizon':2},
          'constraints':{'budget':240,'alternatives':8}}

def verify_vendor():
    manifest=json.loads((ENGINE/'MANIFEST.json').read_text('utf-8'))
    for name, sha in manifest.items():
        p=ENGINE/name
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=sha:
            raise ValueError('CAIN vendor integrity failed')

def propose(q):
    verify_vendor()
    # No input image, recognized text, or session data transferred to Node.
    result=subprocess.run(['node',str(ENGINE/'bridge-r24.cjs')],input=json.dumps({'action':'request','request':q,'memory':{}}),
        text=True,encoding='utf-8',capture_output=True,timeout=15,check=True)
    answer=json.loads(result.stdout)
    if not answer.get('ok'):
        raise ValueError('CAIN refused')
    r=answer['result']
    if r.get('version')!=3 or r.get('id')!=q['id'] or r.get('used',241)>240:
        raise ValueError('Invalid CAIN reply')
    paths=[]
    for a in r.get('alternatives',[]):
        p=a.get('path')
        if not isinstance(p,list) or len(p)!=2 or p[0] not in FILTERS or p[1] not in PSMS:
            raise ValueError('Unverified plan')
        if p not in paths:
            paths.append(p)
    return r, paths

def score(words):
    # Confidence is a diagnostic, not calibrated accuracy.
    return round(sum(w['confidence'] for w in words)/max(1,len(words)),3)

def evaluate(im,path,lang):
    transformed=FILTERS[path[0]](im)
    if transformed.size!=im.size:
        raise ValueError('Image geometry changed')
    words=recognize(transformed,lang=lang,psm=PSMS[path[1]])
    for w in words:
        x0,y0,x1,y1=w['box']
        if not(0<=x0<x1<=im.width and 0<=y0<y1<=im.height):
            raise ValueError('OCR box outside document')
    return {'path':path,'words':words,'mean_confidence':score(words)}

def compare(path,out,db_path,language='por+eng'):
    path,out,db_path=Path(path),Path(out),Path(db_path)
    if out.exists() or not path.is_file() or path.suffix.lower() not in ('.png','.jpg','.jpeg','.tif','.tiff','.bmp'):
        raise ValueError('Select authorized local document image and new output directory.')
    if not re.fullmatch('[a-z]{3}(?:\\+[a-z]{3}){0,2}',language):
        raise ValueError('Language invalid')
    with Image.open(path) as original:
        if original.width*original.height>MAX_PIXELS or getattr(original,'n_frames',1)!=1:
            raise ValueError('Single document, max 8MP.')
        im=original.convert('L')
    base=evaluate(im,['identity','psm11'],language)
    db_path.parent.mkdir(parents=True,exist_ok=True)
    with closing(profile_db(db_path)) as db, db:
        q=request(db)
        try:
            result,paths=propose(q)
            route=result.get('route','unknown')
            alternatives=[]
            for p in paths:
                if p==base['path']:continue
                candidate=evaluate(im,p,language)
                key=digest({'image':hashlib.sha256(path.read_bytes()).hexdigest(),'language':language,'path':p,'word_digest':digest(candidate['words'])})
                candidate['receipt']=key
                alternatives.append(candidate)
            for candidate in alternatives:
                db.execute('INSERT OR IGNORE INTO receipts(id,plan,verdict) VALUES (?,?,NULL)',(candidate['receipt'],json.dumps(candidate['path'])))
        except (ValueError,KeyError,OSError,subprocess.SubprocessError) as exc:
            route='baseline_fallback'; alternatives=[]
        report={'scope':'authorized static document OCR; manual review only','baseline':base,'alternatives':alternatives,'route':route,'engine':'CAIN R24 symbolic','auto_selected':False}
        out.mkdir()
        (out/'ocr-cain.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report

def feedback(db_path,receipt,verdict):
    if not re.fullmatch('[0-9a-f]{64}',receipt):
        raise ValueError('Unknown receipt')
    with closing(profile_db(db_path)) as db, db:
        c=db.execute('UPDATE receipts SET verdict=? WHERE id=? AND verdict IS NULL',(int(verdict),receipt))
        if c.rowcount!=1: raise ValueError('Unknown or already reviewed receipt')
        verify_vendor()
        # Rebuild the authentic CAIN graph from the authoritative, deduplicated feedback ledger.
        events=[{'id':i,'path':json.loads(p),'ok':bool(v)} for i,p,v in db.execute(
            'SELECT id,plan,verdict FROM receipts WHERE verdict IS NOT NULL ORDER BY id')]
        result=subprocess.run(['node',str(Path(__file__).with_name('ocr_cain_graph.cjs'))],
            input=json.dumps(events),encoding='utf-8',capture_output=True,check=True,timeout=15)
        graph=json.loads(result.stdout)
        if graph.get('projeto')!='ocrota-cain-document' or graph.get('formato')!='grafo-aprendizado':
            raise ValueError('Invalid graph response')
        db.execute('INSERT INTO cain_graph VALUES (1,?) ON CONFLICT(id) DO UPDATE SET state=excluded.state',(json.dumps(graph),))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',nargs='?'); p.add_argument('--out');p.add_argument('--lang',default='por+eng')
    p.add_argument('--db',default=str(Path(os.environ.get('LOCALAPPDATA',Path.home()))/'OCROTA'/'cain24-documents.sqlite'))
    p.add_argument('--feedback');p.add_argument('--verdict',choices=['accept','reject'])
    p.add_argument('--authorized-document',action='store_true')
    a=p.parse_args()
    if a.feedback:
        if not a.verdict:p.error('explicit verdict required')
        feedback(a.db,a.feedback,a.verdict=='accept');return
    if not a.authorized_document or not a.image or not a.out:p.error('explicit authorization, document and new output required')
    result=compare(a.image,a.out,a.db,a.lang)
    print(json.dumps({'route':result['route'],'alternatives':len(result['alternatives'])}))
if __name__=='__main__':main()
