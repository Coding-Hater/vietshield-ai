import socket

import pytest

from evaluate_urls import evaluate, run


def test_offline_evaluation_accounts_for_invalid_inputs(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Không được truy vấn mạng")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket, "socket", forbidden)
    base = dict(channel="url", label="benign", tier="silver", is_llm="0", url="example.invalid")
    result = evaluate([
        base, dict(base, tier="gold", label="phishing", url="http://192.0.2.1"),
        dict(base, url="http://example.invalid"), dict(base, url=""),
        dict(base, tier="bronze"), dict(base, channel="social"),
    ])
    assert result["rows"] == 6
    assert result["excluded"] == {"bronze": 1, "other_channel": 1}
    assert result["combined"]["matrix"] == [[1, 1], [0, 1]]
    assert result["combined"]["risk_counts"]["rejected"] == [1, 0]
    assert result["combined"]["precision"] == .5
    assert result["combined"]["recall"] == 1
    assert result["by_tier"]["silver"]["recall"] is None


def test_corrupted_archive_is_rejected(tmp_path):
    path = tmp_path / "data.zip"
    path.write_bytes(b"invalid")
    with pytest.raises(ValueError, match="SHA-256"):
        run(path)
