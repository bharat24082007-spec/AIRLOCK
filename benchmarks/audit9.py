"""Trace the original Phase 8 errors without exporting values or rewriting labels."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(Path(sys.argv[1]).resolve()/"engine"), str(HERE)]
import score8
from aegis import generate, LABEL
from pipeline import Pipeline
from model import SECRET


def audit() -> dict:
    data, excluded = score8.partition()
    assert not excluded
    service = Pipeline()
    totals = Counter()
    rows = {}
    shapes = Counter()
    by_group = Counter()
    try:
        for i, meta, text, gold in data:
            shapes[tuple(sorted(score8.shape(text, gold)))] += 1
            parts = service.detect(text)
            result = service.decide(text, parts, score8.SITE, score8.SITE)
            assert result.health == "ok"
            predicted = [(f.start, f.end) for f in result.findings if f.category in SECRET]
            delta = score8.count(predicted, gold)
            raw = [(h.start, h.end) for hits in parts.values() for h in hits if h.category in SECRET]
            possible = [(x.start, x.end) for x in generate(text)]
            tags = []
            stages = []
            for a, b in gold:
                def touches(pairs: list) -> bool:
                    return any(a < y and x < b for x, y in pairs)
                if (a, b) in predicted:
                    stages.append("exact")
                elif any(x <= a and b <= y for x, y in predicted):
                    stages.append("merge" if (a, b) in raw else "broad")
                elif touches(predicted):
                    stages.append("clipped")
                elif touches(raw):
                    stages.append("interpretation")
                elif touches(possible):
                    stages.append("candidate-filter")
                elif re.search(LABEL, text, re.I):
                    stages.append("relation")
                else:
                    stages.append("no-label-link")
            if gold and result.action == "ALLOW":
                tags.append("allow")
            if gold and predicted and not delta["hit"]:
                tags.append("wrong-location")
            if not gold and result.action != "ALLOW":
                tags.append("benign-" + result.action)
            if len(gold) > 1 and not delta["full"]:
                tags.append("multi")
            if result.replacement and any(text[a:b] in result.replacement for a, b in gold):
                tags.append("residual")
            totals.update(tags)
            totals.update(stages)
            if tags or any(s != "exact" for s in stages):
                by_group[meta["group"]] += 1
                rows[i] = [tags, stages, sorted(set(h.rule for f in result.findings for h in f.provenance))]
    finally:
        service.close()
    return dict(counts=totals, affected=by_group, repeated_shapes=sum(v-1 for v in shapes.values()),
                rows=rows)


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=True, separators=(",", ":")))
