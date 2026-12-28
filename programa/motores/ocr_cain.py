"""OCROTA optional CAIN R24 for local, authorized document OCR only."""
import argparse, hashlib, json, os, re, sqlite3, subprocess, sys
from contextlib import closing
from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
from ocr_camadas import recognize

ENGINE = Path(__file__).resolve().parent / 'cain24'
FILTERS = {'identity': lambda im: im, 'autocontrast': ImageOps.autocontrast,
           'contrast': lambda im: ImageEnhance.Contrast(im).enhance(1.4),
           'median': lambda im: im.filter(ImageFilter.MedianFilter(3)),
           'sharp': lambda im: im.filter(ImageFilter.UnsharpMask(radius=1, percent=110, threshold=3))}
PSMS = {'psm6': 6, 'psm11': 11}
MAX_PIXELS = 8000000

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',',':')).encode()).hexdigest()

def profile_db(path):
    db = sqlite3.connect(path, timeout=5)
    db.execute('CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, plan TEXT NOT NULL, verdict INTEGER CHECK(verdict IN (0,1)))')
    db.execute('CREATE TABLE IF NOT EXISTS cain_graph (id INTEGER PRIMARY KEY CHECK(id=1), state TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS validated_strategies (id TEXT PRIMARY KEY, validation TEXT NOT NULL)')
    return db

def request(db,combine=False):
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
    if combine:
        filters=[x for x in filters if x!='identity']
        for i,name in enumerate(filters,1):
            acts.append(dict(id=name,role=name,requires=[[0,0,0]],delta=[],assign=[[0,i]]))
            for j,other in enumerate(filters,1):
                if i!=j:
                    acts.append(dict(id='then-'+name+'-'+other,role='then-'+other,
                        requires=[[0,i,i],[1,0,0]],delta=[],assign=[[1,j]]))
        for i,name in enumerate(psm,1):
            acts.append(dict(id=name,role=name,requires=[[1,1,len(filters)],[2,0,0]],delta=[],assign=[[2,i]]))
        initial=[0,0,0];limits=[len(filters),len(filters),len(psm)]
        target=[[0,1,len(filters)],[1,1,len(filters)],[2,1,len(psm)]];horizon=3
    else:
        for i,name in enumerate(filters,1):
            acts.append(dict(id=name,role=name,requires=[[0,0,0]],delta=[],assign=[[0,i]]))
        for i,name in enumerate(psm,1):
            acts.append(dict(id=name,role=name,requires=[[0,1,len(filters)],[1,0,0]],delta=[],assign=[[1,i]]))
        initial=[0,0];limits=[len(filters),len(psm)]
        target=[[0,1,len(filters)],[1,1,len(psm)]];horizon=2
    return {'version':3,'goal':'plan','id':'document-ocr-combine' if combine else 'document-ocr','context':{
          'domain':'ocrota-document','initial':initial,'limits':limits,
          'target':target,'actions':acts,'horizon':horizon},'constraints':{'budget':240,'alternatives':8}}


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
        if not isinstance(p,list) or len(p)!=q['context']['horizon'] or p[0] not in FILTERS or p[-1] not in PSMS:
            raise ValueError('Unverified plan')
        if len(p)==3:
            prefix='then-'+p[0]+'-'
            second=p[1][len(prefix):] if p[1].startswith(prefix) else ''
            if second not in FILTERS or second in (p[0],'identity') or p[0]=='identity':
                raise ValueError('Unverified combination')
            p=[p[0],second,p[-1]]
        if p not in paths:
            paths.append(p)
    return r, paths

def score(words):
    # Confidence is a diagnostic, not calibrated accuracy.
    return round(sum(w['confidence'] for w in words)/max(1,len(words)),3)

def evaluate(im,path,lang):
    transformed=im
    for name in path[:-1]:
        transformed=FILTERS[name](transformed)
    if transformed.size!=im.size:
        raise ValueError('Image geometry changed')
    words=recognize(transformed,lang=lang,psm=PSMS[path[-1]])
    for w in words:
        x0,y0,x1,y1=w['box']
        if not(0<=x0<x1<=im.width and 0<=y0<y1<=im.height):
            raise ValueError('OCR box outside document')
    return {'path':path,'words':words,'mean_confidence':score(words)}

def normalized(text):
    return ' '.join(text.casefold().split())

def meets(result,expected,min_confidence,min_words):
    if expected is not None:
        return normalized(' '.join(w['text'] for w in result['words']))==normalized(expected)
    return len(result['words'])>=min_words and result['mean_confidence']>=min_confidence

def compare(path,out,db_path,language='por+eng',expected=None,min_confidence=85,min_words=1,explore=False):
    path,out,db_path=Path(path),Path(out),Path(db_path)
    if out.exists() or not path.is_file() or path.suffix.lower() not in ('.png','.jpg','.jpeg','.tif','.tiff','.bmp'):
        raise ValueError('Select authorized local document image and new output directory.')
    if not re.fullmatch('[a-z]{3}(?:\\+[a-z]{3}){0,2}',language):
        raise ValueError('Language invalid')
    with Image.open(path) as original:
        if original.width*original.height>MAX_PIXELS or getattr(original,'n_frames',1)!=1:
            raise ValueError('Single document, max 8MP.')
        im=original.convert('L')
    if not (0<=min_confidence<=100 and 1<=min_words<=10000) or (expected is not None and not normalized(expected)):
        raise ValueError('Invalid objective')
    base=evaluate(im,['identity','psm11'],language)
    eligible=lambda candidate:meets(candidate,expected,min_confidence,min_words)
    base['goal_met']=eligible(base)
    route='baseline_goal_met'; alternatives=[]; phases=[]
    if explore or not base['goal_met']:
        db_path.parent.mkdir(parents=True,exist_ok=True)
        with closing(profile_db(db_path)) as db, db:
            try:
                for combination in (False,True):
                    if combination and any(c['goal_met'] for c in alternatives) and not explore:break
                    result,paths=propose(request(db,combination))
                    phases.append({'kind':'combination' if combination else 'simple','route':result.get('route'),'used':result.get('used'),'paths':len(paths)})
                    route=result.get('route','unknown')
                    for plan in paths:
                        if plan==base['path']:continue
                        candidate=evaluate(im,plan,language)
                        key=digest({'image':hashlib.sha256(path.read_bytes()).hexdigest(),'language':language,'path':plan,'word_digest':digest(candidate['words'])})
                        candidate['receipt']=key
                        candidate['goal_met']=eligible(candidate)
                        alternatives.append(candidate)
                for candidate in alternatives:
                    db.execute('INSERT OR IGNORE INTO receipts(id,plan,verdict) VALUES (?,?,NULL)',(candidate['receipt'],json.dumps(candidate['path'])))
                    if expected is not None and not base['goal_met'] and candidate['goal_met']:
                        db.execute('INSERT OR IGNORE INTO validated_strategies VALUES (?,?)',(candidate['receipt'],'exact_reference_baseline_failed'))
                if expected is not None and not base['goal_met'] and any(x['goal_met'] for x in alternatives):
                    rebuild_graph(db)
            except (ValueError,KeyError,OSError,subprocess.SubprocessError):
                route='baseline_fallback';alternatives=[]
    report={'scope':'authorized static document OCR; manual review only','baseline':base,'alternatives':alternatives,'route':route,'engine':'CAIN R24 symbolic','auto_selected':False,
        'objective':'reference_exact' if expected is not None else 'diagnostic_threshold_not_accuracy',
        'goal_met_candidate':any(x['goal_met'] for x in alternatives),'phases':phases}
    out.mkdir()
    (out/'ocr-cain.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report


def feedback(db_path,receipt,verdict):
    if not re.fullmatch('[0-9a-f]{64}',receipt):
        raise ValueError('Unknown receipt')
    with closing(profile_db(db_path)) as db, db:
        c=db.execute('UPDATE receipts SET verdict=? WHERE id=? AND verdict IS NULL',(int(verdict),receipt))
        if c.rowcount!=1: raise ValueError('Unknown or already reviewed receipt')
        rebuild_graph(db)

def rebuild_graph(db):
    verify_vendor()
    # Explicit human review supersedes objective reference evidence. No duplicate events.
    events=[{'id':i,'path':json.loads(p),'ok':bool(v)} for i,p,v in db.execute(
        'SELECT r.id,r.plan,COALESCE(r.verdict,1) FROM receipts r LEFT JOIN validated_strategies v ON r.id=v.id WHERE r.verdict IS NOT NULL OR v.id IS NOT NULL ORDER BY r.id')]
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
    p.add_argument('--explore',action='store_true',help='explicit review even if baseline succeeds')
    p.add_argument('--expected',help='optional exact authorized reference text')
    p.add_argument('--min-confidence',type=float,default=85);p.add_argument('--min-words',type=int,default=1)
    a=p.parse_args()
    if a.feedback:
        if not a.verdict:p.error('explicit verdict required')
        feedback(a.db,a.feedback,a.verdict=='accept');return
    if not a.authorized_document or not a.image or not a.out:p.error('explicit authorization, document and new output required')
    result=compare(a.image,a.out,a.db,a.lang,a.expected,a.min_confidence,a.min_words,a.explore)
    print(json.dumps({'route':result['route'],'alternatives':len(result['alternatives'])}))
if __name__=='__main__':main()
