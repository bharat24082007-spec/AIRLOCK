"""Value-free provenance and span diagnostics on the Phase 2 regression."""
from pathlib import Path
import sys
from collections import Counter

sys.path[:0] = [str(Path(__file__).resolve().parent), sys.argv[1]]
from challenge import dataset
from pipeline import Pipeline
from model import SECRET

service = Pipeline()
origin = "https://chatgpt.com"
groups = Counter()
stats = Counter()
try:
    for key, text, label, value in dataset():
        d = service.scan(text, origin, origin)
        hits = [h for f in d.findings for h in f.provenance]
        stats["duplicate_hits"] += len(hits)-len(set(hits))
        stats["overlap_groups"] += sum(len(f.provenance)>1 for f in d.findings)
        if label:
            start = text.index(value)
            covered = any(f.start <= start and f.end >= start+len(value) for f in d.findings)
            stats["gold_covered"] += covered
            stats["extra_labels"] += bool(set(d.categories)-{label})
            if not covered or label not in d.categories:
                print("miss", key, label, d.action)
        else:
            if not hits:
                continue
            flags = tuple(sorted((h.detector, h.rule, h.category, h.confidence, h.context) for h in hits))
            groups[key.rsplit("/",1)[0], flags, d.action] += 1
            stats["credential_fp"] += bool(SECRET.intersection(d.categories))
finally:
    service.close()
print(dict(stats))
for key, count in groups.most_common():
    print(count, *key)
