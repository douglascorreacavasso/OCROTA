import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile
from PIL import Image
from alicevision_textura import bake
class TextureAdapterTest(unittest.TestCase):
    def test_command_contract_and_assets(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);exe=root/"aliceVision_texturing";exe.touch()
            scene=root/"dense.abc";scene.touch();mesh=root/"mesh.obj";mesh.touch();out=root/"result"
            def runner(cmd,**kwargs):
                self.assertIn("--fillHoles",cmd)
                self.assertEqual(cmd[cmd.index("--fillHoles")+1],"false")
                self.assertTrue(kwargs["check"])
                self.assertNotIn("shell",kwargs)
                (out/"texturedMesh.obj").write_text("v 0 0 0")
                (out/"texturedMesh.mtl").write_text("newmtl tex")
                Image.new("RGB",(512,512)).save(out/"texture.png")
            with patch("alicevision_textura.subprocess.run",side_effect=runner):
                r=bake(exe,scene,mesh,out,texture_side=512)
            self.assertEqual(r["status"],"texture_assets_created")
            self.assertEqual(len(r["assets"]),3)
            self.assertFalse(r["coverage_verified"])
            with self.assertRaises(ValueError):bake(exe,scene,mesh,out,texture_side=512)
    def test_missing_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);e=p/"aliceVision_texturing";e.touch();s=p/"dense.abc";s.touch();m=p/"mesh.obj";m.touch()
            with patch("alicevision_textura.subprocess.run"):
                with self.assertRaises(RuntimeError):bake(e,s,m,p/"out")
