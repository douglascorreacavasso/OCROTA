"""Local orthographic surface preview with a CPU depth buffer; no browser."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image

VERTEX = np.dtype([('x','<f4'),('y','<f4'),('z','<f4'),('r','u1'),('g','u1'),('b','u1'),('layer','u1')])
FACE = np.dtype([('count','u1'),('indices','<i4',(3,))])
PROPS = ['property float x','property float y','property float z','property uchar red','property uchar green','property uchar blue','property uchar layer']


def load_mesh(path):
    with Path(path).open('rb') as f:
        header=[]
        while True:
            line=f.readline(4097)
            if not line or f.tell()>4096: raise ValueError('Cabeçalho inválido.')
            s=line.decode('ascii').strip()
            if s=='end_header': break
            if not s.startswith('comment '): header.append(s)
        if (len(header)!=12 or header[:2]!=['ply','format binary_little_endian 1.0'] or header[3:10]!=PROPS
                or not header[2].startswith('element vertex ') or not header[10].startswith('element face ')
                or header[11]!='property list uchar int vertex_indices'):
            raise ValueError('Abra uma malha PLY binária OCROTA com faces.')
        n,m=int(header[2].split()[-1]),int(header[10].split()[-1])
        if not 1<=n<=250000 or not 1<=m<=250000: raise ValueError('Limite: 250 mil vértices e faces.')
        payload=f.read(16*n+13*m+1)
        if len(payload)!=16*n+13*m: raise ValueError('Tamanho da malha inválido.')
    v=np.frombuffer(payload,dtype=VERTEX,count=n)
    faces=np.frombuffer(payload,dtype=FACE,count=m,offset=16*n)
    tri=faces['indices']; tags=v['layer']
    xyz=np.column_stack([v[k] for k in ('x','y','z')]).astype(float)
    if not np.isfinite(xyz).all() or (xyz[:,2]<=0).any() or not np.isin(tags,[0,255]).all(): raise ValueError('Vértices inválidos.')
    if (faces['count']!=3).any() or (tri<0).any() or (tri>=n).any(): raise ValueError('Índices inválidos.')
    if (np.diff(np.sort(tri,axis=1),axis=1)==0).any() or not (tags[tri]==tags[tri[:,:1]]).all(): raise ValueError('Faces degeneradas ou entre camadas.')
    center=(xyz.min(0)+xyz.max(0))/2
    radius=max(float(np.linalg.norm(np.ptp(xyz,axis=0)))/2,1e-9)
    return dict(xyz=(xyz-center)/radius,rgb=np.column_stack([v[k] for k in ('r','g','b')]),layer=tags,tri=tri)


def render(model,width=800,height=520,yaw=0.,pitch=0.,zoom=1.,layer='all',by_layer=False,style='flat'):
    if not 1<=width<=1024 or not 1<=height<=1024 or layer not in ('all','0','255') or not np.isfinite([yaw,pitch,zoom]).all() or not .25<=zoom<=4:
        raise ValueError('Vista inválida.')
    if style not in ('flat','smooth','relief'): raise ValueError('Estilo inválido.')
    x,y,z=model['xyz'].T
    a=np.cos(yaw)*x+np.sin(yaw)*z; b=-np.sin(yaw)*x+np.cos(yaw)*z
    c=np.cos(pitch)*y-np.sin(pitch)*b; d=np.sin(pitch)*y+np.cos(pitch)*b
    scale=.44*min(width,height)*zoom
    xy=np.column_stack([width/2+a*scale,height/2+c*scale])
    tri=model['tri']; tags=model['layer'][tri[:,0]]
    if layer!='all': tri=tri[tags==int(layer)]
    p=xy[tri]; depths=d[tri]
    vertex_colors=model['rgb'][tri].astype(np.float32)
    if by_layer:
        tags=model['layer'][tri[:,0]]; vertex_colors[tags==0]=[65,150,255];vertex_colors[tags==255]=[45,240,140]
    colors=np.rint(vertex_colors.mean(axis=1)).astype(np.uint8)
    lighting=np.ones(len(tri),np.float32)
    if style=='relief':
        camera=np.column_stack([a,c,d])[tri]
        normal=np.cross(camera[:,1]-camera[:,0],camera[:,2]-camera[:,0])
        norm=np.linalg.norm(normal,axis=1)
        normal=np.divide(normal,norm[:,None],out=np.zeros_like(normal),where=norm[:,None]>1e-12)
        light=np.array([-.4,-.5,-1.]);light/=np.linalg.norm(light)
        # Two-sided illustrative diffuse light, not a scene lighting estimate.
        lighting=(.35+.65*np.clip(np.abs(normal@light),0,1)).astype(np.float32)
    canvas=np.tile(np.array([16,32,52],np.uint8),(width*height,1))
    lo=np.maximum(np.floor(p.min(axis=1)).astype(int),0)
    hi=np.minimum(np.ceil(p.max(axis=1)).astype(int),[width-1,height-1])
    dims=np.maximum(hi-lo+1,0); area=dims[:,0]*dims[:,1]
    if area.sum()>25000000: raise ValueError('Vista muito complexa; reduza o zoom.')
    zbuf=np.full(width*height,np.inf); owner=np.full(width*height,-1,dtype=int)
    # Bounded batches of candidate pixels; exact barycentric depth at pixel centers.
    for first in range(0,len(tri),256):
        ids=np.arange(first,min(first+256,len(tri))); ids=ids[area[ids]>0]
        if not len(ids): continue
        # Further split batches when a few triangles cover a large part of the screen.
        cuts=np.searchsorted(np.cumsum(area[ids]),np.arange(200000,int(area[ids].sum()),200000),side='right')
        for group in np.split(ids,np.unique(cuts)):
            if not len(group):continue
            counts=area[group]; j=np.repeat(group,counts)
            offset=np.arange(len(j))-np.repeat(np.cumsum(counts)-counts,counts)
            u=lo[j,0]+offset%dims[j,0];v=lo[j,1]+offset//dims[j,0]
            q=p[j]; ex=q[:,1]-q[:,0];ey=q[:,2]-q[:,0]; rx=u+.5-q[:,0,0];ry=v+.5-q[:,0,1]
            det=ex[:,0]*ey[:,1]-ex[:,1]*ey[:,0]
            with np.errstate(divide='ignore',invalid='ignore'):
                w1=(rx*ey[:,1]-ry*ey[:,0])/det;w2=(ex[:,0]*ry-ex[:,1]*rx)/det
            w0=1-w1-w2; valid=(abs(det)>1e-10)&(w0>=-1e-9)&(w1>=-1e-9)&(w2>=-1e-9)
            j=j[valid]; pix=(v[valid]*width+u[valid]); dep=(w0[valid]*depths[j,0]+w1[valid]*depths[j,1]+w2[valid]*depths[j,2])
            if style!='flat':
                weights=np.column_stack([w0[valid],w1[valid],w2[valid]]).astype(np.float32)
            order=np.lexsort((j,dep,pix));pix=pix[order];dep=dep[order];j=j[order]
            unique=np.r_[True,pix[1:]!=pix[:-1]] if len(pix) else np.zeros(0,bool)
            pix,dep,j=pix[unique],dep[unique],j[unique]
            better=dep<zbuf[pix];pix=pix[better];zbuf[pix]=dep[better];winner=j[better];owner[pix]=winner
            if style!='flat':
                weights=weights[order][unique][better]
                rgb=np.einsum('ij,ijk->ik',weights,vertex_colors[winner])*lighting[winner,None]
                canvas[pix]=np.rint(np.clip(rgb,0,255)).astype(np.uint8)
    valid=owner>=0
    if style=='flat':canvas[valid]=colors[owner[valid]]
    return Image.fromarray(canvas.reshape(height,width,3)),dict(faces_considered=len(tri),visible_faces=int(np.unique(owner[valid]).size),covered_pixels=int(valid.sum()))


def main(path=None):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    from PIL import ImageTk
    root=tk.Tk();root.title('OCROTA | Superfícies locais');root.geometry('870x660')
    model=None; photo=None
    yaw=tk.DoubleVar(value=0);pitch=tk.DoubleVar(value=0);zoom=tk.DoubleVar(value=1);layer=tk.StringVar(value='all');colors=tk.BooleanVar();style=tk.StringVar(value='flat')
    status=tk.StringVar(value='Abra uma malha PLY com faces. Ajuste a vista e clique Renderizar.')
    bar=ttk.Frame(root,padding=8);bar.pack(fill='x');image=ttk.Label(root);image.pack(expand=True)
    ttk.Label(root,textvariable=status,wraplength=820,padding=8).pack(fill='x')
    def draw():
        nonlocal photo
        if model is None:return
        try:
            im,stats=render(model,yaw=np.deg2rad(yaw.get()),pitch=np.deg2rad(pitch.get()),zoom=zoom.get(),layer=layer.get(),by_layer=colors.get(),style=style.get())
            photo=ImageTk.PhotoImage(im);image.configure(image=photo)
            status.set(f"{stats['faces_considered']:,} faces consideradas • {stats['visible_faces']:,} visíveis • CPU / projeção ortográfica")
        except ValueError as exc:status.set(str(exc))
    def open_file(p=None):
        nonlocal model
        p=p or filedialog.askopenfilename(filetypes=[('Malha PLY','*.ply')])
        if not p:return
        try:model=load_mesh(p);draw()
        except (OSError,ValueError) as exc:messagebox.showerror('Malha',str(exc))
    ttk.Button(bar,text='Abrir malha',command=open_file).pack(side='left')
    for label,var,low,high in [('Giro',yaw,-180,180),('Inclinação',pitch,-90,90),('Zoom',zoom,.5,4)]:
        ttk.Label(bar,text=label).pack(side='left',padx=3);ttk.Scale(bar,variable=var,from_=low,to=high,length=80).pack(side='left')
    options=ttk.Frame(root,padding=5);options.pack(fill='x',before=image)
    for text,value in [('Todas','all'),('Figura','255'),('Fundo','0')]:ttk.Radiobutton(options,text=text,value=value,variable=layer).pack(side='left')
    ttk.Checkbutton(options,text='Cores por camada',variable=colors).pack(side='left',padx=8)
    ttk.Combobox(options,textvariable=style,values=('flat','smooth','relief'),state='readonly',width=10).pack(side='left',padx=5)
    ttk.Button(options,text='Renderizar',command=draw).pack(side='left',padx=8)
    if path:root.after(100,lambda:open_file(path))
    root.mainloop()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('path',nargs='?');main(p.parse_args().path)
