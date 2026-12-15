import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from desktop_runtime import tool_command, child_options, TOOLS
from iniciar_ocrota import main


class DesktopRuntimeTests(unittest.TestCase):
    def test_source_commands(self):
        for name in TOOLS:
            cmd=tool_command(name)
            self.assertEqual(cmd[0],sys.executable)
            self.assertEqual(Path(cmd[1]).name,name+'.py')
            self.assertTrue(Path(cmd[1]).is_file())
        with self.assertRaises(ValueError):tool_command('other')
    def test_frozen_commands(self):
        with patch.object(sys,'frozen',True,create=True):
            for name in TOOLS:self.assertEqual(tool_command(name),[sys.executable,'--tool',name])
    def test_dispatch_and_restore(self):
        old=sys.argv
        def invoke(name,**kwargs):
            self.assertEqual(name,'pipeline3d')
            self.assertEqual(sys.argv,['pipeline3d','left space.png','--out','new'])
        with patch('iniciar_ocrota.runpy.run_module',side_effect=invoke) as run:
            main(['--tool','pipeline3d','left space.png','--out','new'])
            run.assert_called_once()
        self.assertIs(sys.argv,old)
    def test_invalid_dispatch(self):
        with self.assertRaises(SystemExit):main(['--tool','unlisted'])
    def test_windows_child_flags(self):
        with patch.object(sys,'platform','linux'):
            self.assertEqual(child_options(),{})

if __name__=='__main__':unittest.main()
