"""Chỉ dùng token kỹ thuật trong tmp_path. Không tạo dữ liệu hay số liệu nghiên cứu."""
import json
import socket
from copy import deepcopy
from datetime import date, timedelta

import pytest
from sklearn.metrics import cohen_kappa_score

from dataset_pipeline import field as cli
from dataset_pipeline import field_sms as sms


def add(study, text, campaign=""):
    receipt = sms.register(study, text, "other", "unknown", recipient=True, approved=True)
    sms.review(study, sms.fingerprint(receipt), "approve", campaign)
    return receipt


def answers(study, left="uncertain", right="legitimate"):
    result = {}
    for slot, name, choice in (("a", "R101", left), ("b", "R102", right)):
        form = sms.packet(study, slot)
        result[slot] = sms.response(form, name, {t["id"]: choice for t in form["tasks"]}, True)
    return result


def feed(monkeypatch, *steps):
    iterator = iter(steps)
    monkeypatch.setattr("builtins.input", lambda prompt: next(iterator))


@pytest.fixture
def wave(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "ROOT", tmp_path.resolve())
    monkeypatch.setattr(cli, "private_terminal", lambda: None)
    assert cli.main(["init", "batch", "--days", "3"]) == 0
    return cli.ROOT / "batch"


def test_collection_requires_two_explicit_confirmations_and_saves_no_raw(wave, monkeypatch, capsys):
    before = (wave / cli.STATE).read_bytes()
    monkeypatch.setattr(cli, "hidden", lambda _: pytest.fail("Đọc trước đồng ý"))
    feed(monkeypatch, "")
    assert cli.main(["collect", "batch"]) == 0
    raw = "ký hiệu 0123456789 abc@example.org https://example.invalid/token"
    monkeypatch.setattr(cli, "hidden", lambda _: raw)
    feed(monkeypatch, "DONG Y", "KHONG")
    assert cli.main(["collect", "batch"]) == 0
    assert (wave / cli.STATE).read_bytes() == before
    feed(monkeypatch, "DONG Y", "DA RA", "personal", "recognized", "KHONG")
    assert cli.main(["collect", "batch"]) == 0
    assert (wave / cli.STATE).read_bytes() == before
    feed(monkeypatch, "DONG Y", "DA RA", "personal", "recognized", "LUU")
    assert cli.main(["collect", "batch"]) == 0
    output = capsys.readouterr()
    record = next(iter(cli.load_study(wave)["records"].values()))
    assert record["privacy"] == "pending" and record["recipient"] and record["approved"]
    public = (wave / cli.STATE).read_text("utf8") + output.out + output.err
    for secret in ("0123456789", "example.org", "example.invalid", "/token"):
        assert secret not in public
    assert "[URL]" in record["text"] and "[EMAIL]" in record["text"]
    receipt = output.out.split()[-1]
    assert sms.fingerprint(receipt) in cli.load_study(wave)["records"]
    assert receipt not in (wave / cli.STATE).read_text("utf8")
    assert cli.main(["assign", "batch"]) == 1
    assert not (wave / "a.vsms.json").exists()


@pytest.mark.parametrize("first,second", [(True, False), (False, True), ("yes", True), (True, 1)])
def test_no_implicit_consent(first, second):
    study = sms.new_study("wave")
    with pytest.raises(sms.FieldError):
        sms.register(study, "ký hiệu", "other", "unknown", recipient=first, approved=second)
    assert not study["records"]


def test_private_terminal_required(monkeypatch):
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: False)
    with pytest.raises(sms.FieldError):
        cli.private_terminal()


def test_passive_mask_and_residuals(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Không được phép truy cập mạng")

    for name in ("getaddrinfo", "gethostbyname", "create_connection", "socket"):
        monkeypatch.setattr(socket, name, forbidden)
    text = sms.masked("ký hiệu Nguyễn Văn A OTP 986741 hxxps : // example[.]invalid/abc １２３4")
    for value in ("Nguyễn", "Văn", "986741", "example", "invalid", "1234"):
        assert value not in text
    assert "[URL]" in text
    with pytest.raises(sms.FieldError):
        sms.masked("[TEN] 12345678")
    with pytest.raises(sms.FieldError):
        sms.register(sms.new_study("batch"), "token thử 1234", "other", "unknown",
                     recipient=True, approved=True)


def test_review_excludes_and_consent_binding_detects_change():
    study = sms.new_study("wave")
    token = sms.register(study, "kiểm thử", "public", "unknown", recipient=True, approved=True)
    key = sms.fingerprint(token)
    sms.review(study, key, "exclude")
    assert key not in study["records"]
    with pytest.raises(sms.FieldError):
        sms.assign(study)
    token = add(study, "mã kiểm thử")
    study["records"][sms.fingerprint(token)]["text"] = "thay đổi"
    with pytest.raises(sms.FieldError):
        sms.assign(study)


def test_packets_are_separate_minimal_and_bind_responses():
    study = sms.new_study("wave")
    for text in ("ký hiệu", "bộ mẫu", "mã thử"):
        add(study, text, "C123")
    sms.assign(study)
    a, b = (sms.packet(study, slot) for slot in sms.SLOTS)
    assert set(a) == set(b) == {"version", "until", "slot", "tasks"}
    assert not sms.check_packet(a) & sms.check_packet(b)
    assert [t["text"] for t in a["tasks"]] != [t["text"] for t in b["tasks"]]
    assert all(set(item) == {"text", "id"} for item in a["tasks"] + b["tasks"])
    replies = answers(study)
    assert "text" not in json.dumps(replies)
    with pytest.raises(sms.FieldError):
        sms.response(a, "R001", replies["a"]["labels"], False)
    with pytest.raises(sms.FieldError):
        sms.pair(study, {"a": replies["a"]})
    for field, change in (("rater", "R101"), ("labels", replies["a"]["labels"]),
                          ("labels", {}), ("packet_sha256", "0" * 64),
                          ("independent", False), ("extra", "fail")):
        invalid = deepcopy(replies)
        invalid["b"][field] = change
        with pytest.raises(sms.FieldError):
            sms.pair(study, invalid)
        assert "paired" not in study
    sms.pair(study, replies)
    with pytest.raises(sms.FieldError):
        sms.pair(study, replies)
    with pytest.raises(sms.FieldError):
        sms.candidates(study)
    first = next(iter(study["paired"]["votes"]))
    study["paired"]["votes"][first][0] = "scam"
    with pytest.raises(sms.FieldError):
        sms.votes(study)


def test_agreement_includes_uncertain_before_resolution():
    left = ["scam", "scam", "uncertain", "legitimate", "legitimate"]
    right = ["legitimate", "scam", "uncertain", "uncertain", "legitimate"]
    stats = sms.agreement(dict(enumerate(zip(left, right, strict=True))))
    assert stats["exact"] == 3 and stats["uncertain_pairs"] == 2
    assert stats["cohen_kappa"] == pytest.approx(cohen_kappa_score(left, right))
    assert sms.agreement({0: ["scam", "scam"]})["cohen_kappa"] is None
    assert sms.agreement({})["fraction"] is None


def test_checked_evidence_even_after_agreement_and_group_conflict():
    study = sms.new_study("batch")
    for text in ("kỹ thuật", "đoạn kiểm tra"):
        add(study, text, "C001")
    sms.assign(study)
    sms.pair(study, answers(study, "uncertain", "uncertain"))
    first, second = study["records"]
    with pytest.raises(sms.FieldError):
        sms.adjudicate(study, first, "scam", "insufficient")
    with pytest.raises(sms.FieldError):
        sms.check_decision(["legitimate", "legitimate"], "scam", "issuer_denied")
    sms.adjudicate(study, first, "legitimate", "recipient_confirmed_event")
    sms.adjudicate(study, second, "scam", "issuer_denied")
    with pytest.raises(sms.FieldError, match="mâu thuẫn"):
        sms.candidates(study)


def test_uncertain_and_advertising_never_silently_become_scam():
    study = sms.new_study("batch")
    for text in ("mã nội bộ", "ma noi bo", "bản thử", "phần thử"):
        add(study, text)
    sms.assign(study)
    sms.pair(study, answers(study))
    for k, reason in zip(study["records"], ("issuer_denied", "issuer_denied", "advertising",
                                           "insufficient"), strict=True):
        sms.adjudicate(study, k, sms.EVIDENCE[reason], reason)
    result = sms.candidates(study)
    assert result["redundant"] == 1
    assert result["excluded_after_review"] == 2 and result["labels"] == {"scam": 1}
    assert not result["prior_overlap_checked"]
    assert not result["training_allowed"] and not result["colab_allowed"]
    assert result["rows_sha256"] == sms.fingerprint(result["rows"])
    assert set(result["rows"][0]) == {"text", "label", "group_id"}


def test_cli_roundtrip_and_revocation_after_export(wave, monkeypatch):
    study = cli.load_study(wave)
    receipt = sms.register(study, "token kiểm tra", "personal", "recognized",
                           recipient=True, approved=True)
    add(study, "nhóm kỹ thuật")
    cli.persist(wave, study)
    feed(monkeypatch, "approve", "")
    assert cli.main(["review", "batch"]) == 0
    assert cli.main(["assign", "batch"]) == 0
    assert cli.main(["pair", "batch"]) == 1
    old = {}
    for slot, reviewer in zip(sms.SLOTS, ("R010", "R011"), strict=True):
        feed(monkeypatch, reviewer, "legitimate", "legitimate", "DOC LAP")
        assert cli.main(["label", str(wave / f"{slot}.vsms.json")]) == 0
        old[slot] = cli.read(wave / f"{slot}.answers.vsms.json")
    assert cli.main(["pair", "batch"]) == 0
    assert cli.main(["export", "batch"]) == 1
    feed(monkeypatch, "legitimate", "recipient_confirmed_event", "legitimate", "issuer_confirmed")
    assert cli.main(["resolve", "batch"]) == 0
    assert cli.main(["export", "batch"]) == 0
    assert cli.main(["export", "batch"]) == 1
    bundle = cli.read(wave / cli.OUTPUT)
    assert bundle["agreement"]["pairs"] == 2
    assert cli.main(["status", "batch"]) == 0
    bundle["rows"][0]["label"] = "scam"
    cli.save(wave / cli.OUTPUT, bundle, replace=True)
    assert cli.main(["status", "batch"]) == 1
    monkeypatch.setattr(cli, "hidden", lambda _: "wrong")
    assert cli.main(["withdraw", "batch"]) == 1
    assert (wave / cli.OUTPUT).exists()
    monkeypatch.setattr(cli, "hidden", lambda _: receipt)
    assert cli.main(["withdraw", "batch"]) == 0
    assert set(wave.iterdir()) == {wave / cli.STATE}
    remaining = cli.load_study(wave)
    assert len(remaining["records"]) == 1
    assert "token kiểm tra" not in json.dumps(remaining, ensure_ascii=False)
    assert remaining["closed"] is True
    with pytest.raises(sms.FieldError, match="đóng thu thập"):
        add(remaining, "mẫu muộn")
    sms.assign(remaining)
    with pytest.raises(sms.FieldError):
        sms.pair(remaining, old)


def test_expiry_cleans_only_managed_local_files(wave):
    study = cli.load_study(wave)
    add(study, "mẫu thử")
    sms.assign(study)
    form = sms.packet(study, "a")
    form["until"] = study["until"] = date.today().isoformat()
    study["started"] = (date.today() - timedelta(days=1)).isoformat()
    with pytest.raises(sms.FieldError):
        sms.check_packet(form)
    with pytest.raises(sms.FieldError):
        sms.packet(study, "a")
    cli.persist(wave, study)
    for name in cli.DERIVED:
        cli.save(wave / name, {})
    other = wave / "keep"
    other.touch()
    assert cli.main(["status", "batch"]) == 0
    assert list(wave.iterdir()) == [other]


def test_malformed_input_no_leak_and_no_paths(wave, capsys):
    path = wave / "a.vsms.json"
    path.write_text('{"slot":"private-marker","slot":"x"}', encoding="utf8")
    assert cli.main(["label", str(path)]) == 1
    assert cli.main(["init", "../escape"]) == 1
    assert cli.main(["init", "batch"]) == 1
    output = capsys.readouterr()
    assert "private-marker" not in output.err + output.out
    assert not (wave / ".field-lock").exists()


def test_late_privacy_issue_retracts_all_packets_and_retains_other_records(wave, monkeypatch):
    study = cli.load_study(wave)
    add(study, "token loại")
    add(study, "token giữ")
    sms.assign(study)
    sms.pair(study, answers(study))
    cli.persist(wave, study)
    for slot in sms.SLOTS:
        cli.save(wave / f"{slot}.vsms.json", sms.packet(study, slot))
    feed(monkeypatch, "remove")
    assert cli.main(["resolve", "batch"]) == 0
    remaining = cli.load_study(wave)
    assert remaining["privacy_excluded"] == 1 and remaining["withdrawals"] == 0
    assert "paired" not in remaining and "assignments" not in remaining
    assert "token loại" not in json.dumps(remaining, ensure_ascii=False)
    assert set(wave.iterdir()) == {wave / cli.STATE}
    assert cli.main(["export", "batch"]) == 1


def test_no_approval_from_replayed_or_modified_packet(wave):
    study = cli.load_study(wave)
    add(study, "mẫu thử")
    sms.assign(study)
    form = sms.packet(study, "a")
    form["tasks"][0]["text"] = "mẫu khác"
    result = answers(study)
    result["a"] = sms.response(form, "R101", result["a"]["labels"], True)
    with pytest.raises(sms.FieldError, match="Phiếu"):
        sms.pair(study, result)
    form["tasks"][0]["text"] = "mã 123456"
    with pytest.raises(sms.FieldError):
        sms.check_packet(form)


def test_no_output_if_wrong_consent_version_or_no_evidence(wave):
    study = cli.load_study(wave)
    token = add(study, "token mẫu")
    sms.assign(study)
    sms.pair(study, answers(study, "scam", "scam"))
    sms.adjudicate(study, sms.fingerprint(token), "exclude", "insufficient")
    with pytest.raises(sms.FieldError, match="đủ căn cứ"):
        sms.candidates(study)
    study["notice_sha256"] = "0" * 64
    with pytest.raises(sms.FieldError, match="đồng ý"):
        sms.packet(study, "a")


def test_organizer_lock_and_invalid_packet_are_safe(wave, capsys):
    with cli.exclusive(wave):
        assert cli.main(["status", "batch"]) == 1
    assert cli.main(["status", "batch"]) == 0
    invalid = {"until": "private-marker", "slot": "a", "version": sms.VERSION, "tasks": []}
    cli.save(wave / "a.vsms.json", invalid)
    assert cli.main(["label", str(wave / "a.vsms.json")]) == 1
    output = capsys.readouterr()
    assert "private-marker" not in output.err + output.out
