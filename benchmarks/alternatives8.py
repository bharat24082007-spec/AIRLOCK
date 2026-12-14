"""Lab only. Compare inert parsers, a sparse model and local stage costs on regression inputs."""
import ast
from collections import Counter
import io
import json
import math
from pathlib import Path
import re
import sys
import time
import tokenize
import tomllib
import psutil

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"engine")]
from held7 import rows
from contextual import classify
from aegis import extract, kind
from pipeline import Pipeline


def parse(text: str, mode: str) -> list:
    if mode == "tokenize":
        stream = list(tokenize.generate_tokens(io.StringIO(text).readline))
        return [v.string[1:-1] for k,eq,v in zip(stream,stream[1:],stream[2:])
                if k.type==tokenize.NAME and kind(k.string)=="password" and eq.string=="=" and v.type==tokenize.STRING]
    if mode == "ast":
        return [node.value.value for node in ast.walk(ast.parse(text)) if isinstance(node,ast.Assign)
                and any(isinstance(n,ast.Name) and kind(n.id)=="password" for n in node.targets)
                and isinstance(node.value,ast.Constant) and type(node.value.value) is str]
    obj = json.loads(text) if mode=="json" else tomllib.loads(text)
    return [v for k,v in obj.items() if kind(k) in {"password","configuration","access_token"}
            and type(v) is str] if type(obj) is dict else []


def features(text: str) -> set:
    # Replace value-like digits and avoid training on repeated synthetic stems.
    text = re.sub(r"\S*\d\S*", " number ", text.casefold())
    return set(re.findall(r"\w+|[^\w\s]", text))


def cv(data: list) -> dict:
    # Multinomial NB with binary token counts. Hold whole positive and negative families out together.
    names = list(dict.fromkeys(k for _,k,_,_ in data))
    score = Counter()
    for i in range(6):
        held = {names[i],names[i+6]}
        counts = [Counter(),Counter()]
        for _,k,t,g in data:
            if k not in held:
                counts[bool(g)].update(features(t))
        vocab = set(counts[0]) | set(counts[1])
        weights = {f:math.log((counts[1][f]+1)/(sum(counts[1].values())+len(vocab))) -
                     math.log((counts[0][f]+1)/(sum(counts[0].values())+len(vocab))) for f in vocab}
        for _,k,t,g in data:
            if k in held:
                margin = sum(weights[f] for f in sorted(features(t) & vocab))
                pred = margin>0
                score.update(tp=int(pred and bool(g)),fp=int(pred and not g),fn=int(not pred and bool(g)),
                             brier_sum=(1/(1+math.exp(-margin))-int(bool(g)))**2)
    return dict(tp=score["tp"],fp=score["fp"],fn=score["fn"],brier=round(score["brier_sum"]/len(data),4))


def summary(values: list) -> list:
    return [round(sorted(values)[math.ceil(p*len(values))-1],4) for p in (.5,.95,.99)]


def main() -> None:
    data=list(rows())
    proc=psutil.Process()
    report={"family_cv":cv(data)}
    for mode in ("tokenize","ast","json","toml","aegis","profile"):
        counts=Counter()
        timings=[]
        for _,_,text,gold in data:
            start=time.perf_counter()
            try:
                if mode=="aegis":
                    pred=[text[h.start:h.end] for h in extract(text)]
                elif mode=="profile":
                    classify(text)
                    pred=[]
                else:
                    pred=parse(text,mode)
            except (ValueError,SyntaxError,tokenize.TokenError):
                counts["parse_failure"]+=1
                pred=[]
            timings.append((time.perf_counter()-start)*1000)
            expected=[text[a:b] for a,b in gold]
            counts.update(exact_value=sum(v in pred for v in expected),exact_case=int(bool(set(pred)&set(expected))),
                          predicted=int(bool(pred)),benign_flag=int(bool(pred) and not gold))
        report[mode]=dict(counts,ms=summary(timings))
    pipeline=Pipeline()
    try:
        t=time.perf_counter()
        pipeline.detect("Warm diagnostic text.")
        report["startup_ms"]=round(1000*(time.perf_counter()-t),2)
        timings=[[],[],[]]
        for _,_,text,_ in data:
            parts=pipeline.detect(text)
            assert all(v is not None for v in parts.values())
            for ts,state in zip(timings, pipeline.status()):
                ts.append(state["duration_ms"])
        report["first_pass_detector_ms"]=dict(zip(("airlock","gitleaks","presidio"),map(summary,timings)))
        report["loaded_mib"]=round(sum(p.memory_info().rss for p in [proc,*proc.children()])/1048576,2)
    finally:
        pipeline.close()
    before=proc.memory_info().rss
    start=time.perf_counter()
    import onnxruntime as ort
    report["onnx_import"]=dict(version=ort.__version__,ms=round((time.perf_counter()-start)*1000,2),
                               rss_delta_mib=round((proc.memory_info().rss-before)/1048576,2))
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
