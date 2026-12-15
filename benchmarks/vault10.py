"""Synthetic ground truth is authored here and never passed to the verifier."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys
import time
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import host
from vault import Session, occurrences, policy_digest

# Distinct scenario families and languages crossed with fourteen operation cases.
# Each adapter inserts explicit edit markers into the expected text directly.
TEMPLATES = (
    ("en", "Archive references\n{a}\nShelf {b}; batch 419206", "salt meadow", "orchard whistle"),
    ("fr", "Inventaire\n{a}\nÉtiquette {b}; lot 728193", "bocal givré", "cuivre recuit"),
    ("es", "Acta de la reunión 🧪\n{a}\nBorrador {b}; serie 924369", "lirio de papel", "brújula verde"),
    ("hi", "परीक्षण नोट\n{a}\nसंदर्भ {b}; क्रमांक 734942", "कागज़ की नाव", "नीला दीपक"),
    ("te", "నమూనా నమోదు\n{a}\nగమనిక {b}; సంఖ్య 719352", "పచ్చని తాడు", "మట్టి దీపం"),
    ("hinglish", "Kal ke notes\n{a}\nDusra {b}; ticket 180328", "kagaz ka ghar", "naya rang"),
    ("tenglish", "Ivala report\n{a}\nReference {b}; batch 217128", "matti bomma", "poola jada"),
    ("emoji", "🪴 🏽 Laboratory\n{b}\n {a} middle 🧪", "👩🏽‍🔬 Lab team", "🌒 Night test"),
    ("combining", "Records (Unicode)\n{a}\n({b})\n", "nai\u0308ve sketch", "cafe\u0301 drawing"),
    ("log", "INFO public build 630417\nVALUE={a}\nID=390595\nDETAIL={b}\n", "west-internal-map", "archive-route-z"),
    ("config", "[synthetic]\nid={a}\nother={b}\nrevision=719280", "wave:trial", "cedar-config"),
    ("structured", 'DATA = {{"hand":"{a}", "note":"{b}", "rank": 97}}', "violet archive", "staged petals"),
    ("punctuation", 'Record: «{a}»; aside ("{b}")\n', "mock=harbor", "inert+folder"),
    ("multiline", "Procedure draft\n---\n{a}\n---\nAll remarks [{b}]", "sample\ncrossing", "multi\ncell"),
    ("reordered", "Public prose: keep 92016 and {b}\nReturning to {a}.", "spruce chorus", "canal lullaby"),
    ("whitespace", "Sheet coordinates\n\t{b}\t\n\t{a}\t\n", "reel  wax", "piano\tferry"),
)

MASK = "[REDACTED]"
VARIANTS = ("single", "two", "repeat", "missed_repeat", "exact_case", "extra_remains", "adjacent",
            "manual_only", "selected_once", "invalid", "overlap", "cancelled", "expiry", "stale_identity")


def fixture(template: str, first: str, second: str, kind: str) -> tuple:
    required = [first]
    gold = [first,second]
    pattern = template
    markers = {"a": "[[LEFT]]", "b": "[[RIGHT]]"}
    if kind in ("repeat","missed_repeat","selected_once"):
        pattern += "\nRepeated: {a}"
    if kind == "exact_case":
        pattern += "\nComparator: "+first.upper()
        # Exact designated matching intentionally excludes the upper-case comparator.
        # Scripts with no case use an unrelated benign suffix.
        if first.upper()==first:
            pattern = template+"\nComparator: Public 601942"
    if kind == "adjacent":
        pattern = "Start [{a}{b}]\nEnd"
    if kind in ("two","adjacent"):
        required.append(second)
    marked = pattern.format(**markers)
    table = (("[[LEFT]]",first),("[[RIGHT]]",second))
    text = marked
    gold_ranges = {}
    # Independent single-pass token expansion produces source and expected output.
    chunks, ranges = [], []
    length = 0
    index = 0
    while index < len(marked):
        token = next(((m,v) for m,v in table if marked.startswith(m,index)),None)
        if token:
            m,v = token
            gold_ranges.setdefault(v,[]).append([length,length+len(v)])
            if v in required and (kind not in ("missed_repeat","selected_once") or not ranges):
                chunks.append(MASK)
                ranges.append([length,length+len(v)])
            else:
                chunks.append(v)
            length += len(v)
            index += len(m)
        else:
            chunks.append(marked[index])
            length += 1
            index += 1
    for mark,value in table:
        text = text.replace(mark,value)
    output = "".join(chunks)
    submitted = [] if kind in ("manual_only", "selected_once") else required
    if kind == "extra_remains":
        submitted = [first,second]
    if kind == "invalid":
        ranges = [[-1,1]]
    if kind == "overlap":
        a,b = gold_ranges[first][0]
        ranges = [[a,b],[a+1,b+1]]
    return text, output, gold, gold_ranges, submitted, ranges


def measure():
    results = Counter()
    by_case = defaultdict(Counter)
    verify_times = []
    first_scan = 0.0
    begin = time.perf_counter()
    with tempfile.TemporaryDirectory() as td:
        path = Path(td)/"events.sqlite"
        policy = policy_digest(host.policy_file(host.DEFAULT))
        for family,template,first,second in TEMPLATES:
            for kind in VARIANTS:
                text, expected, gold, truth, required, spans = fixture(template,first,second,kind)
                counter = by_case[kind]
                counter["scenarios"] += 1
                real_matches = occurrences(text, tuple(required))
                ref_matches = sorted((a,b,k) for k,v in enumerate(required) for a,b in truth[v])
                assert real_matches == ref_matches, (family,kind)
                counter["matched_occurrences"] += len(ref_matches)
                tick = [100.0]
                session = Session(host.vault_scan, lambda stage: host.vault_event(path,stage),
                                  lambda:policy, lambda:tick[0])
                session.handle({"op":"open"})
                preview = session.handle(dict(op="preview", text=text, targets=required, ranges=spans))
                if kind in ("invalid","overlap"):
                    assert preview["status"] == {"invalid":"invalid_ranges","overlap":"overlapping_ranges"}[kind]
                    counter["correct_refusal"] += 1
                    for op, extra in (("approve",{"acknowledge":True}), ("release",{"method":"save"})):
                        assert session.handle(dict(op=op,review="missing",output="missing",**extra))["status"]=="stale"
                        counter["unauthorized_attempts_refused"] += 1
                    continue
                assert preview["status"]=="candidate" and preview["candidate"]==expected, (family,kind)
                counter["preview_exact"] += 1
                bind = {k:preview[k] for k in ("review","output")}
                if kind=="cancelled":
                    session.handle({"op":"cancel"})
                if kind=="expiry":
                    tick[0] += 301
                if kind=="stale_identity":
                    bind["output"] = "different"
                start = time.perf_counter()
                verified = session.handle(dict(op="verify",**bind))
                elapsed = 1000*(time.perf_counter()-start)
                if kind in ("missed_repeat","extra_remains","selected_once","cancelled","expiry","stale_identity"):
                    status = "mandatory_target_remains" if kind in ("missed_repeat","extra_remains","selected_once") else "stale"
                    assert verified["status"] == status, (family,kind,verified["status"])
                    counter["correct_refusal"] += 1
                    if status=="stale":
                        counter["stale_refused"] += 1
                    actual = {k:preview[k] for k in ("review","output")}
                    for op, extra in (("approve",{"acknowledge":True}), ("release",{"method":"save"})):
                        assert session.handle(dict(op=op,**actual,**extra))["status"]=="stale"
                        counter["unauthorized_attempts_refused"] += 1
                    continue
                assert verified["status"]=="verified", (family,kind,verified["status"])
                if not verify_times:
                    first_scan = elapsed
                verify_times.append(elapsed)
                additional = len(verified["findings"])
                counter["automatic_findings_remained"] += int(additional>0)
                assert session.handle(dict(op="approve",acknowledge=bool(additional),**bind))["status"]=="approved"
                assert session.handle(dict(op="release",method="save",**bind))["status"]=="authorized"
                # Validate candidate identity against independently built complete expected text.
                counter["mandatory_remaining_eligible"] += int(any(v in preview["candidate"] for v in (required or [first])))
                assert preview["candidate"] == expected and not counter["mandatory_remaining_eligible"]
                counter["eligible"] += 1
                counter["selected_removed"] += 1
                counter["all_labeled_removed"] += int(all(v not in expected for v in gold))
                counter["unselected_labeled_value_remained"] += int(any(v in expected and v not in required and v!=first for v in gold))
                counter["unaffected_preserved"] += 1
        for counter in by_case.values():
            results.update(counter)
        row = host.history(path,"history")
        for _,_,a,b in TEMPLATES:
            assert a.encode() not in path.read_bytes() and b.encode() not in path.read_bytes()
    assert results["eligible"]+results["correct_refusal"]==results["scenarios"]
    warm = sorted(verify_times[1:])
    return dict(cases=results, families=len(TEMPLATES), by_case=by_case,
                unauthorized_approvals=results["unauthorized_attempts_refused"]-2*results["correct_refusal"],
                persisted_metadata_events=row["total"],
                cold_verify_ms=round(first_scan, 3),
                warm_verify_ms=[round(warm[math.ceil(p*len(warm))-1],3) for p in (.5,.95,.99)],
                elapsed_seconds=round(time.perf_counter()-begin,3))


if __name__=="__main__":
    print(json.dumps(measure(),indent=2,sort_keys=True))
