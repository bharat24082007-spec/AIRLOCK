"""Only run in an isolated lab with detect-secrets==1.5.0. Never verifies credentials."""
import json
import sys
import time
from pathlib import Path
from detect_secrets.core.scan import scan_diff
from detect_secrets.settings import default_settings

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import cases


def offline(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto", "subprocess.Popen"}:
        raise PermissionError("offline")


sys.addaudithook(offline)
results = {}
start = time.perf_counter()
with default_settings() as settings:
    settings.disable_filters("detect_secrets.filters.common.is_ignored_due_to_verification_policies",
                             "detect_secrets.filters.common.is_invalid_file")
    for case in cases():
        lines = case.text.splitlines()
        patch = "--- /dev/null\n+++ b/fixture.txt\n@@ -0,0 +1,%d @@\n" % len(lines)
        results[case.name] = any(scan_diff(patch + "".join("+"+s+"\n" for s in lines)))
if not results["dev/github/plain/0"] or results["dev/ordinary/plain/0"]:
    raise RuntimeError("Baseline positive or negative control failed")
print("detect-secrets cases", len(results), "elapsed s", round(time.perf_counter()-start, 2))
Path(sys.argv[1]).write_text(json.dumps(results, sort_keys=True), encoding="ascii")
