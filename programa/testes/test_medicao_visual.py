import unittest
import numpy as np
from visualizador_local import project,pick_vertex,measure_vertices

class MeasurementTests(unittest.TestCase):
    def setUp(self):
        self.model=dict(xyz=np.array([[0.,0.,-.2],[0.,0.,.2],[.5,0.,0.]]),metric_xyz=np.array([[0.,0.,2.],[0.,0.,4.],[3.,0.,2.]]),vertex_ids=np.array([10,20,30]),layer=np.array([255,0,255]))
    def test_front_and_layer(self):
        self.assertEqual(pick_vertex(self.model,100,100,50,50),0)
        self.assertEqual(pick_vertex(self.model,100,100,50,50,layer='0'),1)
        self.assertIsNone(pick_vertex(self.model,100,100,1,1))
        self.assertIsNone(pick_vertex(self.model,100,100,-1,50))
    def test_rotation_zoom_and_tie(self):
        idx,u,v,_=project(self.model,100,100,yaw=.5,zoom=2)
        self.assertEqual(pick_vertex(self.model,100,100,int(u[2]),int(v[2]),yaw=.5,zoom=2),2)
        self.model['xyz'][1]=self.model['xyz'][0]
        self.assertEqual(pick_vertex(self.model,100,100,50,50),1)
    def test_metric(self):
        m=measure_vertices(self.model,[0,2]);self.assertEqual(m['distance_m'],3.)
        self.assertEqual(m['points'][0]['vertex_id'],10)
        self.assertAlmostEqual(m['points'][1]['radial_m'],np.sqrt(13))
        self.assertIsNone(measure_vertices(self.model,[0])['distance_m'])
        with self.assertRaises(ValueError):measure_vertices(self.model,[-1])

if __name__=='__main__':unittest.main()
