"""The sequence hash a permit is bound to.

The issuing engine and every verifier must agree on it byte for byte:

    canonical = the ASCII letters of the sequence, uppercased; everything else dropped
    hash      = lowercase hex SHA-256 of canonical

Whitespace, line breaks, digits and gap characters therefore do not change the
hash, and case does not matter. A sequence with any non-ASCII character has no
hash: the engine refuses to issue a permit for one.
"""

from __future__ import annotations

import hashlib
from typing import Union


def canonical_sequence(sequence: Union[str, bytes]) -> str:
    """The canonical form of ``sequence``. Raises ``ValueError`` on non-ASCII input."""
    text = sequence.decode("ascii") if isinstance(sequence, bytes) else sequence
    if not text.isascii():
        raise ValueError("the sequence contains non-ASCII characters")
    return "".join(char for char in text if char.isalpha()).upper()


def sequence_hash(sequence: Union[str, bytes]) -> str:
    """Lowercase hex SHA-256 of the canonical sequence."""
    return hashlib.sha256(canonical_sequence(sequence).encode("ascii")).hexdigest()
