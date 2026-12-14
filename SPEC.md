# Synthesis permit, version 1

Identifier: `phylaxus-permit/1`
Test vectors: [`vectors/v1.json`](vectors/v1.json)

The key words MUST, MUST NOT, SHOULD and MAY are used as described in RFC 2119.

## 1. Purpose

A permit lets one benchtop device synthesize one sequence during a short
window. The screening engine issues it after the sequence has been screened
CLEAR and records the issuance in its audit ledger. The device checks the
permit offline before it starts and refuses the job unless every check passes.

## 2. Document

A permit is a UTF-8 JSON object with exactly these members. A member that is
missing, duplicated or not listed makes the permit malformed.

| Member | Type | Constraint |
| --- | --- | --- |
| `permit` | string | `phylaxus-permit/1` |
| `id` | string | `pmt_` followed by 32 lowercase hex digits; unique per permit |
| `issuer` | string | `phylaxus.com/log/inst_` followed by 16 lowercase hex digits |
| `device` | string | 1 to 64 characters from `A-Z a-z 0-9 . _ : -`, starting with a letter or digit |
| `seq_hash` | string | 64 lowercase hex digits (section 4) |
| `nbf` | integer | Unix seconds; the permit is valid from this time |
| `exp` | integer | Unix seconds, greater than `nbf`; the permit is valid until, not at, this time |
| `ledger_seq` | integer | Position of the issuance entry in the issuer's ledger |
| `signature` | string | Base64 (with padding) of a 64-byte Ed25519 signature (section 3) |

Integers are between 0 and 2^63 - 1. JSON `true` and `false` are not integers.

## 3. Signature

The signature is an Ed25519 signature (RFC 8032) by the issuing ledger's key
over the following ASCII text, with a line feed after every line:

```
phylaxus-permit/1
id <id>
issuer <issuer>
device <device>
seq_hash <seq_hash>
nbf <nbf>
exp <exp>
ledger_seq <ledger_seq>
```

Integers are written in decimal without leading zeros or a sign. Every value is
covered, so the JSON may be re-encoded freely in transport.

`issuer` is `phylaxus.com/log/inst_` followed by the first 16 hex digits of
SHA-256 over the issuer's 32-byte public key. The issuer signs no other
message that begins with the line `phylaxus-permit/1`.

## 4. Sequence hash

```
canonical = the ASCII letters of the sequence, uppercased; every other character removed
seq_hash  = lowercase_hex(SHA-256(canonical))
```

Case, whitespace, line breaks, digits and gap characters do not affect the
hash. A sequence that contains any non-ASCII character has no hash; the issuer
does not issue permits for such input. A FASTA header line is not part of the
sequence and MUST be removed before hashing.

## 5. Verification

A device verifies a permit with these inputs:

- the permit;
- the sequence queued for synthesis;
- the issuer public key pinned on the device;
- the device's own id;
- the current time from the device clock;
- the clock leeway L, in seconds (default 60);
- the ids of permits the device has already used.

The checks run in this order. The first that fails decides the status:

| # | Check | Status on failure |
| --- | --- | --- |
| 1 | The permit conforms to section 2 | `MALFORMED` |
| 2 | `issuer` is the origin of the pinned key, and the signature verifies under it | `INVALID_SIGNATURE` |
| 3 | `device` equals the device's id | `WRONG_DEVICE` |
| 4 | The hash of the queued sequence equals `seq_hash` | `SEQUENCE_MISMATCH` |
| 5 | now >= `nbf` - L | `NOT_YET_VALID` |
| 6 | now < `exp` + L | `EXPIRED` |
| 7 | `id` is not among the used ids | `REPLAYED` |

If every check passes the status is `VALID`. A device MUST NOT synthesize
unless the status is `VALID`.

## 6. Device obligations

- Pin the issuer public key in storage that the operator cannot change
  without the manufacturer's authorization.
- Before synthesis starts, add the permit `id` to persistent storage of used
  ids. Keep each id at least until `exp` + L has passed.
- If the store of used ids is lost, refuse every permit whose `nbf` is
  earlier than the time of the loss.
- Keep the clock synchronized whenever the device is online. A device with no
  trustworthy time MUST NOT report `VALID`.
- Report each run to the issuer, with the permit id, when the device is next
  online.

## 7. Test vectors

[`vectors/v1.json`](vectors/v1.json) contains permits issued by the Phylaxus
engine with a throwaway key, together with the inputs and the expected status
for each case. The file also gives the exact signed message of the valid
permit. An implementation conforms when it produces the expected status for
every case.

## 8. Security considerations

- **Key compromise.** Whoever holds the issuer key can issue permits. The
  issuer keeps it on the engine host or in an HSM. After a rotation, devices
  need the new public key before they accept new permits.
- **Clock.** A device whose clock can be set back can be made to accept an
  expired permit once. Replay protection still holds while the used-id store
  is intact.
- **Scope.** A permit covers one sequence for one device. It says nothing about
  any other sequence, and it does not replace screening at the issuer.
- **Privacy.** A permit carries a hash of the sequence, never the sequence.
  A party who can guess the sequence can confirm the guess.

## 9. Versioning

The `permit` member names the version. Any change to the members or to the
signed message is a new version. Verifiers MUST report `MALFORMED` for a
version they do not implement.
