from __future__ import annotations

import base64
import copy
import json
from pathlib import Path

import pytest

VECTORS = json.loads(
    (Path(__file__).resolve().parents[1] / "vectors" / "v1.json").read_text(encoding="utf-8")
)
CASES = {case["name"]: case for case in VECTORS["cases"]}
PUBLIC_KEY = base64.b64decode(VECTORS["public_key"])


@pytest.fixture
def valid_case() -> dict:
    """The valid vector; safe to modify."""
    return copy.deepcopy(CASES["valid"])
