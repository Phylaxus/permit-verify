# permit-verify

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25200154.svg)](https://doi.org/10.5281/zenodo.25200154)
[![PyPI](https://img.shields.io/pypi/v/phylaxus-permit-verify)](https://pypi.org/project/phylaxus-permit-verify/)

Part of the open formats published by [Phylaxus](https://phylaxus.com/open-source/).

Offline verifier for Phylaxus synthesis permits.

A benchtop synthesizer cannot screen sequences itself, and it may be offline
when it runs. When the Phylaxus engine screens a sequence CLEAR for a device,
it issues a permit: a small signed document that lets that one device
synthesize that one sequence during a short window. The device checks the
permit before it starts. `permit-verify` is that check.

- **No network.** Verification needs the permit, the queued sequence, the
  device clock and a pinned public key.
- **No dependencies.** Pure Python 3.10+, standard library only, with its own
  RFC 8032 Ed25519 verifier. Small enough to read in one sitting and port to
  firmware.
- **Deterministic.** The checks run in a fixed order and return one of eight
  statuses.

| | |
| --- | --- |
| [`SPEC.md`](https://github.com/Phylaxus/permit-verify/blob/main/SPEC.md) | The permit format, the signed message, the sequence hash, and the verification procedure. |
| [`vectors/v1.json`](https://github.com/Phylaxus/permit-verify/blob/main/vectors/v1.json) | Permits issued by the Phylaxus engine, with the expected status for each case. |
| [`src/permit_verify/`](https://github.com/Phylaxus/permit-verify/tree/main/src/permit_verify) | Reference implementation and the `permit-verify` command. |

## Use it on a device

```python
from permit_verify import verify

result = verify(
    permit_json,  # the permit as received, text or parsed JSON
    queued_sequence,  # what the device is about to synthesize
    public_key=PINNED_LEDGER_KEY,
    device=DEVICE_ID,
    used=used_permit_ids,  # ids this device has already consumed
)
if not result.valid:
    refuse_job(result.status, result.reason)
else:
    used_permit_ids.add(result.permit.id)  # persist before starting
    start_synthesis()
```

| Status | Meaning |
| --- | --- |
| `VALID` | Every check passed. |
| `MALFORMED` | Not a well-formed `phylaxus-permit/1` document. |
| `INVALID_SIGNATURE` | Not signed by the ledger whose key the device trusts, or altered after signing. |
| `WRONG_DEVICE` | Issued to another device. |
| `SEQUENCE_MISMATCH` | Issued for a different sequence than the one queued. |
| `NOT_YET_VALID` | The device clock is before the permit's start. |
| `EXPIRED` | The device clock is past the permit's end. |
| `REPLAYED` | The device has already used this permit. |

A clock difference of up to 60 seconds is tolerated by default (`leeway`).
SPEC.md section 6 lists what the device itself must do: pin the key, persist
used ids, keep time.

## Use it from the command line

```bash
pipx install phylaxus-permit-verify
```

```console
$ permit-verify examples/permit.json --sequence examples/job.fasta \
                --key "$(cat examples/ledger-key.txt)" --device bt-0042 --now 1804083381
VALID  pmt_1953af59a4790edeb11c1bb4df33cb84  device bt-0042, until 1804086381, ledger seq 41

$ permit-verify examples/permit.json --sequence examples/job.fasta \
                --key "$(cat examples/ledger-key.txt)" --device bt-0043 --now 1804083381
WRONG_DEVICE  issued to bt-0042
```

The sequence file may be plain or a single FASTA record. `--used FILE` takes
ids already consumed, one per line; `--json` prints the result as JSON. Exit
status is 0 for `VALID`, 1 for any other status, and 2 when an input cannot be
read.

## Porting

An implementation in another language conforms when it returns the expected
status for every case in `vectors/v1.json`. The file includes the exact
signed message of the valid permit, which is the usual place for a port to
go wrong.

## Where permits come from

The Phylaxus engine issues permits through `POST /v1/permits` and records each
issuance in its audit ledger. The permit's `ledger_seq` points at that entry,
and [audit-verify](https://github.com/Phylaxus/audit-verify) proves the entry
has not been altered since. Permits are signed with the ledger key, so devices
pin the same public key auditors use.

## Development

```bash
pip install -e ".[test]"
pytest
```

## Citation

Cite this software as:

> Soliman, Z. (2026). *permit-verify* (Version 1.0.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.25200155

`https://doi.org/10.5281/zenodo.25200154` always resolves to the latest release.
The format and its verification are described in:

> Soliman, Z. (2026). *Verifiable Nucleic Acid Synthesis Screening Without Sequence Egress: Offline Synthesis Permits and Tamper-Evident Audit Ledgers*. Technical report, version 1.0. Zenodo. https://doi.org/10.5281/zenodo.25198153

`CITATION.cff` holds the same metadata in machine-readable form.

## License

MIT
