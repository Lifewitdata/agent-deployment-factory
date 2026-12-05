"""Shared setup for the tests."""

import os
import sys
from pathlib import Path

os.environ.setdefault("FACTORY_API_KEY", "test-key-123")
os.environ.setdefault("CLIENT_PACK", "data/bluebird-travel")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
