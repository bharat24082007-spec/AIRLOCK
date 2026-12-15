"""Secondary frozen analysis. Never returns text for insertion or changes primary decisions."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"engine")]
from score9 import cases, score8, Pipeline, SECRET
from semantic9 import Encoder
from sentinel9 import split, train_model, positive, features, tokens, plausible


def evaluate(folder: Path) -> dict:
    train,_,_ = split()
    documents,_ = train_model(train)
    encoder = Encoder(folder, train)
    records, flagged = cases()
    result = defaultdict(Counter)
    service = Pipeline()
    try:
        for meta,text,gold in records:
            decision = service.scan(text,score8.SITE,score8.SITE)
            if decision.health != "ok":
                raise RuntimeError("incomplete")
            spans = tokens(text)
            base = {(f.start,f.end) for f in decision.findings if f.category in SECRET}
            candidates = {(a,b) for a,b in spans if plausible(text[a:b])}
            contexts = {"sparse":positive(documents,features(text,spans)[0]),
                        "minilm":encoder.predict(text)}
            for name,signal in contexts.items():
                extra = candidates if signal else set()
                count = score8.count(list(base|extra),gold)
                review = bool(extra-base) and decision.action=="ALLOW"
                count[("positive" if gold else "negative")+"_added_review"] += int(review)
                result[name].update(count)
    finally:
        service.close()
    return dict(counts=result,encoder=encoder.info,flagged_groups=flagged,
                sparse=sha256(json.dumps(documents,sort_keys=True).encode()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[2])),indent=2))
