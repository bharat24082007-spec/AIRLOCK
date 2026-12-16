"""Generate unmarked public practice packets for the five study tracks."""
import argparse
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from proving_cases import cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    directory = parser.parse_args().output
    directory.mkdir()
    records = list(cases())
    rng = random.Random(13)
    for track in ("en", "hi", "te", "hinglish", "tenglish"):
        rows = [{"language": language, "text": source}
                for _, language, _, _, source, _ in records if language == track]
        rng.shuffle(rows)
        with (directory / f"practice-{track}.jsonl").open("x", encoding="utf-8", newline="\n") as stream:
            for index, row in enumerate(rows, 1):
                row["id"] = f"practice-{track}-{index:02d}"
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
