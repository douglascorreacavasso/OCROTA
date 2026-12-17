import unittest
from documento_evidencias import reconstruct,render_html
def word(t,x,y):return {"text":t,"box":[x,y,x+40,y+10],"confidence":90}
def page(n,words):return {"page":n,"size_px":[200,100],"source_sha256":"a"*64,"words":words}
class DocumentTest(unittest.TestCase):
    def test_tables_and_provenance(self):
        for i in range(100):
            p=page(1,[word("Produto",10,10),word("Preço",110,10),word("A",10,35),word(str(i)+",90",110,35)])
            r=reconstruct([p,page(2,[])])
            self.assertEqual(r["page_count"],2)
            self.assertTrue(r["pages"][0]["table_candidate"])
            self.assertEqual(r["pages"][0]["rows"][1]["cells"][1]["text_candidate"],str(i)+",90")
            self.assertEqual(r["pages"][0]["rows"][1]["cells"][1]["box"],[110,35,150,45])
            self.assertEqual(len(r["pages"][0]["ocr_evidence_sha256"]),64)
            self.assertFalse(r["source_bytes_verified"])
            self.assertIn("Nenhum texto reconhecido",render_html(r))
    def test_escape(self):
        r=reconstruct([page(1,[word("<script>alert(1)</script>",10,10)])])
        out=render_html(r)
        self.assertNotIn("<script>",out)
        self.assertIn("&lt;script&gt;",out)
    def test_order_and_limits(self):
        with self.assertRaises(ValueError): reconstruct([page(2,[]),page(1,[])])
        with self.assertRaises(ValueError): reconstruct([page(1,[]),page(2,[])],max_pages=1)
        with self.assertRaises(ValueError): reconstruct([{**page(1,[]),"source_sha256":"unknown"}])
        self.assertTrue(reconstruct([])["requires_review"])
