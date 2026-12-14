import pytest

from conftest import PUBLIC_KEY
from permit_verify import Status, verify
from permit_verify.permit import FIELDS


def check(case, **overrides):
    arguments = {"public_key": PUBLIC_KEY, "device": case["device"], "now": case["now"], **overrides}
    return verify(case["permit"], case["sequence"], **arguments)


def test_valid_result_carries_the_permit(valid_case):
    result = check(valid_case)
    assert result.valid and result.reason == ""
    assert result.permit.id == valid_case["permit"]["id"]
    assert result.permit.ledger_seq == valid_case["permit"]["ledger_seq"]


SIGNED_CHANGES = {
    "id": "pmt_" + "f" * 32,
    "issuer": "phylaxus.com/log/inst_" + "0" * 16,
    "device": "bt-0099",
    "seq_hash": "f" * 64,
    "nbf": 0,
    "exp": 2**40,
    "ledger_seq": 0,
}


def test_every_signed_field_is_tested():
    assert set(SIGNED_CHANGES) == set(FIELDS)


@pytest.mark.parametrize(("field", "value"), SIGNED_CHANGES.items())
def test_changing_a_signed_field_invalidates_the_permit(valid_case, field, value):
    valid_case["permit"][field] = value
    result = check(valid_case, device=valid_case["permit"]["device"])
    assert result.status is Status.INVALID_SIGNATURE


def test_checks_run_in_a_fixed_order(valid_case):
    # Wrong device, wrong sequence and expired at once: the device check comes first.
    result = verify(
        valid_case["permit"], "ACGT", public_key=PUBLIC_KEY, device="bt-0043", now=valid_case["now"] + 10**6
    )
    assert result.status is Status.WRONG_DEVICE


def test_sequence_may_be_bytes(valid_case):
    assert check(dict(valid_case, sequence=valid_case["sequence"].encode())).valid


def test_leeway_widens_the_window(valid_case):
    expired_at = valid_case["permit"]["exp"]
    assert check(valid_case, now=expired_at, leeway=0).status is Status.EXPIRED
    assert check(valid_case, now=expired_at, leeway=1).valid


def test_now_defaults_to_the_system_clock(valid_case, monkeypatch):
    monkeypatch.setattr("time.time", lambda: valid_case["now"])
    assert verify(
        valid_case["permit"], valid_case["sequence"], public_key=PUBLIC_KEY, device=valid_case["device"]
    ).valid


def test_rejects_a_key_of_the_wrong_length(valid_case):
    with pytest.raises(ValueError):
        check(valid_case, public_key=PUBLIC_KEY[:31])
