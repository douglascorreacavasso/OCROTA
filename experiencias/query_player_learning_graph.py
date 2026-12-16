"""Read and query the versioned external development graph. No model updates."""
import argparse
import json
from pathlib import Path

def load_graph(path):
    g=json.loads(Path(path).read_text(encoding='utf-8'))
    if g.get('schema')!='development.learning.graph/1' or g.get('neural_weights_updated') is not False:
        raise ValueError('Invalid graph contract')
    ids=[n['id'] for n in g['nodes']]
    if len(ids)!=len(set(ids)) or not set(g['focus']).issubset(ids):
        raise ValueError('Invalid node IDs')
    edges=[(e['source'],e['target'],e['relation']) for e in g['edges']]
    if len(edges)!=len(set(edges)) or any(a not in ids or b not in ids or a==b for a,b,_ in edges):
        raise ValueError('Invalid relations')
    return g

def related(g, node_id):
    nodes={n['id']:n for n in g['nodes']}
    if node_id not in nodes: raise ValueError('Unknown node')
    return [{'relation':e['relation'],'node':nodes[e['target'] if e['source']==node_id else e['source']]} for e in g['edges'] if node_id in (e['source'],e['target'])]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--node'); p.add_argument('--graph',default=str(Path(__file__).with_name('player_learning_graph.json')))
    a=p.parse_args();g=load_graph(a.graph)
    print(json.dumps(related(g,a.node) if a.node else g,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
