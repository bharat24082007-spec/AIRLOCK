"""Frozen aggregate-only scorer. Run separately against each source root."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import random
import re
import sys
import time
import unicodedata

HERE = Path(__file__).resolve().parent
DATA = HERE / "blind8.jsonl"
SITE = "https://chatgpt.com"
RATIOS = {"precision": ("hit","predicted"), "recall": ("hit","positive"),
          "coverage": ("covered","spans"), "exact": ("exact","spans"),
          "all": ("full","positive"), "benign_block": ("benign_BLOCK","negative"),
          "benign_warn": ("benign_WARN","negative")}


def decode(marked: str) -> tuple[str, list]:
    out, cursor, spans = "", 0, []
    for match in re.finditer("⟦([^⟦⟧]+)⟧", marked):
        out += marked[cursor:match.start()]
        spans.append((len(out),len(out)+len(match[1])))
        out += match[1]
        cursor = match.end()
    out += marked[cursor:]
    if "⟦" in out or "⟧" in out or not out.strip() or len(out.encode()) > 16384:
        raise ValueError("invalid annotation")
    return out, spans


def shape(text: str, spans: list) -> frozenset:
    for start,end in sorted(spans, reverse=True):
        text = text[:start]+" VALUE "+text[end:]
    text = re.sub(r"\d+", "0", unicodedata.normalize("NFKC",text).casefold())
    text = " ".join(text.split())
    return frozenset(text[i:i+4] for i in range(len(text)-3)) or frozenset([text])


def history() -> set:
    import corpus, held7, held6, challenge, independent, drafts
    previous = {shape(c.text, [(a,b) for _,a,b in c.gold]) for c in corpus.cases()}
    for dataset in [held7, held6]:
        previous.update(shape(t,g) for _,_,t,g in dataset.rows())
    for _,t,_,value in challenge.dataset():
        i = t.index(value)
        previous.add(shape(t, [(i, i+len(value))] if value else []))
    for pos,neg in [(independent.POS,independent.NEG), (drafts.DRAFTS,drafts.ORDINARY)]:
        for entries in [*pos.values(), *neg.values()]:
            for t in entries:
                marked = re.sub(r"\|([^|]+)\|", r"⟦\1⟧", t)
                previous.add(shape(*decode(marked)))
    return previous


def partition() -> tuple[list, set]:
    records = []
    known = history()
    duplicates = set()
    seen = set()
    for i,line in enumerate(DATA.read_text("utf8").splitlines(), 1):
        item = json.loads(line)
        text,gold = decode(item.pop("text"))
        if (text in seen or set(item) != {"category","language","group"} or
                not all(re.fullmatch(r"[\w.-]{1,64}", v) for v in item.values())):
            raise ValueError(f"duplicate or invalid fields at {i}")
        seen.add(text)
        sig = shape(text, gold)
        # 4-gram Jaccard. Quarantine the entire related group on any close match.
        if any(4*max(len(sig),len(x)) <= 5*min(len(sig),len(x))
               and 9*len(sig & x) >= 4*(len(sig)+len(x)) for x in known):
            duplicates.add(item["group"])
        records.append((i,item,text,gold))
    return records,duplicates


def summary(counts: Counter) -> dict:
    return {k:round(counts[a]/counts[b],6) if counts[b] else None for k,(a,b) in RATIOS.items()}


def interval(groups: dict) -> dict:
    rng = random.Random(808)
    boot = defaultdict(list)
    values = list(groups.values())
    for _ in range(2000):
        total = Counter()
        for c in rng.choices(values, k=len(values)):
            total.update(c)
        for key,v in summary(total).items():
            if v is not None:
                boot[key].append(v)
    return {k:[sorted(v)[int(len(v)*p)] for p in (.025,.975)] for k,v in boot.items()}


def count(ranges: list, gold: list) -> Counter:
    covered = sum(any(x<=a and b<=y for x,y in ranges) for a,b in gold)
    overlap = any(a<y and x<b for a,b in gold for x,y in ranges)
    return Counter(positive=int(bool(gold)), negative=int(not gold), predicted=int(bool(ranges)),
                   hit=int(overlap), any_credential=int(bool(ranges and gold)), spans=len(gold),
                   covered=covered, exact=len(set(gold)&set(ranges)), full=int(bool(gold) and covered==len(gold)),
                   multi=int(len(gold)>1), multi_full=int(len(gold)>1 and covered==len(gold)))


def main() -> None:
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("revision")
    parser.add_argument("--partition", action="store_true")
    args=parser.parse_args()
    engine=args.root.resolve()/"engine"
    sys.path[:0]=[str(engine),str(HERE)]
    from pipeline import Pipeline, DEFAULT
    from model import SECRET, VERSION, correlate
    from contextual import interpret
    records,excluded=partition()
    if args.partition:
        print(len(records),len({item["group"] for _,item,_,_ in records}),len(excluded),
              sum(item["group"] not in excluded for _,item,_,_ in records))
        return
    buckets = {k:defaultdict(Counter) for k in ("language","category","group","component")}
    cohort = Counter()
    primary = Counter()
    failed = defaultdict(list)
    durations = defaultdict(list)
    service=Pipeline()

    def ranges(findings):
        return [(f.start,f.end) for f in findings if any(h.category in SECRET for h in f.provenance)]

    try:
        for i,fields,text,gold in records:
            clock = time.perf_counter()
            parts = service.detect(text)
            elapsed = 1000*(time.perf_counter()-clock)
            result = service.decide(text,parts,SITE,SITE)
            pred = ranges(result.findings)
            delta = count(pred,gold)
            delta[("sensitive_" if gold else "benign_")+result.action] += 1
            delta["incomplete"] += int(result.health!="ok")
            if result.replacement is not None:
                delta["offered"] += 1
                if gold:
                    residual = any(text[a:b] in result.replacement for a,b in gold)
                    delta["residual" if residual else "all_removed"] += 1
                    if residual:
                        failed["residual"].append(i)
            if gold and not delta["full"]:
                failed["uncovered"].append(i)
            if not gold and result.action!="ALLOW":
                failed[result.action].append(i)
            cohort.update(delta)
            if fields["group"] in excluded:
                continue
            primary.update(delta)
            for k,v in fields.items():
                buckets[k][v].update(delta)
            durations["multi" if len(gold)>1 else "one_or_none"].append(elapsed)
            for name, rows in parts.items():
                hits = rows or []
                for h in hits:
                    if h.category in SECRET and not h.detector:
                        raise ValueError("missing provenance")
            local = parts["airlock"] or []
            leaks = parts["gitleaks"] or []
            core = [h for h in local if h.rule.startswith("aegis-") and h.rule not in
                    ("aegis-reverse","aegis-attribution")]
            for name,hits in (("gitleaks", leaks), ("structural",core), ("structural_gitleaks",core+leaks),
                              ("local",local), ("local_gitleaks",local+leaks)):
                merged=correlate(text,interpret(text,hits),service.cfg,SITE)
                buckets["component"][name].update(count(ranges(merged),gold))
        versions={s["detector"]:s["version"] for s in service.status()}
    finally:
        service.close()
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    print(json.dumps(dict(version=VERSION, revision=args.revision,detectors=versions, dataset=sha(DATA),
                          policy=sha(DEFAULT),quarantined_groups=sorted(excluded), all_cases=cohort,
                          primary=primary,rates=summary(primary),bootstrap95=interval(buckets["group"]),
                          failures=failed,breakdown=buckets,first_pass_ms={
                              k:[round(sorted(v)[math.ceil(p*len(v))-1],3) for p in (.5,.95,.99)]
                              for k,v in durations.items()}),indent=2,sort_keys=True))


if __name__=="__main__":
    main()
