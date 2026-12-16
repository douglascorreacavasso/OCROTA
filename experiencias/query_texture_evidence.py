"""Query retrospective development evidence without changing learned weights."""
import argparse,json
from pathlib import Path
def load(path):
    e=json.loads(Path(path).read_text(encoding='utf8'))
    if e['schema']!='player.texture.experience/1':raise ValueError('Schema')
    for table in e['tables'].values():
        if any(len(r)!=len(table['columns']) for r in table['rows']):raise ValueError('Shape')
    return e
def query(e,table,term=''):
    t=e['tables'][table]
    return [dict(zip(t['columns'],r)) for r in t['rows'] if not term or any(str(v).casefold()==term.casefold() for v in r[:2])]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--table',choices=['r1_ota','r2','r3','r4','r5'],required=True);p.add_argument('--term',default='');p.add_argument('--file',default=str(Path(__file__).with_name('player_texture_evidence_r1_r51.json')));a=p.parse_args()
    print(json.dumps(query(load(a.file),a.table,a.term),ensure_ascii=False,indent=2))
