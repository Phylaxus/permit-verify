"""Permit verification.

``verify`` runs the checks in a fixed order and reports the first that fails,
so the same inputs always give the same status:

=====================  =======================================================
``MALFORMED``          the permit is not a well-formed phylaxus-permit/1 document
``INVALID_SIGNATURE``  it was not signed by the ledger whose key the device trusts
``WRONG_DEVICE``       it was issued to another device
``SEQUENCE_MISMATCH``  it covers a different sequence than the one queued
``NOT_YET_VALID``      the device clock is before ``nbf``
``EXPIRED``            the device clock is at or after ``exp``
``REPLAYED``           its id is among the ids the device has already used
``VALID``              every check passed
=====================  =======================================================
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Container, Mapping, Optional, Union

from . import _ed25519
from .permit import MalformedPermit, Permit, issuer_for_key
from .sequence import sequence_hash

DEFAULT_LEEWAY = 60
"""Seconds of clock difference tolerated between issuer and device."""


class Status(str, Enum):
    VALID = "VALID"
    MALFORMED = "MALFORMED"
    INVALID_SIGNATURE = "INVALID_SIGNATURE"
    WRONG_DEVICE = "WRONG_DEVICE"
    SEQUENCE_MISMATCH = "SEQUENCE_MISMATCH"
    NOT_YET_VALID = "NOT_YET_VALID"
    EXPIRED = "EXPIRED"
    REPLAYED = "REPLAYED"

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class Result:
    status: Status
    reason: str = ""
    permit: Optional[Permit] = None
    """The parsed permit, whenever it was well formed."""

    @property
    def valid(self) -> bool:
        return self.status is Status.VALID


def verify(
    permit: Union[str, bytes, Mapping[str, Any]],
    sequence: Union[str, bytes],
    *,
    public_key: bytes,
    device: str,
    now: Optional[float] = None,
    leeway: int = DEFAULT_LEEWAY,
    used: Container[str] = (),
) -> Result:
    """Decide whether ``permit`` lets ``device`` synthesize ``sequence`` at ``now``.

    ``public_key`` is the 32-byte Ed25519 key of the issuing ledger, pinned on
    the device. ``now`` defaults to the system clock. ``used`` holds the ids of
    permits the device has already consumed; keep each id until its permit
    expires, and add it before the synthesis starts.
    """
    if len(public_key) != 32:
        raise ValueError("public_key must be a 32-byte Ed25519 public key")

    try:
        parsed = Permit.parse(permit)
    except MalformedPermit as error:
        return Result(Status.MALFORMED, str(error))

    if parsed.issuer != issuer_for_key(public_key):
        return Result(Status.INVALID_SIGNATURE, f"issued by {parsed.issuer}, not the trusted ledger", parsed)
    if not _ed25519.verify(public_key, parsed.message(), parsed.signature):
        return Result(Status.INVALID_SIGNATURE, "the signature does not verify", parsed)
    if parsed.device != device:
        return Result(Status.WRONG_DEVICE, f"issued to {parsed.device}", parsed)
    try:
        if sequence_hash(sequence) != parsed.seq_hash:
            return Result(Status.SEQUENCE_MISMATCH, "issued for a different sequence", parsed)
    except ValueError as error:
        return Result(Status.SEQUENCE_MISMATCH, str(error), parsed)

    clock = time.time() if now is None else now
    if clock < parsed.nbf - leeway:
        return Result(Status.NOT_YET_VALID, f"valid from {parsed.nbf}", parsed)
    if clock >= parsed.exp + leeway:
        return Result(Status.EXPIRED, f"expired at {parsed.exp}", parsed)
    if parsed.id in used:
        return Result(Status.REPLAYED, f"{parsed.id} was already used", parsed)
    return Result(Status.VALID, permit=parsed)
