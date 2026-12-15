"""Post-freeze diagnostic controls. No fitting or parameter selection."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/"engine")]
from score9 import cases, score8, Pipeline, SECRET
from sentinel9 import tokens, plausible
from held7 import rows


def measure() -> dict:
    old, _ = score8.partition()
    fresh, _ = cases()
    control = Counter()
    for _,t,g in fresh:
        spans = [(a,b) for a,b in tokens(t) if plausible(t[a:b])]
        control.update(score8.count(spans,g))
        control["targets_with_digit"] += sum(any(x.isdigit() for x in t[a:b]) for a,b in g)
        control["positive_digit" if g else "negative_digit"] += int(any(x.isdigit() for x in t))
    service = Pipeline()
    retired, earlier = Counter(), Counter()
    try:
        for _,_,t,g in rows():
            decision = service.scan(t,score8.SITE,score8.SITE)
            assert decision.health == "ok"
            earlier.update(score8.count([(f.start,f.end) for f in decision.findings if f.category in SECRET],g))
        for _,_,t,g in old:
            d = service.scan(t,score8.SITE,score8.SITE)
            assert d.health == "ok"
            cohort = "positive_" if g else "negative_"
            retired[cohort+d.verification] += 1
            if d.replacement is None:
                continue
            expected = t
            for f in reversed(d.findings):
                expected = expected[:f.start]+"[REDACTED]"+expected[f.end:]
            assert expected==d.replacement and d.verification=="verified"
            assert all(t[f.start:f.end] not in expected for f in d.findings)
            retired[cohort+"replayed"] += 1
            if g:
                exact = t
                for a,b in reversed(g):
                    exact = exact[:a]+"[REDACTED]"+exact[b:]
                retired["exact_edit"] += int(exact==expected)
                retired["whole_residual"] += int(any(t[a:b] in expected for a,b in g))
                retired["all_covered"] += int(all(any(f.start<=a and f.end>=b for f in d.findings) for a,b in g))
    finally:
        service.close()
    return dict(held7=earlier,blind8=retired,blind9_shape_only=control)


if __name__=="__main__":
    print(json.dumps(measure(),indent=2))
