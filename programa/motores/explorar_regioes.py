"""Local explorer of visible geometric regions from an OCROTA report."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image


def load(source, regions):
    source,regions=Path(source),Path(regions)
    kind=json.loads((source/'resultado.json').read_text(encoding='utf-8'))['distance_kind']
    if kind not in ('calibrated_stereo_m','relative_nearness_0_far_1_near'):
        raise ValueError('Tipo de profundidade inválido.')
    metric=kind=='calibrated_stereo_m'
    with Image.open(source/'antes.png') as im:rgb=np.array(im.convert('RGB'))
    with Image.open(source/'mascara.png') as im:mask=np.array(im.convert('L'))
    labels=np.load(regions/'regioes.npy',allow_pickle=False)
    z=np.load(source/('distancia_m.npy' if metric else 'profundidade_relativa.npy'),allow_pickle=False)
    if (labels.shape!=mask.shape or z.shape!=mask.shape or rgb.shape[:2]!=mask.shape or
        labels.dtype.kind not in 'iu' or np.any(labels<0) or not np.isin(mask,[0,127,255]).all()):
        raise ValueError('Mapas incompatíveis.')
    valid=np.isfinite(z)&((z>0) if metric else ((z>=0)&(z<=1)))
    if np.any((labels>0)&(~valid|(mask==127))):raise ValueError('Região contém pixels desconhecidos.')
    if np.intersect1d(labels[(labels>0)&(mask==0)],labels[(labels>0)&(mask==255)]).size:
        raise ValueError('Região cruza camadas.')
    return dict(rgb=rgb,mask=mask,labels=labels,depth=z,kind=kind)


def inspect(model,x,y):
    labels=model['labels'];h,w=labels.shape
    if not (0<=x<w and 0<=y<h):return None
    rid=int(labels[y,x])
    if rid==0:return None
    selected=labels==rid;ys,xs=np.where(selected);values=model['depth'][selected]
    return dict(id=rid,layer='foreground' if model['mask'][y,x]==255 else 'background',pixels=int(selected.sum()),
                box_xyxy_exclusive=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)],
                depth_kind=model['kind'],depth_p10_median_p90=np.percentile(values,[10,50,90]).tolist())


def isolate(model,info):
    chosen=model['labels']==info['id'];rgb=model['rgb']
    overlay=(rgb*.28).astype(np.uint8);overlay[chosen]=rgb[chosen]
    rgba=np.dstack([rgb,chosen.astype(np.uint8)*255]);x0,y0,x1,y1=info['box_xyxy_exclusive']
    return Image.fromarray(overlay),Image.fromarray(rgba[y0:y1,x0:x1])


def export(model,info,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    overlay,crop=isolate(model,info)
    overlay.save(out/'selecao.png');crop.save(out/'regiao.png')
    (out/'regiao.json').write_text(json.dumps(info,indent=2,allow_nan=False),encoding='utf-8')


def from_display(x,y,display_w,display_h,shape):
    h,w=shape
    if not (0<=x<display_w and 0<=y<display_h):return None
    return min(w-1,int(x*w/display_w)),min(h-1,int(y*h/display_h))


class Explorer:
    def __init__(self,root,model):
        import tkinter as tk
        from tkinter import ttk
        self.root=root;self.model=model;self.info=None
        root.title('OCROTA | Explorador de regiões');root.configure(bg='#102034')
        self.status=tk.StringVar(value='Clique em uma região geométrica visível.')
        ttk.Label(root,textvariable=self.status,wraplength=900,padding=10).pack(fill='x')
        bar=ttk.Frame(root,padding=8);bar.pack(fill='x')
        ttk.Button(bar,text='Mostrar todas',command=self.clear).pack(side='left')
        ttk.Button(bar,text='Exportar região',command=self.save).pack(side='left',padx=8)
        self.canvas=tk.Canvas(root,highlightthickness=0,bg='#102034');self.canvas.pack()
        self.canvas.bind('<Button-1>',self.click)
        self.clear()
    def draw(self,image):
        from PIL import ImageTk
        image.thumbnail((900,650),Image.Resampling.LANCZOS)
        self.size=image.size;self.photo=ImageTk.PhotoImage(image)
        self.canvas.configure(width=image.width,height=image.height);self.canvas.delete('all')
        self.canvas.create_image(0,0,anchor='nw',image=self.photo)
    def clear(self):
        self.info=None;self.draw(Image.fromarray(self.model['rgb']))
        self.status.set('Clique em uma região geométrica visível. Não é identificação semântica.')
    def click(self,event):
        xy=from_display(event.x,event.y,*self.size,self.model['labels'].shape)
        info=inspect(self.model,*xy) if xy else None
        if info is None:
            self.clear();self.status.set('Pixel sem região atribuída.');return
        self.info=info;self.draw(isolate(self.model,info)[0]);q=info['depth_p10_median_p90']
        unit='m' if info['depth_kind']=='calibrated_stereo_m' else 'proximidade relativa 0–1'
        self.status.set(f"Região {info['id']} | {info['layer']} | {info['pixels']} pixels | P10/mediana/P90: {q[0]:.3f} / {q[1]:.3f} / {q[2]:.3f} {unit}")
    def save(self):
        from tkinter import filedialog,messagebox
        if self.info is None:messagebox.showinfo('OCROTA','Selecione uma região.');return
        parent=filedialog.askdirectory(title='Pasta mãe do novo resultado')
        if not parent:return
        try:export(self.model,self.info,Path(parent)/f"regiao-{self.info['id']}")
        except (ValueError,OSError) as exc:messagebox.showerror('OCROTA',str(exc))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('regions');p.add_argument('--pixel',nargs=2,type=int);p.add_argument('--out');a=p.parse_args()
    model=load(a.source,a.regions)
    if a.pixel is not None:
        info=inspect(model,*a.pixel)
        if info is None:p.error('Pixel sem região atribuída.')
        if a.out:export(model,info,a.out)
        print(json.dumps(info,indent=2))
    else:
        if a.out:p.error('--out requer --pixel.')
        import tkinter as tk
        root=tk.Tk();Explorer(root,model);root.mainloop()
