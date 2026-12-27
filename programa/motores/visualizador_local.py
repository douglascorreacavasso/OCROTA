"""Native CPU point-cloud preview for OCROTA binary PLY files."""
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
    name = '.!frame'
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






import argparse
import hashlib
import io
from relatorio_medicoes import record, export
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
from PIL import Image, ImageDraw, ImageTk

VERTEX = np.dtype([('x','<f4'),('y','<f4'),('z','<f4'),('r','u1'),('g','u1'),('b','u1'),('layer','u1')])
PROPERTIES = ['property float x','property float y','property float z','property uchar red','property uchar green','property uchar blue','property uchar layer']


def load_ply(path):
    path = Path(path)
    with path.open('rb') as stream:
        blob=stream.read(90*1024*1024+1)
    if len(blob)>90*1024*1024: raise ValueError('PLY acima de 90 MiB.')
    with io.BytesIO(blob) as f:
        header = []
        while True:
            line = f.readline(4097)
            if not line or f.tell()>4096: raise ValueError('Cabeçalho PLY inválido.')
            s = line.decode('ascii').strip()
            if s == 'end_header': break
            if not s.startswith('comment '): header.append(s)
        if header[:2] != ['ply','format binary_little_endian 1.0'] or header[3:10] != PROPERTIES or not header[2].startswith('element vertex '):
            raise ValueError('Formato binário OCROTA necessário.')
        n = int(header[2].split()[-1]); faces = 0
        if len(header)==12 and header[10].startswith('element face ') and header[11]=='property list uchar int vertex_indices':
            faces=int(header[10].split()[-1])
        elif len(header)!=10: raise ValueError('Esquema PLY inválido.')
        if not 1<=n<=2000000 or not 0<=faces<=4000000 or len(blob)-f.tell()!=16*n+13*faces:
            raise ValueError('Tamanho PLY inválido.')
        v=np.frombuffer(f.read(16*n),dtype=VERTEX)
    xyz=np.column_stack([v[k] for k in ('x','y','z')]); rgb=np.column_stack([v[k] for k in ('r','g','b')]); layer=v['layer'].copy()
    if not np.isfinite(xyz).all() or np.any(xyz[:,2]<=0) or not np.isin(layer,[0,255]).all():
        raise ValueError('Coordenadas ou camadas inválidas.')
    # Uniform deterministic sample per layer; never modify the original model.
    indices=[]
    for label in (0,255):
        idx=np.flatnonzero(layer==label)
        if len(idx)>30000: idx=idx[np.linspace(0,len(idx)-1,30000,dtype=int)]
        indices.append(idx)
    idx=np.concatenate(indices)
    center=(xyz.min(0).astype(float)+xyz.max(0).astype(float))/2
    radius=max(float(np.linalg.norm(xyz.max(0).astype(float)-xyz.min(0).astype(float)))/2,1e-9)
    return dict(xyz=(xyz[idx]-center)/radius,rgb=rgb[idx],layer=layer[idx],vertices=n,faces=faces,metric_xyz=xyz[idx].astype(np.float64),vertex_ids=idx,model_name=path.name,model_sha256=hashlib.sha256(blob).hexdigest())


def project(model,width,height,yaw=0.,pitch=0.,zoom=1.,layer='all'):
    width,height=max(1,int(width)),max(1,int(height))
    if layer not in ('all','0','255') or not np.isfinite([yaw,pitch,zoom]).all() or zoom<=0: raise ValueError('Vista inválida.')
    sel=np.ones(len(model['xyz']),bool) if layer=='all' else model['layer']==int(layer)
    idx=np.flatnonzero(sel)
    x,y,z=model['xyz'][idx].T
    a=np.cos(yaw)*x+np.sin(yaw)*z; b=-np.sin(yaw)*x+np.cos(yaw)*z
    c=np.cos(pitch)*y-np.sin(pitch)*b; depth=np.sin(pitch)*y+np.cos(pitch)*b
    scale=.44*min(width,height)*zoom
    u=np.rint(width/2+a*scale).astype(int);v=np.rint(height/2+c*scale).astype(int)
    return idx,u,v,depth


def pick_vertex(model,width,height,x,y,yaw=0.,pitch=0.,zoom=1.,layer='all'):
    if not (0<=x<width and 0<=y<height): return None
    idx,u,v,depth=project(model,width,height,yaw,pitch,zoom,layer)
    hits=np.flatnonzero((u<=x)&(x<=u+1)&(v<=y)&(y<=v+1))
    if not len(hits): return None
    # Identical painter ordering: nearest depth, then last drawn in a tie.
    nearest=hits[depth[hits]==depth[hits].min()][-1]
    return int(idx[nearest])


def measure_vertices(model,indices):
    if not 1<=len(indices)<=2 or any(not isinstance(i,(int,np.integer)) or not 0<=i<len(model['xyz']) for i in indices):
        raise ValueError('Seleção inválida.')
    xyz=model['metric_xyz'][indices]
    return dict(points=[dict(vertex_id=int(model['vertex_ids'][i]),xyz_m=p.tolist(),layer=int(model['layer'][i]),radial_m=float(np.linalg.norm(p))) for i,p in zip(indices,xyz)],
                distance_m=float(np.linalg.norm(xyz[1]-xyz[0])) if len(indices)==2 else None)


def render(model,width,height,yaw=0.,pitch=0.,zoom=1.,layer='all',by_layer=False):
    width,height=max(1,int(width)),max(1,int(height))
    img=Image.new('RGB',(width,height),'#102034')
    idx,u,v,depth=project(model,width,height,yaw,pitch,zoom,layer)
    rgb=model['rgb'][idx].copy();tags=model['layer'][idx]
    if by_layer:
        rgb[tags==0]=[65,150,255];rgb[tags==255]=[45,240,140]
    draw=ImageDraw.Draw(img)
    for i in np.argsort(-depth,kind='stable'):
        if -1<=u[i]<width and -1<=v[i]<height:
            draw.rectangle((int(u[i]),int(v[i]),int(u[i])+1,int(v[i])+1),fill=tuple(map(int,rgb[i])))
    return img,len(idx)


class Viewer:
    def __init__(self,root,path=None):
        self.root=root; self.model=None; self.yaw=self.pitch=0.;self.drag=None;self.pending=None;self.selected=[];self.view=None;self.records=[]
        root.title('OCROTA | Visualizador 3D local');root.geometry('940x680');root.minsize(550,350)
        bar=ttk.Frame(root,padding=10);bar.pack(fill='x')
        ttk.Button(bar,text='Abrir PLY',command=self.pick).pack(side='left')
        self.layer=tk.StringVar(value='all');self.colors=tk.BooleanVar();self.zoom=tk.DoubleVar(value=1.)
        for text,value in [('Todas','all'),('Figura','255'),('Fundo','0')]:ttk.Radiobutton(bar,text=text,value=value,variable=self.layer,command=self.schedule).pack(side='left',padx=3)
        ttk.Checkbutton(bar,text='Cores por camada',variable=self.colors,command=self.schedule).pack(side='left',padx=5)
        ttk.Scale(bar,from_=.5,to=4,variable=self.zoom,command=lambda _:self.schedule(),length=100).pack(side='left')
        ttk.Button(bar,text='Restaurar',command=self.reset).pack(side='left',padx=5)
        self.status=tk.StringVar(value='Abra uma nuvem ou malha OCROTA. Arraste para girar.');ttk.Label(root,textvariable=self.status,wraplength=850,padding=8).pack(fill='x')
        tools=ttk.Frame(root,padding=6);tools.pack(fill='x')
        self.measure_mode=tk.BooleanVar()
        ttk.Checkbutton(tools,text='Medir pontos (clique esquerdo)',variable=self.measure_mode).pack(side='left')
        ttk.Button(tools,text='Limpar medição',command=self.clear_measure).pack(side='left',padx=8)
        ttk.Button(tools,text='Registrar A–B',command=self.register).pack(side='left',padx=5)
        ttk.Button(tools,text='Exportar histórico',command=self.export_history).pack(side='left',padx=5)
        self.record_count=tk.StringVar(value='0 registros');ttk.Label(tools,textvariable=self.record_count).pack(side='left',padx=5)
        self.measure_text=tk.StringVar(value='Selecione dois pontos visíveis. Medidas estimadas do PLY.')
        ttk.Label(root,textvariable=self.measure_text,wraplength=850,padding=6).pack(fill='x')
        self.canvas=tk.Canvas(root,bg='#102034',highlightthickness=0);self.canvas.pack(fill='both',expand=True)
        self.canvas.bind('<Configure>',lambda _:self.schedule());self.canvas.bind('<ButtonPress-1>',self.press);self.canvas.bind('<B1-Motion>',self.move);self.canvas.bind('<ButtonRelease-1>',lambda _:setattr(self,'drag',None))
        root.protocol('WM_DELETE_WINDOW',self.close)
        if path:self.open(path)
    def close(self):
        if self.records and not messagebox.askyesno('OCROTA','Fechar descarta o histórico da sessão. Continuar?'):return
        self.root.destroy()
    def pick(self):
        path=filedialog.askopenfilename(filetypes=[('OCROTA PLY','*.ply')]);
        if path:self.open(path)
    def open(self,path):
        if self.records and not messagebox.askyesno('OCROTA','Abrir outro modelo descarta o histórico da sessão. Continuar?'):return
        try:self.model=load_ply(path)
        except (OSError,ValueError) as exc:messagebox.showerror('PLY',str(exc));return
        self.records=[];self.record_count.set('0 registros');self.selected=[];self.view=None;self.update_measure();self.reset()
    def register(self):
        try:r=record(self.model,self.selected)
        except ValueError as exc:messagebox.showerror('Medição',str(exc));return
        self.records.append(r);self.record_count.set(f'{len(self.records)} registros')
    def export_history(self):
        if not self.records:messagebox.showinfo('OCROTA','Registre uma medição primeiro.');return
        path=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json'),('CSV','*.csv')],initialfile='medicoes-ocrota.json')
        if not path:return
        try:export(path,self.model,self.records)
        except (OSError,ValueError) as exc:messagebox.showerror('Exportação',str(exc));return
        messagebox.showinfo('OCROTA',f'Histórico exportado: {path}')
    def reset(self):
        self.yaw=self.pitch=0.;self.zoom.set(1.);self.schedule()
    def clear_measure(self):
        self.selected=[];self.update_measure();self.schedule()
    def update_measure(self):
        if not self.selected:
            self.measure_text.set('Selecione dois pontos visíveis. Medidas estimadas do PLY.');return
        info=measure_vertices(self.model,self.selected)
        parts=[f"{chr(65+i)}: Z {p['xyz_m'][2]:.3f} m | radial {p['radial_m']:.3f} m" for i,p in enumerate(info['points'])]
        if info['distance_m'] is not None:parts.append(f"A–B: {info['distance_m']:.3f} m")
        self.measure_text.set('  •  '.join(parts)+' (estimativa; pontos amostrados)')
    def press(self,event):
        if not self.measure_mode.get():self.drag=(event.x,event.y);return
        if self.model is None or self.view is None:return
        w,h,yaw,pitch,zoom,layer=self.view
        i=pick_vertex(self.model,w,h,event.x,event.y,yaw,pitch,zoom,layer)
        if i is None:
            self.measure_text.set('Nenhum ponto nesse pixel. Amplie a vista e tente novamente.');return
        if len(self.selected)==2:self.selected=[]
        self.selected.append(i);self.update_measure();self.schedule()
    def move(self,event):
        if self.drag:
            self.yaw+=(event.x-self.drag[0])*.008;self.pitch+=(event.y-self.drag[1])*.008;self.drag=(event.x,event.y);self.schedule()
    def schedule(self):
        if self.pending is None:self.pending=self.root.after(40,self.draw)
    def draw(self):
        self.pending=None
        if self.model is None:return
        self.view=(self.canvas.winfo_width(),self.canvas.winfo_height(),self.yaw,self.pitch,self.zoom.get(),self.layer.get())
        img,n=render(self.model,*self.view,self.colors.get())
        self.photo=ImageTk.PhotoImage(img);self.canvas.delete('all');self.canvas.create_image(0,0,anchor='nw',image=self.photo)
        if self.selected:
            idx,u,v,_=project(self.model,*self.view)
            lookup={int(i):j for j,i in enumerate(idx)}
            marks=[]
            for k,i in enumerate(self.selected):
                if i not in lookup:continue
                j=lookup[i];x,y=int(u[j]),int(v[j])
                if not (0<=x<self.view[0] and 0<=y<self.view[1]):continue
                marks.append((x,y));self.canvas.create_oval(x-5,y-5,x+5,y+5,outline='#ffcc55',width=2)
                self.canvas.create_text(x+10,y-10,text=chr(65+k),fill='#ffcc55',font=('TkDefaultFont',12,'bold'))
            if len(marks)==2:self.canvas.create_line(*marks[0],*marks[1],fill='#ffcc55',dash=(4,3),width=2)
        self.status.set(f"{self.model['vertices']:,} vértices | {self.model['faces']:,} faces declaradas | {n:,} pontos exibidos (amostra CPU; sem renderizar faces)")


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('path',nargs='?');a=p.parse_args();root=janela_desktop(tk.Tk());Viewer(root,a.path);root.mainloop()
