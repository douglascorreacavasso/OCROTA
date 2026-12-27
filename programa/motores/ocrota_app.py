"""Local desktop controller for the calibrated OCROTA pipeline."""
# Janela do Windows • infraestrutura Codex, 27/12/2026
def janela_desktop(root):
    import sys
    if sys.platform == 'win32':
        root.after(60, lambda: _integrar_topo(root))
    return root


def _integrar_topo(root):
    import ctypes
    from ctypes import wintypes
    import tkinter as tk
    from tkinter import ttk
    name = ''
    head = root.nametowidget(name) if name else root
    u=ctypes.WinDLL('user32',use_last_error=True);g=ctypes.WinDLL('gdi32')
    u.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];u.GetAncestor.restype=wintypes.HWND
    u.GetWindowLongW.argtypes=[wintypes.HWND,ctypes.c_int];u.GetWindowLongW.restype=ctypes.c_long
    u.SetWindowLongW.argtypes=[wintypes.HWND,ctypes.c_int,ctypes.c_long];u.SetWindowLongW.restype=ctypes.c_long
    u.SetWindowPos.argtypes=[wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT]
    u.IsZoomed.argtypes=[wintypes.HWND];u.GetWindowRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
    u.ShowWindow.argtypes=[wintypes.HWND,ctypes.c_int]
    u.SendMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    u.SetWindowRgn.argtypes=[wintypes.HWND,wintypes.HANDLE,wintypes.BOOL]
    g.CreateRoundRectRgn.argtypes=[ctypes.c_int]*6;g.CreateRoundRectRgn.restype=wintypes.HANDLE
    g.DeleteObject.argtypes=[wintypes.HANDLE]
    g.CreateRectRgn.argtypes=[ctypes.c_int]*4;g.CreateRectRgn.restype=wintypes.HANDLE
    g.CombineRgn.argtypes=[wintypes.HANDLE,wintypes.HANDLE,wintypes.HANDLE,ctypes.c_int]
    def hwnd():return u.GetAncestor(root.winfo_id(),2)
    last_region=[None]
    def region(event=None):
        if event is not None and event.widget!=root:return
        h=hwnd()
        if not h:return
        a=wintypes.RECT();u.GetWindowRect(h,ctypes.byref(a));w=a.right-a.left;z=a.bottom-a.top
        zoomed=bool(u.IsZoomed(h));key=(h,w,z,zoomed)
        if key==last_region[0] or min(w,z)<30:return
        last_region[0]=key
        if zoomed:u.SetWindowRgn(h,None,True)
        else:
            reg=g.CreateRoundRectRgn(0,0,w+1,z+1,28,28)
            bottom=g.CreateRectRgn(0,22,w+1,z+1);g.CombineRgn(reg,reg,bottom,2);g.DeleteObject(bottom)
            if not u.SetWindowRgn(h,reg,True):g.DeleteObject(reg)
    def frame(event=None):
        if event is not None and event.widget!=root:return
        h=hwnd()
        if not h:return
        s=u.GetWindowLongW(h,-16)
        desired=s&~(0x00C00000|0x00040000) # sem título e sem borda; grip Tk mantém redimensionamento
        if s!=desired:
            u.SetWindowLongW(h,-16,desired)
            u.SetWindowPos(h,None,0,0,0,0,0x37)
        region()
    def toggle():
        h=hwnd()
        if h:u.ShowWindow(h,9 if u.IsZoomed(h) else 3)
    def minimise():
        h=hwnd()
        if h:u.ShowWindow(h,6)
    def close():
        # original WM_DELETE_WINDOW custom protocol (investigation stop/return) preserved.
        protocol=root.protocol('WM_DELETE_WINDOW')
        if protocol:root.tk.eval(protocol)
        else:root.destroy()
    def drag(e):
        h=hwnd()
        if h:u.ReleaseCapture();u.SendMessageW(h,0xA1,2,0)
        return 'break'
    bg = head.cget('background') if 'background' in head.keys() else ttk.Style().lookup('TFrame','background') or '#eeeeee'
    fg = '#f4f5fa' if sum(root.winfo_rgb(bg)) < 100000 else '#1f2732'
    ctrl = tk.Frame(head, bg=bg)
    if name:
        ctrl.pack(side='right',before=head.pack_slaves()[0],padx=(3,9))
    else:
        ctrl.place(relx=1,x=-9,y=8,anchor='ne')
    handle = tk.Label(ctrl,text='⠿',bg=bg,fg=fg,cursor='fleur',font=('Segoe UI Symbol',12))
    handle.pack(side='left',padx=3)
    for label,action in [('−',minimise),('□',toggle),('×',close)]:
        tk.Button(ctrl,text=label,command=action,takefocus=True,width=2,relief='flat',bd=0,
                  bg=bg,fg=fg,activebackground='#b33139' if label=='×' else '#506079',
                  activeforeground='white',font=('Segoe UI Symbol',12)).pack(side='left',padx=1)
    handle.bind('<ButtonPress-1>',drag)
    if name:
        head.bind('<ButtonPress-1>',drag,add='+')
        head.bind('<Double-Button-1>',lambda e:toggle(),add='+')
    root.bind('<Map>',frame,add='+');root.bind('<Configure>',region,add='+')
    root.after_idle(frame)
    # Native Tk sizegrip maintains resize without the Windows rim.
    grip=ttk.Sizegrip(root);grip.place(relx=1,rely=1,anchor='se',x=-2,y=-2)
    root._frame_controls=ctrl
    root._frame_grip=grip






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
