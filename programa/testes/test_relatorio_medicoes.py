import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from visualizador_local import load_ply, VERTEX, PROPERTIES
from relatorio_medicoes import record, export

class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.path=self.root/'=model.ply';v=np.zeros(2,dtype=VERTEX);v['x']=[0,3];v['z']=2;v['layer']=255
        header='\n'.join(['ply','format binary_little_endian 1.0','element vertex 2',*PROPERTIES,'end_header',''])
        self.path.write_bytes(header.encode()+v.tobytes());self.model=load_ply(self.path)
    def test_json_history(self):
        records=[record(self.model,[0,1]),record(self.model,[1,0])]
        path=export(self.root/'history.json',self.model,records);data=json.loads(path.read_text())
        self.assertEqual(data['model_sha256'],hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(len(data['measurements']),2);self.assertEqual(data['measurements'][0]['distance_m'],3.)
        with self.assertRaises(FileExistsError):export(path,self.model,records)
    def test_csv(self):
        path=export(self.root/'history.csv',self.model,[record(self.model,[0,1])])
        with path.open(encoding='utf-8-sig',newline='') as f:row=next(csv.DictReader(f))
        self.assertEqual(row['distance_m'],'3.0');self.assertEqual(row['model_name'],"'=model.ply")
    def test_invalid(self):
        with self.assertRaises(ValueError):record(self.model,[0])
        with self.assertRaises(ValueError):export(self.root/'x.json',self.model,[])
        with self.assertRaises(ValueError):export(self.root/'x.ply',self.model,[record(self.model,[0,1])])

if __name__=='__main__':unittest.main()
