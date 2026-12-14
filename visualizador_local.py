"""Native CPU point-cloud preview for OCROTA binary PLY files."""
import argparse
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
from PIL import Image, ImageDraw, ImageTk

VERTEX = np.dtype([('x','<f4'),('y','<f4'),('z','<f4'),('r','u1'),('g','u1'),('b','u1'),('layer','u1')])
PROPERTIES = ['property float x','property float y','property float z','property uchar red','property uchar green','property uchar blue','property uchar layer']


def load_ply(path):
    path = Path(path)
    if path.stat().st_size > 90*1024*1024:
        raise ValueError('PLY acima de 90 MiB.')
    with path.open('rb') as f:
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
        if not 1<=n<=2000000 or not 0<=faces<=4000000 or path.stat().st_size-f.tell()!=16*n+13*faces:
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
    return dict(xyz=(xyz[idx]-center)/radius,rgb=rgb[idx],layer=layer[idx],vertices=n,faces=faces)


def render(model,width,height,yaw=0.,pitch=0.,zoom=1.,layer='all',by_layer=False):
    width,height=max(1,int(width)),max(1,int(height))
    img=Image.new('RGB',(width,height),'#102034')
    if layer not in ('all','0','255') or not np.isfinite([yaw,pitch,zoom]).all() or zoom<=0: raise ValueError('Vista inválida.')
    sel=np.ones(len(model['xyz']),bool) if layer=='all' else model['layer']==int(layer)
    p=model['xyz'][sel]; rgb=model['rgb'][sel].copy(); tags=model['layer'][sel]
    if by_layer:
        rgb[tags==0]=[65,150,255];rgb[tags==255]=[45,240,140]
    x,y,z=p.T; a=np.cos(yaw)*x+np.sin(yaw)*z; b=-np.sin(yaw)*x+np.cos(yaw)*z
    c=np.cos(pitch)*y-np.sin(pitch)*b; depth=np.sin(pitch)*y+np.cos(pitch)*b
    scale=.44*min(width,height)*zoom
    u=np.rint(width/2+a*scale).astype(int);v=np.rint(height/2+c*scale).astype(int)
    draw=ImageDraw.Draw(img)
    for i in np.argsort(-depth,kind='stable'):
        if -1<=u[i]<width and -1<=v[i]<height:
            draw.rectangle((int(u[i]),int(v[i]),int(u[i])+1,int(v[i])+1),fill=tuple(map(int,rgb[i])))
    return img,int(sel.sum())


class Viewer:
    def __init__(self,root,path=None):
        self.root=root; self.model=None; self.yaw=self.pitch=0.;self.drag=None;self.pending=None
        root.title('OCROTA | Visualizador 3D local');root.geometry('940x680');root.minsize(550,350)
        bar=ttk.Frame(root,padding=10);bar.pack(fill='x')
        ttk.Button(bar,text='Abrir PLY',command=self.pick).pack(side='left')
        self.layer=tk.StringVar(value='all');self.colors=tk.BooleanVar();self.zoom=tk.DoubleVar(value=1.)
        for text,value in [('Todas','all'),('Figura','255'),('Fundo','0')]:ttk.Radiobutton(bar,text=text,value=value,variable=self.layer,command=self.schedule).pack(side='left',padx=3)
        ttk.Checkbutton(bar,text='Cores por camada',variable=self.colors,command=self.schedule).pack(side='left',padx=5)
        ttk.Scale(bar,from_=.5,to=4,variable=self.zoom,command=lambda _:self.schedule(),length=100).pack(side='left')
        ttk.Button(bar,text='Restaurar',command=self.reset).pack(side='left',padx=5)
        self.status=tk.StringVar(value='Abra uma nuvem ou malha OCROTA. Arraste para girar.');ttk.Label(root,textvariable=self.status,wraplength=850,padding=8).pack(fill='x')
        self.canvas=tk.Canvas(root,bg='#102034',highlightthickness=0);self.canvas.pack(fill='both',expand=True)
        self.canvas.bind('<Configure>',lambda _:self.schedule());self.canvas.bind('<ButtonPress-1>',self.press);self.canvas.bind('<B1-Motion>',self.move);self.canvas.bind('<ButtonRelease-1>',lambda _:setattr(self,'drag',None))
        if path:self.open(path)
    def pick(self):
        path=filedialog.askopenfilename(filetypes=[('OCROTA PLY','*.ply')]);
        if path:self.open(path)
    def open(self,path):
        try:self.model=load_ply(path)
        except (OSError,ValueError) as exc:messagebox.showerror('PLY',str(exc));return
        self.reset()
    def reset(self):
        self.yaw=self.pitch=0.;self.zoom.set(1.);self.schedule()
    def press(self,event):self.drag=(event.x,event.y)
    def move(self,event):
        if self.drag:
            self.yaw+=(event.x-self.drag[0])*.008;self.pitch+=(event.y-self.drag[1])*.008;self.drag=(event.x,event.y);self.schedule()
    def schedule(self):
        if self.pending is None:self.pending=self.root.after(40,self.draw)
    def draw(self):
        self.pending=None
        if self.model is None:return
        img,n=render(self.model,self.canvas.winfo_width(),self.canvas.winfo_height(),self.yaw,self.pitch,self.zoom.get(),self.layer.get(),self.colors.get())
        self.photo=ImageTk.PhotoImage(img);self.canvas.delete('all');self.canvas.create_image(0,0,anchor='nw',image=self.photo)
        self.status.set(f"{self.model['vertices']:,} vértices | {self.model['faces']:,} faces declaradas | {n:,} pontos exibidos (amostra CPU; sem renderizar faces)")


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('path',nargs='?');a=p.parse_args();root=tk.Tk();Viewer(root,a.path);root.mainloop()
