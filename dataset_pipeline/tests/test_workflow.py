import os
import subprocess
import sys

import pytest

from dataset_pipeline.__main__ import main
from dataset_pipeline.workflow import INTAKE_FIELDS, SOURCE_FIELDS, resolve_labels, sanitize


def write_text(folder, name, value):
    (folder / name).write_text(value, encoding="utf-8")


def test_sanitize_rejects_header_only_intake_and_writes_nothing(tmp_path):
    write_text(tmp_path, "intake.csv", ",".join(INTAKE_FIELDS) + "\n")
    write_text(tmp_path, "source_register.csv", ",".join(SOURCE_FIELDS) + "\n")

    with pytest.raises(ValueError, match="chưa có dữ liệu tin nhắn thật"):
        sanitize(tmp_path)

    assert not (tmp_path / "review_queue.csv").exists()


def test_resolves_two_independent_annotations_without_using_message_text(tmp_path):
    write_text(tmp_path, "labels_a.csv", "message_id,label\nA,uncertain\nB,legitimate\nC,scam\n")
    write_text(tmp_path, "labels_b.csv", "message_id,label\nA,uncertain\nB,legitimate\nC,legitimate\n")

    with pytest.raises(ValueError, match="bất đồng hoặc uncertain"):
        resolve_labels(tmp_path, {"A", "B", "C"})

    write_text(tmp_path, "adjudication.csv", "message_id,label,reason\nA,exclude,review\nC,scam,review\n")
    labels, summary = resolve_labels(tmp_path, {"A", "B", "C"})

    assert labels == {"A": "exclude", "B": "legitimate", "C": "scam"}
    assert summary["independent_pairs"] == 3
    assert summary["exact_agreements_before_adjudication"] == 2
    assert summary["adjudicated"] == 2


def test_cli_reports_missing_input_without_a_traceback(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["dataset_pipeline", "sanitize", "--workspace", str(tmp_path)])

    assert main() == 1
    assert "source_register.csv" in capsys.readouterr().err
    assert not (tmp_path / "review_queue.csv").exists()


def test_cli_help_writes_vietnamese_under_legacy_code_page():
    result = subprocess.run(
        [sys.executable, "-m", "dataset_pipeline", "--help"],
        env={**os.environ, "PYTHONIOENCODING": "cp1258"},
        capture_output=True,
        encoding="utf-8",
        check=True,
    )

    assert "Chuẩn bị dữ liệu tin nhắn" in result.stdout
