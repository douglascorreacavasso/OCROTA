"""Desktop entrypoint for OCROTA source and packaged application."""
import argparse
import runpy
import sys
from desktop_runtime import TOOLS


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv)
    parser=argparse.ArgumentParser(description='OCROTA desktop')
    parser.add_argument('--tool', choices=TOOLS)
    if argv[:1]==['--tool']:
        args=parser.parse_args(argv[:2])
        if len(argv)<2:parser.error('Informe a ferramenta.')
        old=sys.argv
        try:
            sys.argv=[args.tool, *argv[2:]]
            runpy.run_module(args.tool, run_name='__main__', alter_sys=True)
        finally:
            sys.argv=old
        return
    parser.parse_args(argv)
    import tkinter as tk
    from ocrota_app import App
    root=tk.Tk()
    App(root)
    root.mainloop()


if __name__=='__main__':
    main()
