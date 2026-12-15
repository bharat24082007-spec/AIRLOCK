"""Identical fresh score in separate interpreters. No input, prediction or candidate exports."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
DIGEST = "72c0ceb78fd3fa105085f0f36d9d08eede9c45f31d69b4dcb29a6ec9f7017aed"
sys.path[:0] = [str(Path(sys.argv[1]).resolve()/"engine"),str(HERE)]
import score8
from pipeline import DEFAULT, Pipeline
from model import SECRET, VERSION, redact


def close(sig: frozenset, previous: set) -> bool:
    return any(4*max(len(sig),len(x)) <= 5*min(len(sig),len(x))
               and 9*len(sig & x) >= 4*(len(sig)+len(x)) for x in previous)


def cases() -> tuple:
    raw = (HERE/"blind9.jsonl").read_bytes()
    if sha256(raw).hexdigest()!=DIGEST:
        raise ValueError("input digest")
    previous = score8.history()
    old,_ = score8.partition()
    previous.update(score8.shape(t,g) for _,_,t,g in old)
    targets = {t[a:b].casefold() for _,_,t,g in old for a,b in g}
    seen, ids, flagged = set(), set(), set()
    records = []
    for line in raw.decode("utf8").splitlines():
        row = json.loads(line)
        marked = row.pop("marked")
        text, gold = score8.decode(marked.replace("«","⟦").replace("»","⟧"))
        if (set(row)!={"id","group","kind","lang"} or text in seen or row["id"] in ids
                or not all(re.fullmatch(r"[\w.-]{1,64}",s) for s in row.values())
                or row["kind"] not in {"structural","assignment","config","natural","implicit","ambiguous"}):
            raise ValueError("invalid case")
        seen.add(text)
        ids.add(row.pop("id"))
        if close(score8.shape(text,gold),previous) or any(text[a:b].casefold() in targets for a,b in gold):
            flagged.add(row["group"])
        records.append((row,text,gold))
    return records, sorted(flagged)


def compare() -> dict:
    records,flagged = cases()
    buckets = {k:defaultdict(Counter) for k in ("group","lang","kind","scope")}
    overall = Counter()
    service = Pipeline()
    try:
        for fields,text,gold in records:
            result = service.scan(text,score8.SITE,score8.SITE)
            ranges = [(f.start,f.end) for f in result.findings if f.category in SECRET]
            delta = score8.count(ranges,gold)
            cohort = "sensitive_" if gold else "benign_"
            delta[cohort+result.action] += 1
            delta[cohort+"abstain"] += int(result.action in ("WARN","UNABLE_TO_VERIFY"))
            delta[cohort+"interrupt"] += int(result.action != "ALLOW")
            delta["incomplete"] += int(result.health!="ok")
            if result.verification!="not_requested":
                delta[cohort+result.verification] += 1
                if not any(h.evidence=="incomplete" for f in result.findings for h in f.provenance):
                    delta[cohort+"generated"] += int(redact(text,result.findings,service.cfg) is not None)
            if result.replacement is not None:
                output = result.replacement
                if result.verification!="verified" or result.health!="ok":
                    raise RuntimeError("invalid eligibility")
                delta[cohort+"offered"] += 1
                if gold:
                    delta["whole_residual"] += int(any(text[a:b] in output for a,b in gold))
                    expected = text
                    for a,b in reversed(gold):
                        expected = expected[:a]+"[REDACTED]"+expected[b:]
                    delta["exact_gold_edit"] += int(output==expected)
                    delta["covered_and_absent"] += int(bool(delta["full"]) and not delta["whole_residual"])
            if fields["group"] not in flagged:
                buckets["scope"]["no_near_match"].update(delta)
            if fields["kind"] in {"structural","assignment","config"}:
                buckets["scope"]["explicit"].update(delta)
            overall.update(delta)
            for key,name in fields.items():
                buckets[key][name].update(delta)
        versions = {s["detector"]:s["version"] for s in service.status()}
    finally:
        service.close()
    return dict(dataset=DIGEST, policy=sha256(DEFAULT.read_bytes()).hexdigest(),version=VERSION,
                detectors=versions,flagged_groups=flagged,counts=overall, rates=score8.summary(overall),
                intervals=score8.interval(buckets["group"]),breakdown=buckets)


if __name__ == "__main__":
    print(json.dumps(compare(),sort_keys=True,indent=2))
