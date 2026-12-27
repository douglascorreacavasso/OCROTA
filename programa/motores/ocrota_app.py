"""Local desktop controller for the calibrated OCROTA pipeline."""
# Janela do Windows • infraestrutura Codex, 27/12/2026
"""Moldura Windows para a janela principal. Mantém cliente, eventos e menu do sistema."""
def janela_desktop(app):
    import sys
    if sys.platform != "win32":
        return app
    if hasattr(app, "winfo_id"):
        def attach():
            import ctypes as c
            root = c.windll.user32.GetAncestor(app.winfo_id(), 2)
            if root:
                _moldura_windows(root, app)
        app.bind("<Map>", lambda e: attach() if e.widget is app else None, add="+")
        app.after(60, attach)
    elif hasattr(app.events, "before_show"):
        def attach():
            if hasattr(app.native, "Handle"):
                _moldura_windows(int(app.native.Handle.ToInt64()), app)
        app.events.before_show += attach
    return app


def _moldura_windows(hwnd, owner):
    import ctypes as c
    from ctypes import wintypes as w
    import logging
    if getattr(owner, "_desktop_frame_hwnd", None) == hwnd:
        return
    u, g, cc = (c.WinDLL(x) for x in ("user32", "gdi32", "comctl32"))
    ptr, num, uint, rect = c.c_void_p, c.c_ssize_t, c.c_size_t, w.RECT
    callback = c.WINFUNCTYPE(num, ptr, w.UINT, uint, num, uint, uint)
    def api(lib, name, out, *types):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = out, types
        return fn
    forward = api(cc, "DefSubclassProc", num, ptr, w.UINT, uint, num)
    install = api(cc, "SetWindowSubclass", w.BOOL, ptr, callback, uint, uint)
    remove = api(cc, "RemoveWindowSubclass", w.BOOL, ptr, callback, uint)
    region = api(u, "SetWindowRgn", c.c_int, ptr, ptr, w.BOOL)
    rounded = api(g, "CreateRoundRectRgn", ptr, *([c.c_int] * 6))
    box = api(g, "CreateRectRgn", ptr, *([c.c_int] * 4))
    union = api(g, "CombineRgn", c.c_int, ptr, ptr, ptr, c.c_int)
    delete = api(g, "DeleteObject", w.BOOL, ptr)
    zoom = api(u, "IsZoomed", w.BOOL, ptr)
    iconic = api(u, "IsIconic", w.BOOL, ptr)
    bounds = api(u, "GetWindowRect", w.BOOL, ptr, c.POINTER(rect))
    dc_for = api(u, "GetWindowDC", ptr, ptr)
    release = api(u, "ReleaseDC", c.c_int, ptr, ptr)
    paint = api(u, "FillRect", c.c_int, ptr, c.POINTER(rect), ptr)
    brush = api(g, "CreateSolidBrush", ptr, w.DWORD)
    font = api(g, "GetStockObject", ptr, c.c_int)
    select = api(g, "SelectObject", ptr, ptr, ptr)
    text = api(u, "DrawTextW", c.c_int, ptr, w.LPCWSTR, c.c_int, c.POINTER(rect), w.UINT)
    color = api(g, "SetTextColor", w.DWORD, ptr, w.DWORD)
    mode = api(g, "SetBkMode", c.c_int, ptr, c.c_int)
    title = api(u, "GetWindowTextW", c.c_int, ptr, w.LPWSTR, c.c_int)
    post = api(u, "PostMessageW", w.BOOL, ptr, w.UINT, uint, num)
    style = api(u, "GetWindowLongW", w.LONG, ptr, c.c_int)
    position = api(u, "SetWindowPos", w.BOOL, ptr, ptr, *([c.c_int] * 5))
    dpi = api(u, "GetDpiForWindow", w.UINT, ptr) if hasattr(u, "GetDpiForWindow") else lambda h: 96
    adjust = api(u, "AdjustWindowRectExForDpi", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD, w.UINT) if hasattr(u, "AdjustWindowRectExForDpi") else None
    classic = api(u, "AdjustWindowRectEx", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD)
    last = None

    def frame(h, msg, wp, lp, ident, data):
        nonlocal last
        try:
            if msg == 0x82:  # WM_NCDESTROY
                remove(h, proc, ident)
            elif msg in (0x83, 5, 0x85, 0x86, 0x84, 0xa1, 0xae, 0xaf):
                flags = style(h, -16)
                if flags & 0xc00000 != 0xc00000 or iconic(h) or u.GetMenu(w.HWND(h)):
                    return forward(h, msg, wp, lp)
                scale = (dpi(h) or 96) / 96
                full = bool(zoom(h))
                edge = round((8 if full else 3) * scale)
                bar, button, radius = round(27*scale), round(42*scale), round(14*scale)
                # Preserve native client margins. WinForms uses these to recover RestoreBounds.
                if not full:
                    margins = rect()
                    args = (c.byref(margins), flags, False, style(h, -20))
                    valid = adjust(*args, dpi(h) or 96) if adjust else classic(*args)
                    if valid and margins.right > 0 and -margins.top > margins.right:
                        edge = margins.right
                        bar = -margins.top - edge
                if msg == 0x83 and lp:  # WM_NCCALCSIZE
                    r = c.cast(lp, c.POINTER(rect)).contents
                    r.left += edge
                    r.right -= edge
                    r.top += edge + bar
                    r.bottom -= edge
                    return 0
                r = rect()
                bounds(h, c.byref(r))
                width, height = r.right-r.left, r.bottom-r.top
                if msg == 5 and width > 60 and height > 60:
                    key = (width, height, full, radius)
                    if last != key:
                        last = key
                        if full:
                            region(h, None, True)
                        else:
                            top = rounded(0, 0, width+1, height+1, radius*2, radius*2)
                            bottom = box(0, radius, width, height)
                            if top and bottom and union(top, top, bottom, 2) and region(h, top, True):
                                top = None  # Windows owns the region after success.
                            if top:
                                delete(top)
                            if bottom:
                                delete(bottom)
                elif msg in (0x85, 0x86, 0xae, 0xaf):
                    dc = dc_for(h)
                    if dc:
                        bg = brush(0x261a10)
                        old = select(dc, font(17))
                        try:
                            for band in ((0,0,width,edge+bar),(0,edge+bar,edge,height),
                                         (width-edge,edge+bar,width,height),(edge,height-edge,width-edge,height)):
                                paint(dc, c.byref(rect(*band)), bg)
                            mode(dc, 1)
                            color(dc, 0xefe5da)
                            caption = c.create_unicode_buffer(300)
                            title(h, caption, len(caption))
                            right = width-edge
                            text(dc, caption.value, -1, c.byref(rect(radius,edge,right-3*button,edge+bar)), 0x8824)
                            for i, label in enumerate(("×", "❐" if full else "□", "–")):
                                x = right-(i+1)*button
                                text(dc, label, -1, c.byref(rect(x,edge,x+button,edge+bar)), 0x25)
                        finally:
                            select(dc, old)
                            delete(bg)
                            release(h, dc)
                    return 1 if msg == 0x86 else 0
                elif msg == 0x84:  # WM_NCHITTEST
                    x, y = c.c_short(lp).value-r.left, c.c_short(lp >> 16).value-r.top
                    if not full and flags & 0x40000:
                        side = -1 if x < edge else 1 if x >= width-edge else 0
                        if y < edge:
                            return 13 if side < 0 else 14 if side > 0 else 12
                        if y >= height-edge:
                            return 16 if side < 0 else 17 if side > 0 else 15
                        if side:
                            return 10 if side < 0 else 11
                    if y < edge + bar:
                        slot = (width-edge-1-x) // button
                        if slot == 0:
                            return 20
                        if slot == 1 and flags & 0x10000:
                            return 9
                        if slot == 2 and flags & 0x20000:
                            return 8
                        return 2
                    return 1
                elif msg == 0xa1 and wp in (8,9,20):
                    post(h, 0x112, {8:0xf020, 9:0xf120 if full else 0xf030, 20:0xf060}[wp], 0)
                    return 0
        except Exception:
            logging.exception("Falha na moldura da janela")
        return forward(h, msg, wp, lp)

    proc = callback(frame)
    if install(hwnd, proc, 311, 0):
        owner._desktop_frame_ref = proc
        owner._desktop_frame_hwnd = hwnd
        position(hwnd, None, 0, 0, 0, 0, 0x37)



import json
import math
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from desktop_runtime import tool_command, child_options

FIELDS = ('left','right','out','fx','fy','cx','cy','baseline_m','offset_px','near_m')


def command(values, mode='auto', ocr=False, lang='por+eng', stereo_policy='off'):
    l,r,o = (Path(values[k]).expanduser().resolve() for k in FIELDS[:3])
    if not all(values[k].strip() for k in FIELDS[:3]) or not l.is_file() or not r.is_file() or l==r or o.exists():
        raise ValueError('Informe duas imagens distintas e uma pasta de saída nova.')
    nums = {k:float(values[k].replace(',','.')) for k in FIELDS[3:]}
    if not all(math.isfinite(v) for v in nums.values()) or min(nums[k] for k in ('fx','fy','baseline_m','near_m'))<=0:
        raise ValueError('Calibração inválida.')
    if mode not in ('auto','recovery') or (ocr and not lang.strip()):
        raise ValueError('Modo ou idioma inválido.')
    args=[*tool_command('pipeline3d'),str(l),str(r),'--out',str(o),'--mode',mode]
    for k,v in nums.items(): args.extend(['--'+k.replace('_','-'),str(v)])
    if stereo_policy not in ('off','check','correct'):raise ValueError('Política estéreo inválida.')
    if stereo_policy=='check':args.append('--strict-stereo')
    if stereo_policy=='correct':args.append('--align-stereo')
    if ocr: args.extend(['--ocr','--lang',lang.strip()])
    return args,o


class App:
    def __init__(self,root):
        self.root=root; self.proc=None; self.log=None; self.out=None
        root.title('OCROTA | Laboratório de visão 3D'); root.minsize(750,670)
        root.configure(bg='#0c1725'); style=ttk.Style(root);style.theme_use('clam')
        style.configure('TFrame',background='#0c1725');style.configure('TLabel',background='#0c1725',foreground='#e4f3ff');style.configure('TCheckbutton',background='#0c1725',foreground='#e4f3ff');style.configure('TButton',padding=7);style.configure('Title.TLabel',font=('TkDefaultFont',20,'bold'),foreground='#52ead0')
        panel=ttk.Frame(root,padding=20);panel.pack(fill='both',expand=True);panel.columnconfigure(1,weight=1)
        ttk.Label(panel,text='OCROTA · Visão 3D',style='Title.TLabel').grid(row=0,columnspan=3,sticky='w')
        ttk.Label(panel,text='Par estéreo retificado • calibração real • processamento local').grid(row=1,columnspan=3,sticky='w',pady=(4,14))
        names=('Imagem esquerda','Imagem direita','Nova pasta de saída','Focal X (px)','Focal Y (px)','Centro X (px)','Centro Y (px)','Baseline (m)','Offset (px)','Limite figura (m)')
        self.fields={};self.entries=[]
        for i,(k,name) in enumerate(zip(FIELDS,names),2):
            ttk.Label(panel,text=name).grid(row=i,column=0,sticky='w',pady=3)
            v=tk.StringVar(value={'offset_px':'0','near_m':'3'}.get(k,''));self.fields[k]=v
            e=ttk.Entry(panel,textvariable=v);e.grid(row=i,column=1,sticky='ew',padx=8);self.entries.append(e)
            if k in FIELDS[:3]:
                b=ttk.Button(panel,text='Escolher',command=lambda key=k:self.pick(key));b.grid(row=i,column=2);self.entries.append(b)
        self.mode=tk.StringVar(value='auto');self.ocr=tk.BooleanVar();self.lang=tk.StringVar(value='por+eng')
        ttk.Label(panel,text='Modo').grid(row=12,column=0,sticky='w');mode=ttk.Combobox(panel,textvariable=self.mode,values=('auto','recovery'),state='readonly');mode.grid(row=12,column=1,sticky='ew',padx=8);self.entries.append(mode)
        check=ttk.Checkbutton(panel,text='OCR espacial',variable=self.ocr);check.grid(row=13,column=0,sticky='w');self.entries.append(check)
        lang=ttk.Entry(panel,textvariable=self.lang);lang.grid(row=13,column=1,sticky='ew',padx=8);self.entries.append(lang)
        self.stereo_policy=tk.StringVar(value='off')
        ttk.Label(panel,text='Validação estéreo').grid(row=14,column=0,sticky='w')
        policy=ttk.Combobox(panel,textvariable=self.stereo_policy,values=('off','check','correct'),state='readonly')
        policy.grid(row=14,column=1,sticky='ew',padx=8);self.entries.append(policy)
        ttk.Label(panel,text='off: original • check: validar • correct: corrigir translação vertical').grid(row=15,columnspan=3,sticky='w',pady=3)
        self.start=ttk.Button(panel,text='Processar imagens',command=self.launch);self.start.grid(row=16,columnspan=3,sticky='ew',pady=12)
        self.status=tk.StringVar(value='Pronto. Informe a calibração do par de câmeras.');ttk.Label(panel,textvariable=self.status,wraplength=680).grid(row=17,columnspan=3,sticky='w')
        self.detail=tk.Text(panel,height=7,bg='#13283b',fg='#bde9ed',relief='flat',state='disabled');self.detail.grid(row=18,columnspan=3,sticky='nsew',pady=8);panel.rowconfigure(18,weight=1)
        tools=ttk.Frame(panel);tools.grid(row=19,columnspan=3,sticky='ew',pady=4)
        for column,(label,action) in enumerate((('Visualizador 3D local',self.open_viewer),('Superfícies 3D locais',self.open_surface),('Explorar regiões',self.open_regions))):
            tools.columnconfigure(column,weight=1)
            ttk.Button(tools,text=label,command=action).grid(row=0,column=column,sticky='ew',padx=3)
        root.protocol('WM_DELETE_WINDOW',self.close)
    def open_regions(self):
        if self.proc is not None:
            messagebox.showinfo('OCROTA','Aguarde o fim do processamento.');return
        chosen=filedialog.askdirectory(title='Pasta do resultado completo',initialdir=str(self.out) if self.out and self.out.is_dir() else str(Path.home()))
        if not chosen:return
        result=Path(chosen);depth=result/'profundidade';regions=result/'regioes'
        if (depth/'depois'/'resultado.json').is_file():depth=depth/'depois'
        if not (depth/'resultado.json').is_file() or not (regions/'regioes.npy').is_file():
            messagebox.showerror('OCROTA','Pasta sem resultado de profundidade e regiões.');return
        args=[*tool_command('explorar_regioes'),str(depth),str(regions)]
        try:subprocess.Popen(args,shell=False,**child_options())
        except OSError as exc:messagebox.showerror('OCROTA',str(exc))
    def open_surface(self):
        args=[*tool_command('superficies_local')]
        if self.proc is None and self.out:
            model=self.out/'malha'/'malha.ply'
            if model.is_file():args.append(str(model))
        try:subprocess.Popen(args,shell=False,**child_options())
        except OSError as exc:messagebox.showerror('OCROTA',str(exc))
    def open_viewer(self):
        args=[*tool_command('visualizador_local')]
        if self.proc is None and self.out:
            model=self.out/'malha'/'malha.ply'
            if model.is_file():args.append(str(model))
        try:subprocess.Popen(args,shell=False,**child_options())
        except OSError as exc:messagebox.showerror('OCROTA',str(exc))
    def pick(self,key):
        if key=='out':
            p=filedialog.askdirectory(title='Escolha a pasta mãe do novo resultado')
            if p: self.fields[key].set(str(Path(p)/'resultado-ocrota'))
        else:
            p=filedialog.askopenfilename(filetypes=[('Imagens','*.png *.jpg *.jpeg *.bmp *.tif *.tiff'),('Todos','*')])
            if p:self.fields[key].set(p)
    def show(self,text):
        self.detail.configure(state='normal');self.detail.delete('1.0','end');self.detail.insert('end',text);self.detail.configure(state='disabled')
    def launch(self):
        if self.proc is not None:return
        try:
            args,self.out=command({k:v.get() for k,v in self.fields.items()},self.mode.get(),self.ocr.get(),self.lang.get(),self.stereo_policy.get())
            import tempfile
            self.log=tempfile.TemporaryFile(mode='w+b')
            self.proc=subprocess.Popen(args,stdout=self.log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,shell=False,**child_options())
        except (ValueError,OSError) as exc:
            if self.log:self.log.close();self.log=None
            messagebox.showerror('OCROTA',str(exc));return
        for e in self.entries:e.state(['disabled'])
        self.start.state(['disabled']);self.status.set('Processando...');self.show('Aguardando manifesto.');self.poll()
    def poll(self):
        rc=self.proc.poll()
        manifest=self.out/'manifest.json'; data={}
        try:data=json.loads(manifest.read_text(encoding='utf-8'))
        except (OSError,ValueError):pass
        if data:
            lines=[f"{name}: {info['status']}" for name,info in data.get('stages',{}).items()]
            alignment=data.get('stereo_alignment')
            if alignment:
                lines.append('Alinhamento: '+alignment['status']+' | '+alignment['reason'])
                if data.get('effective_calibration'):
                    lines.append(f"Centro Y efetivo: {data['effective_calibration']['cy']:.3f} px")
            self.show('\n'.join(lines))
        if rc is None:self.root.after(300,self.poll);return
        self.log.seek(0,2);self.log.seek(max(0,self.log.tell()-6000));tail=self.log.read().decode('utf-8',errors='replace');self.log.close();self.log=None;self.proc=None
        ok=rc==0 and data.get('status')=='completed'
        self.status.set(('Concluído: ' if ok else 'Falha: ')+str(self.out));self.show(self.detail.get('1.0','end').strip()+'\n'+(str(self.out) if ok else tail))
        for e in self.entries:e.state(['!disabled'])
        self.start.state(['!disabled'])
    def close(self):
        if self.proc is not None:messagebox.showinfo('OCROTA','A execução está em andamento. Aguarde a conclusão.');return
        self.root.destroy()


if __name__=='__main__':
    root=janela_desktop(tk.Tk());App(root);root.mainloop()
