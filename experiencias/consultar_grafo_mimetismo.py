"""Portable, read-only experience graph. Separate from local neural models and GEP."""
import argparse,json
from pathlib import Path

def load(path):
    g=json.loads(Path(path).read_text(encoding='utf-8'))
    if g.get('schema')!='mimicry-experience-graph/1':raise ValueError('Schema')
    ids=[n['id'] for n in g['nodes']]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate node')
    if any(e['from'] not in ids or e['to'] not in ids for e in g['edges']):raise ValueError('Dangling edge')
    return g

def query(g,tag):
    selected=[n for n in g['nodes'] if tag in n.get('tags',[])]
    ids={n['id'] for n in selected}
    evidence={e['from'] for e in g['edges'] if e['to'] in ids}
    return {'lessons':selected,'evidence':[n for n in g['nodes'] if n['id'] in evidence],'neural_training':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('graph',type=Path);p.add_argument('--tag',required=True);a=p.parse_args()
    print(json.dumps(query(load(a.graph),a.tag),ensure_ascii=False,indent=2))
