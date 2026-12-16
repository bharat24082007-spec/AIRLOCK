"""Offline, pairwise agreement from two independent AIRLOCK exports."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

PRESENCE = {"present", "absent", "ambiguous", "uncertain"}
CATEGORIES = {"format", "assignment", "config", "natural", "implicit", "ambiguous",
              "personal", "designated", "manual"}
CREDENTIALS = {"format", "assignment", "config", "natural", "implicit"}
COMPETENCE = {"Fluent daily use", "Professional reading fluency", "Learning or unsure"}


def load(packet: Path, submissions: list[Path]):
    content = packet.read_bytes()
    records = [json.loads(line) for line in content.decode("utf-8-sig").rstrip().split("\n")]
    if not records or any(set(row) != {"id", "language", "text"} for row in records):
        raise ValueError("Expected unmarked packet")
    language = records[0]["language"]
    sources = {row["id"]: row["text"] for row in records}
    if len(records) != len(sources) or any(row["language"] != language for row in records):
        raise ValueError("Expected unique IDs and one language")
    digest = sha256(content).hexdigest()
    reviewers = set()
    reviews = []
    for path in submissions:
        submission = json.loads(path.read_bytes())
        reviewer = submission["reviewer"]
        if (submission["schema"] != 1 or submission["packet_sha256"] != digest
                or submission["language"] != language or submission["consent"] is not True
                or submission["competence"] not in COMPETENCE or not re.fullmatch(r"[A-Za-z0-9-]{1,32}", reviewer)
                or reviewer in reviewers):
            raise ValueError("Expected distinct consenting reviewers of the same packet")
        reviewers.add(reviewer)
        answers = submission["answers"]
        if len(answers) != len(sources) or {row["id"] for row in answers} != set(sources):
            raise ValueError("Expected one response per case")
        review = {}
        for row in answers:
            identity = row["id"]
            if (row["presence"] not in PRESENCE or row["confidence"] not in {"high", "medium", "low"}
                    or not isinstance(row["evidence"], str) or not 1 <= len(row["evidence"].strip()) <= 500):
                raise ValueError("Missing judgment, confidence or evidence")
            spans = set()
            previous_end = 0
            for span in row["spans"]:
                start, end, category = span["start"], span["end"], span["category"]
                if (type(start) is not int or type(end) is not int
                        or not previous_end <= start < end <= len(sources[identity]) or category not in CATEGORIES
                        or (category in CREDENTIALS and row["presence"] == "absent")):
                    raise ValueError("Inconsistent labeled span")
                previous_end = end
                spans.add((start, end, category))
            review[identity] = row["presence"], spans
        reviews.append(review)
    return digest, language, reviews


def kappa(pairs):
    totals_x = Counter(x for x, _ in pairs)
    totals_y = Counter(y for _, y in pairs)
    observed = sum(x == y for x, y in pairs) / len(pairs)
    expected = sum(totals_x[key] * totals_y[key] for key in totals_x) / len(pairs) ** 2
    return (observed - expected) / (1 - expected) if expected != 1 else None


def agreement(first, second):
    presence = [(first[key][0], second[key][0]) for key in first]
    span_counts = {kind: Counter() for kind in ("range", "labeled_range", "labeled_code_points")}
    category_ratings = {key: [] for key in sorted(CATEGORIES)}
    for identity in first:
        x, y = first[identity][1], second[identity][1]
        for category, pairs in category_ratings.items():
            pairs.append((any(c == category for _, _, c in x), any(c == category for _, _, c in y)))
        windows = (
            ("range", {(a, b) for a, b, _ in x}, {(a, b) for a, b, _ in y}),
            ("labeled_range", x, y),
            ("labeled_code_points", {(i, c) for a, b, c in x for i in range(a, b)},
             {(i, c) for a, b, c in y for i in range(a, b)}),
        )
        for kind, left, right in windows:
            span_counts[kind].update(first=len(left), second=len(right), matched=len(left & right))
    return {
        "cases": len(presence), "presence_kappa": kappa(presence),
        "presence_counts": {f"{x}/{y}": n for (x, y), n in sorted(Counter(presence).items())},
        "per_category_presence": {key: {"kappa": kappa(pairs), "first": sum(x for x, _ in pairs),
                                         "second": sum(y for _, y in pairs),
                                         "both": sum(x and y for x, y in pairs)}
                                  for key, pairs in category_ratings.items()},
        "spans": {key: {**v, "f1": 2 * v["matched"] / (v["first"] + v["second"])
                       if v["first"] + v["second"] else None} for key, v in span_counts.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("submissions", type=Path, nargs=2)
    args = parser.parse_args()
    digest, language, reviews = load(args.packet, args.submissions)
    print(json.dumps({"packet_sha256": digest, "language": language, **agreement(*reviews)}, indent=2))
