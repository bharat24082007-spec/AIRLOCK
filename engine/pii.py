"""Private stdio worker. Model is installed separately. No downloads during detection."""
import importlib.metadata as metadata
import json
import logging
import sys
import time
from pathlib import Path


def offline(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto", "subprocess.Popen"}:
        raise PermissionError("offline")


def main():
    sys.path.append(str(Path(__file__).parent / "packages"))
    logging.disable(logging.CRITICAL)
    boot = time.perf_counter()
    import spacy
    loaded = time.perf_counter()
    from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerRegistry
    from presidio_analyzer.nlp_engine import SpacyNlpEngine
    from presidio_analyzer.predefined_recognizers import (
        PhoneRecognizer, InAadhaarRecognizer, InPanRecognizer, UsSsnRecognizer, CreditCardRecognizer
    )

    sys.addaudithook(offline)
    regions = sys.argv[1].split(",")
    nlp = SpacyNlpEngine()
    # Explicit loading bypasses any automatic download path in SpacyNlpEngine.load.
    model_start = time.perf_counter()
    model = spacy.load("en_core_web_sm", exclude=["parser", "ner"])
    model_end = time.perf_counter()
    nlp.nlp = {"en": model}
    registry = RecognizerRegistry(supported_languages=["en"])
    recognizers = [
        PhoneRecognizer(supported_regions=regions),
        CreditCardRecognizer(),
        PatternRecognizer(supported_entity="EMAIL_ADDRESS", name="OfflineEmail",
                          patterns=[Pattern("address", r"(?<![\w.+-])[\w.+-]{1,64}@[\w.-]{1,190}\.[a-zA-Z]{2,63}\b", .8)]),
        PatternRecognizer(supported_entity="APP_ID", name="SupportTicket",
                          patterns=[Pattern("ticket", r"\bTKT-[0-9]{6,9}\b", .25)],
                          context=["ticket", "support", "incident"]),
    ]
    if "IN" in regions:
        recognizers.extend([InAadhaarRecognizer(), InPanRecognizer(patterns=InPanRecognizer.PATTERNS[:1])])
    if "US" in regions:
        recognizers.append(UsSsnRecognizer())
    for rec in recognizers:
        registry.add_recognizer(rec)
    analyzer = AnalyzerEngine(registry=registry, nlp_engine=nlp, log_decision_process=False)
    print(json.dumps({"versions": [metadata.version("presidio-analyzer"), metadata.version("spacy"),
                      metadata.version("en-core-web-sm")],
                      "ms": {"spacy_import": round(1000*(loaded-boot), 2),
                             "model": round(1000*(model_end-model_start), 2),
                             "presidio": round(1000*(model_start-loaded+time.perf_counter()-model_end), 2)}}), flush=True)
    while True:
        line = sys.stdin.buffer.readline(131073)
        if not line or len(line) > 131072:
            return
        request = json.loads(line)
        text = request["Text"]
        if not text or len(text.encode()) > 16384:
            return
        with model.memory_zone():
            hits = analyzer.analyze(text=text, language="en", score_threshold=float(sys.argv[2]),
                                    return_decision_process=False)
            if len(hits) > 256:
                return
            result = [(r.entity_type, r.start, r.end, round(min(1., r.score), 4),
                       r.recognition_metadata["recognizer_name"]) for r in hits]
        print(json.dumps({"ID": request["ID"], "Hits": result}), flush=True)
        del line, text, hits, result, request


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(2)
