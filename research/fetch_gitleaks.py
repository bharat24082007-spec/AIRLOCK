"""Download the lab-only Windows x64 binary into a directory supplied by the caller."""
import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = ("https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/"
       "gitleaks_8.30.1_windows_x64.zip")
DIGEST = "d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e"
target = Path(sys.argv[1]).resolve()
with urllib.request.urlopen(URL, timeout=60) as response:
    archive = response.read(32 * 1024 * 1024)
if hashlib.sha256(archive).hexdigest() != DIGEST:
    raise ValueError("Gitleaks archive checksum mismatch")
with zipfile.ZipFile(io.BytesIO(archive)) as package:
    for name in ("LICENSE", "gitleaks.exe"):
        data = package.read(name)
        path = target / ("gitleaks.LICENSE" if name == "LICENSE" else name)
        if path.exists():
            if path.read_bytes() != data:
                raise FileExistsError(path)
        else:
            with path.open("xb") as file:
                file.write(data)
print("Gitleaks Windows x64 v8.30.1 archive SHA-256 verified", DIGEST)
