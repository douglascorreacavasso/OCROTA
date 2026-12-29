import unittest
import tempfile
import numpy as np
from transcricao_local import LocalTranscriber,transcribe,combine,render_av_html
from documento_evidencias import reconstruct
class Backend:
    def __init__(self,rows):self.rows=rows
    def transcribe(self,a,language):return iter(self.rows)
class TranscriptTest(unittest.TestCase):
    def test_contract_and_literal(self):
        a=np.zeros(32000,np.float32)
        for i in range(100):
            s="R$ "+str(i)+",90"
            r=transcribe(a,Backend([{"start_s":0,"end_s":1,"text":s}]))
            self.assertEqual(r["schema"],"perception.transcript.v1")
            self.assertEqual(r["segments"][0]["text"],s)
            self.assertEqual(len(r["pcm_sha256"]),64)
            self.assertFalse(r["accuracy_verified"])
    def test_html(self):
        r=transcribe(np.zeros(16000,np.float32),Backend([{"start_s":0,"end_s":1,"text":"<script>alert(1)</script>"}]))
        out=render_av_html(combine(reconstruct([]),r))
        self.assertNotIn("<script>",out)
        self.assertIn("&lt;script&gt;",out)
    def test_limits_and_model(self):
        a=np.zeros(16000,np.float32)
        with self.assertRaises(ValueError):transcribe(a.astype(float),Backend([]))
        with self.assertRaises(ValueError):transcribe(a,Backend([{"start_s":0,"end_s":2,"text":"x"}]))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):LocalTranscriber(d)
        self.assertEqual(transcribe(a,Backend([]))["segments"],[])
