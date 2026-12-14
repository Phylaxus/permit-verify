"""The permit document and the message its signature covers.

A permit is a JSON object with exactly these members::

    permit      "phylaxus-permit/1"
    id          "pmt_" and 32 lowercase hex digits; unique, used once
    issuer      origin of the issuing ledger, "phylaxus.com/log/inst_" and 16 hex digits
    device      the device it is for
    seq_hash    SHA-256 of the canonical sequence, 64 lowercase hex digits
    nbf, exp    validity window in Unix seconds: valid from nbf, until (not at) exp
    ledger_seq  position of the device.authorization_issued entry in the issuer's ledger
    signature   base64 Ed25519 signature over message()

The signed message is ASCII text: the format line, then one ``name value`` line
per member in the order of ``FIELDS``, each ending in a line feed.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Mapping, Union

FORMAT = "phylaxus-permit/1"
FIELDS = ("id", "issuer", "device", "seq_hash", "nbf", "exp", "ledger_seq")
ORIGIN_PREFIX = "phylaxus.com/log/"

_PATTERNS = {
    "id": re.compile(r"pmt_[0-9a-f]{32}"),
    "issuer": re.compile(r"phylaxus\.com/log/inst_[0-9a-f]{16}"),
    "device": re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}"),
    "seq_hash": re.compile(r"[0-9a-f]{64}"),
    "signature": re.compile(r"[A-Za-z0-9+/]{86}=="),
}
_MAX_INT = 2**63 - 1


class MalformedPermit(ValueError):
    """The input is not a well-formed phylaxus-permit/1 document."""


@dataclass(frozen=True)
class Permit:
    id: str
    issuer: str
    device: str
    seq_hash: str
    nbf: int
    exp: int
    ledger_seq: int
    signature: bytes

    @classmethod
    def parse(cls, document: Union[str, bytes, Mapping[str, Any]]) -> Permit:
        """Parse a permit from JSON text or an already decoded object."""
        if isinstance(document, (str, bytes)):
            try:
                document = json.loads(document, object_pairs_hook=_reject_duplicates)
            except ValueError as error:
                raise MalformedPermit(f"not valid JSON: {error}") from None
        if not isinstance(document, Mapping):
            raise MalformedPermit("a permit is a JSON object")

        expected = {"permit", "signature", *FIELDS}
        if set(document) != expected:
            missing, extra = expected - set(document), set(document) - expected
            raise MalformedPermit(_describe_members(missing, extra))
        if document["permit"] != FORMAT:
            raise MalformedPermit(f"unsupported format {document['permit']!r}")

        for name, pattern in _PATTERNS.items():
            value = document[name]
            if not isinstance(value, str) or not pattern.fullmatch(value):
                raise MalformedPermit(f"{name} is not well formed")
        for name in ("nbf", "exp", "ledger_seq"):
            value = document[name]
            if type(value) is not int or not 0 <= value <= _MAX_INT:
                raise MalformedPermit(f"{name} must be a non-negative integer")
        if document["nbf"] >= document["exp"]:
            raise MalformedPermit("nbf must be earlier than exp")

        return cls(
            **{name: document[name] for name in FIELDS},
            signature=base64.b64decode(document["signature"]),
        )

    def message(self) -> bytes:
        """The bytes the signature covers."""
        lines = [FORMAT] + [f"{name} {getattr(self, name)}" for name in FIELDS]
        return ("\n".join(lines) + "\n").encode("ascii")


def issuer_for_key(public_key: bytes) -> str:
    """The ledger origin a public key signs as."""
    return f"{ORIGIN_PREFIX}inst_{hashlib.sha256(public_key).hexdigest()[:16]}"


def _reject_duplicates(pairs: list) -> dict:
    keys = [key for key, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate member")
    return dict(pairs)


def _describe_members(missing: set, extra: set) -> str:
    parts = []
    if missing:
        parts.append("missing " + ", ".join(sorted(missing)))
    if extra:
        parts.append("unexpected " + ", ".join(sorted(extra)))
    return "; ".join(parts)
