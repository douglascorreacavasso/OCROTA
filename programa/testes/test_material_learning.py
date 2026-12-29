import unittest
import numpy as np
import cv2
from material_learning import features,fit,predict,MATERIALS

def crop(i,seed):
    rng=np.random.default_rng(seed)
    # Distinct artificial texture families, not verified physical material samples.
    a=np.zeros((64,64,3),np.uint8)
    a[:]=[(220,220,220),(35,90,175),(120,120,120),(170,50,30)][i]
    if i==1:
        for x in range(2,64,7):cv2.line(a,(x,0),(x,63),(15,35,80),2)
    if i==2:
        for y in range(0,64,8):cv2.line(a,(0,y),(63,y),(240,240,240),3)
    if i==3:
        for y in range(8,64,16):
            for x in range(8,64,16):cv2.circle(a,(x,y),4,(30,180,180),-1)
    return np.clip(a.astype(int)+rng.integers(-6,7,a.shape),0,255).astype(np.uint8)

class MaterialTests(unittest.TestCase):
    def test_group_holdout(self):
        x=[];y=[];g=[]
        for group in range(5):
            for i in range(4):
                for j in range(3):
                    x.append(features(crop(i,group*100+i*10+j)));y.append(i);g.append(str(group))
        m=fit(x,y,g,["4"])
        self.assertEqual(m["materials"],list(MATERIALS))
        self.assertEqual(m["report"]["validation_examples"],12)
        self.assertGreaterEqual(m["report"]["accuracy"],.9)
        self.assertFalse(m["report"]["deployment_approved"])
        for i in range(4):
            r=predict(crop(i,900+i),m,.5)
            self.assertEqual(r["material_candidate"],MATERIALS[i])
            self.assertFalse(r["composition_verified"])
        self.assertEqual(predict(crop(0,900),m,1)["material_candidate"],"unknown")
    def test_invalid(self):
        with self.assertRaises(ValueError):features(np.zeros((4,4,3),np.uint8))

if __name__=="__main__":unittest.main()
