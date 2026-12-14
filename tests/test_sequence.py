import hashlib

import pytest

from permit_verify import canonical_sequence, sequence_hash


@pytest.mark.parametrize(
    "text",
    [
        "ACGTACGT",
        "acgtacgt",
        "ACGT ACGT",
        "ACGT\nACGT\n",
        "ACGT\r\nACGT",
        "1 ACGT 5 ACGT",
        "ACGT-ACGT",
        "ACGT.ACGT*",
    ],
)
def test_formatting_does_not_change_the_hash(text):
    assert canonical_sequence(text) == "ACGTACGT"
    assert sequence_hash(text) == hashlib.sha256(b"ACGTACGT").hexdigest()


def test_bytes_and_text_agree():
    assert sequence_hash(b"acgt\n") == sequence_hash("ACGT")


@pytest.mark.parametrize("text", ["ACGTé", "ACGTß", b"ACGT\xc3\xa9"])
def test_non_ascii_input_has_no_hash(text):
    with pytest.raises(ValueError):
        sequence_hash(text)


def test_empty_sequence():
    assert sequence_hash("") == hashlib.sha256(b"").hexdigest()
