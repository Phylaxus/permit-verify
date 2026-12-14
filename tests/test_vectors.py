import pytest

from conftest import PUBLIC_KEY, VECTORS
from permit_verify import Permit, verify


@pytest.mark.parametrize("case", VECTORS["cases"], ids=lambda case: case["name"])
def test_vector(case):
    result = verify(
        case["permit"],
        case["sequence"],
        public_key=PUBLIC_KEY,
        device=case["device"],
        now=case["now"],
        leeway=VECTORS["leeway"],
        used=set(case["used"]),
    )
    assert result.status == case["status"], result.reason


def test_signed_message_matches_the_issuer():
    permit = Permit.parse(VECTORS["cases"][0]["permit"])
    assert permit.message().decode() == VECTORS["signed_message_of_valid"]


def test_vectors_cover_every_status():
    from permit_verify import Status

    assert {case["status"] for case in VECTORS["cases"]} == {status.value for status in Status}
