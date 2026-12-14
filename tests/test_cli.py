import json

import pytest

from conftest import CASES, VECTORS
from permit_verify.cli import EXIT_INPUT, EXIT_INVALID, EXIT_VALID, main

KEY = VECTORS["public_key"]


@pytest.fixture
def files(tmp_path):
    case = CASES["valid"]
    permit = tmp_path / "permit.json"
    permit.write_text(json.dumps(case["permit"]))
    sequence = tmp_path / "queued.fasta"
    sequence.write_text(">queued job\n" + case["sequence"] + "\n")
    return permit, sequence, case


def run(files, *extra):
    permit, sequence, case = files
    return main(
        [
            str(permit),
            "--sequence",
            str(sequence),
            "--key",
            KEY,
            "--device",
            case["device"],
            "--now",
            str(case["now"]),
            *extra,
        ]
    )


def test_valid_permit(files, capsys):
    assert run(files) == EXIT_VALID
    assert capsys.readouterr().out.startswith(f"VALID  {files[2]['permit']['id']}  device bt-0042")


def test_used_permit_is_refused(files, tmp_path, capsys):
    used = tmp_path / "used.txt"
    used.write_text(files[2]["permit"]["id"] + "\n")
    assert run(files, "--used", str(used)) == EXIT_INVALID
    assert capsys.readouterr().out.startswith("REPLAYED  ")


def test_json_output(files, capsys):
    assert run(files, "--now", str(files[2]["permit"]["exp"] + 60), "--json") == EXIT_INVALID
    assert json.loads(capsys.readouterr().out) == {
        "status": "EXPIRED",
        "reason": f"expired at {files[2]['permit']['exp']}",
        "id": files[2]["permit"]["id"],
        "ledger_seq": files[2]["permit"]["ledger_seq"],
    }


def test_more_than_one_sequence_is_an_input_error(files, capsys):
    files[1].write_text(">a\nACGT\n>b\nACGT\n")
    assert run(files) == EXIT_INPUT
    assert "more than one sequence" in capsys.readouterr().err


@pytest.mark.parametrize("key", ["not base64!", "AAAA"])
def test_bad_key_is_an_input_error(files, key):
    permit, sequence, _ = files
    assert main([str(permit), "--sequence", str(sequence), "--key", key, "--device", "bt-0042"]) == EXIT_INPUT


def test_missing_file_is_an_input_error(files, tmp_path):
    permit, _, _ = files
    missing = str(tmp_path / "missing")
    assert main([str(permit), "--sequence", missing, "--key", KEY, "--device", "bt-0042"]) == EXIT_INPUT
