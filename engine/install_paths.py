"""Resolve installed paths from the private interpreter, or use development defaults."""
import os
from pathlib import Path
import sys

BUNDLE = Path(__file__).resolve().parents[1]
INSTALLED = Path(sys.base_prefix) == BUNDLE / "python" and BUNDLE.parent.name == "releases"
LOCAL = Path(os.environ["LOCALAPPDATA"])
TOOLS = BUNDLE / "workers" if INSTALLED else LOCAL / "AIRLOCK-Tools-v1"
RESOURCES = BUNDLE / "resources" if INSTALLED else TOOLS
DATA = LOCAL / ("AIRLOCK-Launchpad" if INSTALLED else "AIRLOCK")
