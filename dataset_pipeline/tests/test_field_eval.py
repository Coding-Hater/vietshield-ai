"""Ca kỹ thuật tách biệt, không dùng làm điểm nghiên cứu."""
from copy import deepcopy

import pytest

from dataset_pipeline import field, field_eval as ev, field_sms as sms


def approved(tokens):
    study = sms.new_study("unit")
    for text, _, group in tokens:
        token = sms.register(study, text, "other", "unknown", recipient=True, approved=True)
        sms.review(study, sms.fingerprint(token), "approve", group)
    sms.assign(study)
    answers = {}
    for slot, rater in zip(sms.SLOTS, ("R001", "R002"), strict=True):
        packet = sms.packet(study, slot)
        answers[slot] = sms.response(packet, rater, {t["id"]: "uncertain" for t in packet["tasks"]}, True)
    sms.pair(study, answers)
    for key, (_, label, _) in zip(study["records"], tokens, strict=True):
        code = "issuer_denied" if label == "scam" else "issuer_confirmed"
        sms.adjudicate(study, key, label, code)
    return study


TOKENS = [("khóa kỹ thuật", "scam", "C123"), ("biến thể thử", "scam", "C123"),
          ("phần tử trái", "legitimate", ""), ("chỉ mục phải", "scam", "")]


def test_block_whole_group_even_when_old_match_is_not_representative():
    study = approved(TOKENS)
    for previous in ("khoa ky thuat", "biến thể thử"):
        rows, counts = ev.screen(study, [previous])
        assert counts == {"linked_to_prior": 2, "selected": 2}
        assert {r["text"] for r in rows} == {"phần tử trái", "chỉ mục phải"}
    with pytest.raises(sms.FieldError, match="hai lớp"):
        ev.screen(study, ["phan tu trai"])


def test_no_lock_without_participants_or_completed_export(tmp_path):
    with pytest.raises(sms.FieldError, match="export"):
        ev.execute(tmp_path, sms.new_study("unit"), "lock", None)
    assert not list(tmp_path.iterdir())


def test_incomplete_references_fail_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(ev.prior, "reference_messages", lambda: ([], {}))
    path = tmp_path / "archive.json"
    field.save(path, {})
    monkeypatch.setattr(ev, "ARCHIVES", [(path, "0" * 64)])
    with pytest.raises(sms.FieldError, match="băm"):
        ev.references()


def test_lock_bound_to_approved_data_sources_and_models(tmp_path, monkeypatch):
    folder = tmp_path / "unit"
    folder.mkdir()
    study = approved(TOKENS)
    candidates = sms.candidates(study)
    study["final_sha256"] = sms.fingerprint(candidates)
    field.persist(folder, study)
    field.save(folder / field.OUTPUT, candidates)
    monkeypatch.setattr(ev.ms, "check_selections", lambda: {})
    monkeypatch.setattr(ev.ms, "verify_lock", lambda sha, _: sha == ev.PILOT_LOCK)
    monkeypatch.setattr(ev, "references", lambda: ([], {"counts": {}}))
    monkeypatch.setattr(ev.ms, "predict_checked", lambda *_: pytest.fail("Không được suy luận"))
    ev.execute(folder, study, "lock", None)
    lock = field.read(folder / field.LOCK)
    assert lock["groups"] == 3 and lock["seeds"] == [17, 42, 73] and lock["cutoff"] == .5
    assert all(t[0] not in str(lock) for t in TOKENS)
    expected = sms.fingerprint(lock)
    with pytest.raises(FileExistsError):
        ev.execute(folder, study, "lock", None)
    with pytest.raises(sms.FieldError, match="SHA"):
        ev.execute(folder, study, "evaluate", "wrong")
    monkeypatch.setattr(ev, "references", lambda: ([], {"counts": {"changed": 1}}))
    with pytest.raises(sms.FieldError, match="khác khóa"):
        ev.execute(folder, study, "evaluate", expected)
    edited = deepcopy(candidates)
    edited["rows"].clear()
    field.save(folder / field.OUTPUT, edited, replace=True)
    with pytest.raises(sms.FieldError, match="đã đổi"):
        ev.execute(folder, study, "evaluate", expected)
    assert not (folder / field.RESULT).exists()
    field.clean(folder, field.DERIVED)
    assert not (folder / field.LOCK).exists()
