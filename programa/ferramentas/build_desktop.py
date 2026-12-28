"""Build the portable desktop distribution on the current OS."""
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
MOTORES=ROOT/'programa'/'motores'


def build():
    hidden=('pipeline3d','visualizador_local','superficies_local','explorar_regioes',
            'auto_fotometria','recuperacao3d','regioes3d','medidas3d','nuvem3d',
            'malha3d','ocr_espacial','ocr_camadas','ocr_cain','diagnostico_estereo','alinhamento_estereo')
    args=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--console',
          '--name','OCROTA','--exclude-module','torch','--exclude-module','transformers',
          '--exclude-module','skimage','--exclude-module','matplotlib']
    import os
    args.extend(['--add-data',str(MOTORES/'cain24')+os.pathsep+'cain24','--add-data',str(MOTORES/'ocr_cain_graph.cjs')+os.pathsep+'.'])
    for module in hidden:args.extend(['--hidden-import',module])
    subprocess.run([*args,'--paths',str(MOTORES),str(MOTORES/'iniciar_ocrota.py')],cwd=ROOT,check=True)


if __name__=='__main__':build()
