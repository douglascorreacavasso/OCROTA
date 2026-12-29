import unittest
from ocr_estrutura import analyze
def word(t,x,y,w=30): return {"text":t,"box":[x,y,x+w,y+10],"confidence":90}
class StructureTest(unittest.TestCase):
    def test_table(self):
        for i in range(100):
            words=[word("Produto",10,10),word("Preço",100,10),word("A",10,35),word(str(i)+",90",100,35)]
            r=analyze(words,(200,100))
            self.assertTrue(r["table_candidate"])
            self.assertEqual(len(r["columns"]),2)
            self.assertEqual(r["rows"][1]["cells"][1]["text"],str(i)+",90")
            self.assertFalse(r["layout_verified"])
    def test_literal_hints(self):
        r=analyze([word("def f(x):",10,10,60),word("x=2+3",10,35,60)],(200,100))
        self.assertTrue(r["rows"][0]["code_hint"])
        self.assertTrue(r["rows"][1]["formula_hint"])
        self.assertFalse(r["code_executable"])
    def test_words_in_same_cell(self):
        r=analyze([word("R$",10,10,12),word("12,90",25,10,30)],(200,100))
        self.assertEqual(r["rows"][0]["cells"][0]["text"],"R$ 12,90")
        self.assertFalse(r["table_candidate"])
    def test_limits(self):
        with self.assertRaises(ValueError): analyze([word("A",-1,10)],(200,100))
        with self.assertRaises(ValueError): analyze([word("A",1,10),word("B",50,10)],(200,100),max_words=1)
        self.assertFalse(analyze([],(200,100))["table_candidate"])
