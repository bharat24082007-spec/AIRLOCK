"""Synthetic-only research. No product import of this module or learned state."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import re
import sys
import time
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/"engine"), str(HERE)]
import score8
from aegis import kind
from model import SECRET
from pipeline import Pipeline

# Whole scenario families. Keep Indic and transliterated paired themes together.
HELD = {"support", "context", "indic-context", "roman-mixed", "python", "indirection",
        "json", "conditions", "notes", "public", "templates", "territory"}
TOKEN = re.compile(r"""[^\s=,:;'"()\[\]{}<>“”‘’]+""")
TIME = time.perf_counter


def quantiles(samples: list) -> list:
    return [round(sorted(samples)[math.ceil(q*len(samples))-1], 4) for q in (.50,.95,.99)]


def tokens(text: str) -> list:
    out = []
    for m in TOKEN.finditer(text):
        value = m[0].rstrip(".।?")
        if value:
            out.append((m.start(), m.start()+len(value)))
    return out


def plausible(value: str) -> bool:
    return len(value) >= 4 and any(c.isdigit() for c in value)


def structure(text: str) -> set:
    """Bounded token stream for literal arguments and assignments. Never execute input."""
    out = set()
    items = list(re.finditer(r"""'[^'\n]{1,256}'|"[^"\n]{1,256}"|[\w.-]+|[=:(,)]""", text))
    for i, item in enumerate(items[:-2]):
        label = re.sub("(?i)^(set|store|save)_?", "", item[0].strip("'\""))
        if kind(label) not in SECRET and label.casefold() != "otp":
            continue
        if items[i+1][0] not in {"=", ":", "("}:
            continue
        j = i+2
        if items[i+1][0] == "(" and i+4 < len(items) and items[i+3][0] == ",":
            j += 2
        if items[j][0] == "(" and j+1 < len(items):
            j += 1
        v = items[j]
        if v[0][0] in "'\"" and len(v[0]) > 2:
            out.add((v.start()+1, v.end()-1))
    return out


def features(text: str, spans: list) -> tuple:
    words = [unicodedata.normalize("NFKC", text[a:b]).casefold() for a,b in spans]
    words = ["#" if plausible(w) else w for w in words]
    context = ["bias"] + ["word="+w for w in words]
    for w in words:
        context.extend("tri="+w[i:i+3] for i in range(len(w)-2))
    vectors = []
    for i,(a,b) in enumerate(spans):
        value = text[a:b]
        shape = "".join(dict.fromkeys("D" if c.isdigit() else "U" if c.isupper()
                                      else "a" if c.isalpha() else "_" for c in value))
        vec = ["bias", "shape="+shape, "symbol="+str(plausible(value)),
               "width="+str(min(6, len(value)//3)), "prev="+text[max(0,a-1):a],
               "next="+text[b:b+1]]
        for j in range(max(0,i-3), min(len(words),i+4)):
            vec.append(str(j-i)+"="+words[j])
        vectors.append(vec)
    return sorted(set(context)), vectors


def fit(samples: list) -> dict:
    """Averaged binary perceptron, fixed schedule. No probability interpretation."""
    weights, totals, last = Counter(), Counter(), Counter()
    rng = random.Random(909)
    step = 0
    for _ in range(8):
        rng.shuffle(samples)
        for x,y in samples:
            step += 1
            if (sum(weights[f] for f in x)>0) != y:
                for f in x:
                    totals[f] += weights[f]*(step-last[f])
                    last[f] = step
                    weights[f] += 1 if y else -1
    return {f:totals[f]+(step+1-last[f])*v for f,v in weights.items()}


def positive(weights: dict, x: list) -> bool:
    return sum(weights.get(f,0) for f in x)>0


def split() -> tuple:
    rows, excluded = score8.partition()
    assert not excluded
    valid = [r for r in rows if r[1]["group"] in HELD]
    seen = [score8.shape(t,g) for _,_,t,g in valid]
    def close(sig: frozenset) -> bool:
        return any(9*len(sig & s) >= 4*(len(sig)+len(s)) for s in seen)
    remove = {m["group"] for _,m,t,g in rows if m["group"] not in HELD and close(score8.shape(t,g))}
    values = {t[a:b].casefold() for _,_,t,g in valid for a,b in g}
    remove.update(m["group"] for _,m,t,g in rows if m["group"] not in HELD
                  and any(t[a:b].casefold() in values for a,b in g))
    train = [r for r in rows if r[1]["group"] not in HELD | remove]
    return train, valid, sorted(remove)


def train_model(train: list) -> tuple:
    docs, labels = [], []
    for _,_,text,gold in train:
        spans = tokens(text)
        doc, vectors = features(text, spans)
        docs.append((doc,bool(gold)))
        for (a,b),x in zip(spans,vectors):
            labels.append((x,any(s<=a and b<=e for s,e in gold)))
    return fit(docs), fit(labels)


def compare(model_path: Path | None) -> dict:
    import psutil
    train, valid, excluded = split()
    start = TIME()
    doc, token = train_model(train)
    weights = json.dumps([doc,token],sort_keys=True).encode()
    report = dict(training=len(train), validation=len(valid), excluded=excluded,
                  weights=sha256(weights).hexdigest(), bytes=len(weights), fit_ms=round((TIME()-start)*1000,2))
    if model_path:
        from semantic9 import Encoder
        encoder = Encoder(model_path,train)
        report["encoder"] = encoder.info
    proc = psutil.Process()
    report["learner_peak_mib"] = round(proc.memory_info().peak_wset/2**20,2)
    counts, timings = defaultdict(Counter), defaultdict(list)
    service = Pipeline()
    try:
        for _,_,text,gold in valid:
            start = TIME()
            result = service.scan(text,score8.SITE,score8.SITE)
            if result.health != "ok":
                raise RuntimeError("incomplete baseline")
            base = {(f.start,f.end) for f in result.findings if f.category in SECRET}
            first = TIME()
            extra = structure(text)
            second = TIME()
            spans = tokens(text)
            candidates = {(a,b) for a,b in spans if plausible(text[a:b])}
            third = TIME()
            context, vectors = features(text,spans)
            contextual = candidates if positive(doc,context) else set()
            fourth = TIME()
            labels = {s for s,x in zip(spans,vectors) if positive(token,x)}
            end = TIME()
            configs = {"baseline":(base,first-start), "structure":(base|extra,second-start),
                       "candidates":(candidates,third-second), "context":(contextual,fourth-second),
                       "token":(labels,end-second), "hybrid":(base|extra|labels,end-start),
                       "consensus":(base|(labels&contextual),end-start)}
            if model_path:
                deep = TIME()
                semantic = candidates if encoder.predict(text) else set()
                took = TIME()-deep
                configs.update(minilm=(semantic,took+third-second),
                               deep_hybrid=(base|(labels&semantic),end-start+took))
            for name,(pred,cost) in configs.items():
                counts[name].update(score8.count(list(pred),gold))
                operational = name in ("baseline","structure","hybrid","consensus","deep_hybrid")
                action = result.action if operational else "ALLOW"
                if (pred-base if operational else pred):
                    if action == "ALLOW":
                        action = "REVIEW"
                counts[name][("sensitive_" if gold else "benign_")+action] += 1
                timings[name].append(cost*1000)
    finally:
        service.close()
    report["experiments"] = {k:dict(counts=v,rates=score8.summary(v),ms=quantiles(timings[k]))
                             for k,v in counts.items()}
    return report


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]) if len(sys.argv)>1 else None), indent=2))
