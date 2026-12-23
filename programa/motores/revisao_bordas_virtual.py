"""Read only explicitly declared authored synthetic PNG matrices."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image
from .contour_v13 import review_evidence
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("image");p.add_argument("--synthetic",action="store_true");p.add_argument("--backend",choices=["native","motriz_heat","motriz_chromatic"],default="native");p.add_argument("--out",required=True);a=p.parse_args()
    if not a.synthetic:p.error("explicit --synthetic required")
    rgb=np.asarray(Image.open(a.image).convert("RGB"))
    review=review_evidence(rgb,synthetic=True,backend=a.backend)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    for name in ["edge","heat"]:
        v=review.pop(name,None)
        if v is not None: Image.fromarray(np.rint(v*255).astype(np.uint8)).save(out/(name+".png"))
    (out/"result.json").write_text(json.dumps(review,indent=2),encoding="utf8")
if __name__=="__main__":main()
