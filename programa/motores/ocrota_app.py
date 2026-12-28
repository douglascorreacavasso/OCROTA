"""Local desktop controller for the calibrated OCROTA pipeline."""
import json
import math
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox, simpledialog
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
        self.cain_button=ttk.Button(panel,text='OCR de documento (CAIN se necessario)',command=self.open_cain)
        self.cain_button.grid(row=20,columnspan=2,sticky='ew',pady=4)
        ttk.Button(panel,text='Revisar recibo CAIN',command=self.review_cain).grid(row=20,column=2,sticky='ew',pady=4)
        root.protocol('WM_DELETE_WINDOW',self.close)
    def review_cain(self):
        if self.proc is not None:return
        receipt=simpledialog.askstring('Revisar CAIN','Recibo de alternativa no relatorio OCR')
        if not receipt:return
        verdict=messagebox.askyesnocancel('Revisar CAIN','A alternativa esta correta e util? Sim aceita, nao rejeita.')
        if verdict is None:return
        try:
            args=[*tool_command('ocr_cain'),'--feedback',receipt.strip(),'--verdict','accept' if verdict else 'reject']
            result=subprocess.run(args,capture_output=True,timeout=25,shell=False,**child_options())
            if result.returncode:raise ValueError('Recibo desconhecido, ja revisado ou CAIN indisponivel.')
            self.status.set('Revisao registrada no grafo CAIN separado.')
        except (OSError,ValueError,subprocess.SubprocessError) as exc:
            messagebox.showerror('CAIN',str(exc))
    def open_cain(self):
        if self.proc is not None:
            messagebox.showinfo('OCROTA','Aguarde o fim do processamento.');return
        if not messagebox.askyesno('CAIN R24','Processar documento local autorizado? CAIN somente se o OCR normal nao atingir o objetivo. Original preservado.'):
            return
        chosen=filedialog.askopenfilename(title='Documento local autorizado',filetypes=[('Imagens','*.png *.jpg *.jpeg *.bmp *.tif *.tiff')])
        if not chosen:return
        parent=filedialog.askdirectory(title='Pasta para resultado novo')
        if not parent:return
        import uuid,tempfile
        out=Path(parent)/('ocr-cain-'+uuid.uuid4().hex[:8])
        try:
            self.log=tempfile.TemporaryFile(mode='w+b')
            args=[*tool_command('ocr_cain'),chosen,'--out',str(out),'--lang',self.lang.get(),'--authorized-document']
            self.proc=subprocess.Popen(args,stdout=self.log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,shell=False,**child_options())
        except OSError as exc:
            if self.log:self.log.close();self.log=None
            messagebox.showerror('OCROTA',str(exc));return
        self.out=out
        self.start.state(['disabled'])
        self.status.set('CAIN: comparando alternativas de OCR...')
        self.poll_cain()
    def poll_cain(self):
        if self.proc.poll() is None:self.root.after(300,self.poll_cain);return
        rc=self.proc.returncode
        self.log.seek(0);tail=self.log.read().decode('utf-8',errors='replace')
        self.log.close();self.log=None;self.proc=None
        self.start.state(['!disabled'])
        ok=rc==0 and (self.out/'ocr-cain.json').is_file()
        self.status.set(('Relatorio CAIN disponivel: ' if ok else 'Falha CAIN: ')+str(self.out))
        self.show(tail)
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
    root=tk.Tk();App(root);root.mainloop()
