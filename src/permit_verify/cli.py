"""``permit-verify``: check a permit against a sequence file, as a device would.

Exit status: 0 when the permit is valid, 1 when it is not, 2 when an input
cannot be read or the arguments are wrong.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .verify import DEFAULT_LEEWAY, verify

EXIT_VALID = 0
EXIT_INVALID = 1
EXIT_INPUT = 2


class InputError(Exception):
    pass


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="permit-verify",
        description="Verify a Phylaxus synthesis permit offline.",
    )
    parser.add_argument("permit", metavar="PERMIT", help="permit JSON file, or - for standard input")
    parser.add_argument("--sequence", required=True, metavar="FILE", help="the sequence queued for synthesis")
    parser.add_argument(
        "--key", required=True, metavar="BASE64", help="Ed25519 public key of the issuing ledger"
    )
    parser.add_argument("--device", required=True, metavar="ID", help="id of the device that will synthesize")
    parser.add_argument(
        "--now", type=int, metavar="UNIX", help="time to check against (default: system clock)"
    )
    parser.add_argument(
        "--leeway", type=int, default=DEFAULT_LEEWAY, metavar="SECONDS", help="tolerated clock difference"
    )
    parser.add_argument("--used", metavar="FILE", help="ids of permits already used, one per line")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    try:
        result = verify(
            _read(args.permit),
            _read_sequence(args.sequence),
            public_key=_decode_key(args.key),
            device=args.device,
            now=args.now,
            leeway=args.leeway,
            used=set(_read(args.used).split()) if args.used else (),
        )
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_INPUT

    permit = result.permit
    if args.json:
        print(
            json.dumps(
                {
                    "status": result.status.value,
                    "reason": result.reason,
                    "id": permit.id if permit else None,
                    "ledger_seq": permit.ledger_seq if permit else None,
                }
            )
        )
    elif result.valid:
        print(
            f"VALID  {permit.id}  device {permit.device}, until {permit.exp}, ledger seq {permit.ledger_seq}"
        )
    else:
        print(f"{result.status}  {result.reason}")
    return EXIT_VALID if result.valid else EXIT_INVALID


def _read(path: str) -> str:
    try:
        return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise InputError(f"cannot read {path}: {error}") from None


def _read_sequence(path: str) -> str:
    """The residues in a plain or single-record FASTA file."""
    lines = _read(path).splitlines()
    if lines and lines[0].startswith(">"):
        lines = lines[1:]
    if any(line.startswith(">") for line in lines):
        raise InputError(f"{path} holds more than one sequence; a permit covers one")
    return "".join(lines)


def _decode_key(value: str) -> bytes:
    try:
        key = base64.b64decode(value, validate=True)
    except binascii.Error:
        raise InputError("--key is not valid base64") from None
    if len(key) != 32:
        raise InputError(f"--key must be a 32-byte Ed25519 public key, got {len(key)} bytes")
    return key


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
