"""Use the same local tool entrypoints in source and frozen builds."""
import subprocess
import sys
from pathlib import Path

TOOLS = ('pipeline3d', 'visualizador_local', 'superficies_local', 'explorar_regioes', 'ocr_cain')


def tool_command(name):
    if name not in TOOLS:
        raise ValueError('Ferramenta desconhecida.')
    if getattr(sys, 'frozen', False):
        return [sys.executable, '--tool', name]
    return [sys.executable, str(Path(__file__).with_name(name + '.py'))]


def child_options():
    if sys.platform == 'win32' and getattr(sys, 'frozen', False):
        return {'creationflags': subprocess.CREATE_NO_WINDOW}
    return {}
