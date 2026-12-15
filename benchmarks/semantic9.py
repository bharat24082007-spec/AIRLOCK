"""Offline, synthetic research only. Fixed, hash-pinned CPU graph, no model code."""
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter
import numpy as np
import psutil

WEIGHTS = "98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f"
TOKENIZER = "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8"


def pinned(path: Path, expected: str, size: int) -> bytes:
    if path.stat().st_size != size:
        raise ValueError("model size")
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError("model digest")
    return data


class Encoder:
    def __init__(self, folder: Path, train: list):
        start = perf_counter()
        sys.path.append(str(folder/"tok"))
        import onnxruntime as ort
        import tokenizers
        if (ort.__version__, tokenizers.__version__) != ("1.32.0","0.23.3"):
            raise RuntimeError("runtime version")
        self.tokenizer = tokenizers.Tokenizer.from_buffer(
            pinned(folder/"tokenizer.json",TOKENIZER,9081518))
        self.tokenizer.no_padding()
        self.tokenizer.no_truncation()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            pinned(folder/"model_quint8_avx2.onnx",WEIGHTS,118453870),
            sess_options=opts,providers=["CPUExecutionProvider"])
        ready = perf_counter()
        self.info = dict(init_ms=round(1000*(ready-start),2), graph=WEIGHTS, tokenizer=TOKENIZER)
        # Frozen mean-pooled embeddings, cosine nearest class centroid.
        proc = psutil.Process()
        before = sum(proc.cpu_times()[:2])
        matrix = np.stack([self.vector(t) for _,_,t,_ in train])
        labels = np.array([bool(g) for _,_,_,g in train])
        means = np.stack([matrix[labels==c].mean(axis=0) for c in (False,True)])
        self.centroids = means/np.linalg.norm(means,axis=1,keepdims=True)
        self.info.update(prototypes=sha256(self.centroids.tobytes()).hexdigest(),
                         train_wall_s=round(perf_counter()-ready,3),
                         train_cpu_s=round(sum(proc.cpu_times()[:2])-before,3),
                         peak_mib=round(proc.memory_info().peak_wset/2**20,2))

    def vector(self,text: str) -> np.ndarray:
        encoding = self.tokenizer.encode(text)
        if len(encoding.ids)>128 or any(not 0<=a<=b<=len(text) for a,b in encoding.offsets):
            raise ValueError("unsupported encoding")
        ids = np.asarray([encoding.ids],dtype=np.int64)
        arrays = dict(input_ids=ids,attention_mask=np.ones_like(ids),token_type_ids=np.zeros_like(ids))
        out = self.session.run(None,{i.name:arrays[i.name] for i in self.session.get_inputs()})[0]
        if out.shape != (1,ids.shape[1],384) or not np.isfinite(out).all():
            raise ValueError("encoder output")
        vec = out[0].mean(axis=0)
        return vec/np.linalg.norm(vec)

    def predict(self,text: str) -> bool:
        scores = self.centroids @ self.vector(text)
        return bool(scores[1]>scores[0])
