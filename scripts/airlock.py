"""Local diagnostics and stdin-only scanning. No clipboard API or content output."""
import argparse
import json
from pathlib import Path
import sys
import os
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from pipeline import Pipeline, DEFAULT
from adapters import cli
from model import MAX_BYTES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["status", "scan", "gitleaks", "xray"])
    parser.add_argument("--policy", type=Path, default=DEFAULT)
    args = parser.parse_args()
    if args.operation == "xray":
        app = Path(__file__).resolve().parents[1]/"xray"/"app.py"
        python = Path(os.environ["LOCALAPPDATA"])/"AIRLOCK-Tools-v1"/"xray"/"Scripts"/"python.exe"
        if not python.is_file():
            print("Install File X-Ray first using scripts/setup-xray.ps1")
            return 2
        return subprocess.run([str(python), "-I", "-B", str(app)], check=False).returncode
    checking = args.operation == "status"
    text = "AIRLOCK local diagnostic" if checking else sys.stdin.buffer.read(MAX_BYTES+1).decode("utf8")
    if args.operation == "gitleaks":
        result = cli(text)
        print(json.dumps(result))
        return int(result["status"] not in ("clean", "findings"))
    service = Pipeline(args.policy)
    try:
        result = service.scan(text, "local://stdin", "local://stdin", "inspect")
        output = {"configuration": "validated", "decision": result.action,
                  "explanation": result.explanation, "contexts": result.contexts, "destination": result.destination,
                  "verification": result.verification, "health": result.health,
                  "tools": service.status(), "findings": [f.export() for f in result.findings]}
        if checking:
            output["official_cli"] = cli(text)
        print(json.dumps(output, indent=2))
        return int(result.health != "ok" or checking and output["official_cli"]["status"] != "clean")
    finally:
        service.close()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        print(json.dumps({"decision": "UNABLE_TO_VERIFY", "health": "configuration_or_input_error"}))
        sys.exit(2)
