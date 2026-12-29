"""Bounded tiled OCR for small text, with exact source-space evidence."""
import math
from PIL import Image, ImageOps
from ocr_camadas import recognize
from ocr_multipasse import _iou

def _starts(length,tile,step):
    if length<=tile: return [0]
    return sorted(set(list(range(0,length-tile+1,step))+[length-tile]))

def run(image, *, lang="por+eng", tile=512, overlap=96, scale=3, max_tiles=64, recognizer=None):
    if not isinstance(image,Image.Image) or image.width*image.height>8_000_000:
        raise ValueError("PIL source within 8 MP required")
    if any(type(v) is not int for v in (tile,overlap,scale,max_tiles)) or not 64<=tile<=1024 or not 0<=overlap<tile//2 or not 2<=scale<=4 or not 1<=max_tiles<=128:
        raise ValueError("Invalid tile configuration")
    w,h=image.size
    xs,ys=_starts(w,tile,tile-overlap),_starts(h,tile,tile-overlap)
    if len(xs)*len(ys)>max_tiles: raise ValueError("Tile budget exceeded")
    source=image.convert("RGB"); read=recognizer or recognize
    groups=[];errors=[];completed=0
    for y in ys:
        for x in xs:
            u,v=min(w,x+tile),min(h,y+tile)
            crop=ImageOps.autocontrast(ImageOps.grayscale(source.crop((x,y,u,v))))
            enlarged=crop.resize((crop.width*scale,crop.height*scale),Image.Resampling.LANCZOS)
            tile_id=[x,y,u,v]
            try:
                rows=read(enlarged,lang=lang,psm=11)
                valid=[]
                for row in rows:
                    a,b,c,d=row["box"];score=float(row["confidence"]);text=row["text"]
                    if not (0<=a<c<=enlarged.width and 0<=b<d<=enlarged.height) or not math.isfinite(score) or not 0<=score<=100 or not isinstance(text,str) or not text.strip():
                        raise ValueError("Invalid tile OCR observation")
                    box=[x+math.floor(a/scale),y+math.floor(b/scale),x+math.ceil(c/scale),y+math.ceil(d/scale)]
                    edge=(x>0 and a<=scale) or (y>0 and b<=scale) or (u<w and c>=enlarged.width-scale) or (v<h and d>=enlarged.height-scale)
                    valid.append({"text":text,"box":box,"raw_confidence":score,"tile":tile_id,"possibly_clipped":bool(edge)})
            except Exception as exc:
                errors.append({"tile":tile_id,"type":type(exc).__name__,"message":str(exc)[:300]});continue
            completed+=1
            for row in valid:
                matches=[g for g in groups if _iou(g[0]["box"],row["box"])>=.6 and not any(r["tile"]==tile_id for r in g)]
                if len(matches)==1: matches[0].append(row)
                else: groups.append([row])
    regions=[]
    for g in groups:
        full=[r for r in g if not r["possibly_clipped"]]
        texts=sorted({r["text"] for r in full})
        status="candidate" if len(texts)==1 else ("conflict" if len(texts)>1 else "clipped_only")
        anchor=full[0] if full else g[0]
        regions.append({"box":anchor["box"],"text":texts[0] if status=="candidate" else None,"status":status,"observations":g,"requires_review":True})
    regions.sort(key=lambda r:(r["box"][1],r["box"][0]))
    return {"schema":"ocrota.microtext.v1","size_px":[w,h],"tile_count":len(xs)*len(ys),"completed_tiles":completed,
            "errors":errors,"regions":regions,"status":"complete" if not errors else ("partial" if completed else "failed"),"requires_review":True}
