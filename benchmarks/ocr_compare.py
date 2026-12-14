"""Compare offline CPU OCR engines on the same 32 generated rasters. No text output."""
import json
from pathlib import Path
import time
import os
import sys
import math
from PIL import Image
import tesserocr
import numpy as np
from rapidocr_onnxruntime import RapidOCR
from difflib import SequenceMatcher


def trial(name,root):
    t=time.perf_counter()
    if name=="tesseract":
        api=tesserocr.PyTessBaseAPI(path=str(Path(os.environ["LOCALAPPDATA"])/"AIRLOCK-Tools-v1"),
                                   lang="eng",psm=tesserocr.PSM.AUTO)
    else:
        api=RapidOCR(intra_op_num_threads=2,inter_op_num_threads=1)
    init=round(1000*(time.perf_counter()-t),2)
    exact=0
    similarity=[]
    times=[]
    rows=json.loads((root/"cases.json").read_text())
    for i,row in enumerate(r for r in rows if r["group"]=="image"):
        path=root/row["file"]
        if path.resolve().parent!=root.resolve():
            raise ValueError
        with Image.open(path) as src:
            im=src.convert("RGB")
        expected=f"my password is LabFake_{i}!" if i<24 else "Monday morning schedule"
        start=time.perf_counter()
        if name=="tesseract":
            api.SetImage(im)
            result=api.GetUTF8Text().strip()
            api.Clear()
        else:
            lines,_=api(np.asarray(im)[:,:,::-1].copy())
            result=" ".join(line[1] for line in lines or []).strip()
        times.append(round((time.perf_counter()-start)*1000,3))
        exact+=result==expected
        similarity.append(SequenceMatcher(None,result,expected).ratio())
    times.sort()
    return dict(n=len(times),exact=exact,mean_similarity=round(sum(similarity)/len(times),4),init_ms=init,
                ms=[times[math.ceil(len(times)*q)-1] for q in (.5,.95,.99)])


if __name__=="__main__":
    print(json.dumps({name:trial(name,Path(sys.argv[1])) for name in ("tesseract","rapidocr")},indent=2))
