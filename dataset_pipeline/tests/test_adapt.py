"""Các tin ngắn dưới đây chỉ là fixture kiểm thử, không dùng đo mô hình."""
import pytest

from dataset_pipeline import adapt
from dataset_pipeline.adapt_data import (
    DEVELOPMENT, check_parts, digest, encode, isolate, load_parts, partition,
)
from dataset_pipeline.experiment_data import LABELS


def row(text, label, group):
    return {"text": text, "label": LABELS[label], "group_id": group}


def test_exclude_references_even_across_accents_and_near_duplicates():
    shared = "câu kiểm thử đủ dài để kiểm tra cụm ba ký tự và ngưỡng gần trùng văn bản"
    kept, counts = isolate(["Đang thử", shared], [
        ("dang thu", LABELS[0]), (shared + " a", LABELS[0]),
        ("xin chào", LABELS[0]), ("xin chao", LABELS[1]),
        ("tách nhóm", LABELS[1]), ("tach nhom", LABELS[1]),
    ])
    assert counts == {"connected_to_prior": 2, "conflicts": 2, "redundant": 1}
    assert [(r["text"], r["label"]) for r in kept] == [("tách nhóm", LABELS[1])]


def test_folds_are_disjoint_reproducible_and_complete():
    rows = [row("fixture " + str(i), i % 2, f"g{i}") for i in range(60)]
    parts = partition(rows)
    assert parts == partition(rows)
    assert set(parts) == {"train", "dev", "confirmation"}
    ids = [r["group_id"] for part in parts.values() for r in part]
    assert len(ids) == len(set(ids)) == len(rows)
    assert all({r["label"] for r in part} == set(LABELS) for part in parts.values())


def test_repeated_new_group_and_cross_partition_content_rejected():
    first = [row("thử tin", 0, "a"), row("câu khác", 1, "b")]
    with pytest.raises(ValueError, match="đại diện"):
        check_parts({"train": first + first})
    second = [row("thử tin", 0, "c"), row("nội dung", 1, "d")]
    with pytest.raises(ValueError, match="Trùng"):
        check_parts({"train": first, "dev": second})
    second[0] = row("tập khác", 0, "b")
    with pytest.raises(ValueError, match="Trùng"):
        check_parts({"train": first, "dev": second})


def test_development_needs_no_confirmation_and_checks_hashes(tmp_path):
    files = {}
    for name in DEVELOPMENT:
        data = encode([row(name + " đầu", 0, name + "a"), row(name + " cuối", 1, name + "b")])
        (tmp_path / f"{name}.json").write_bytes(data)
        files[name] = {"sha256": digest(data)}
    payload = encode({"partitions": files})
    (tmp_path / "manifest.json").write_bytes(payload)
    parts = load_parts(DEVELOPMENT, digest(payload), tmp_path)
    assert tuple(parts) == ("old_train", "old_dev", "train", "dev")
    assert not (tmp_path / "confirmation.json").exists()
    calls = []

    def predict(name):
        calls.append(name)
        return list(LABELS)

    adapt.assess(parts, predict)
    assert calls == ["old_dev", "dev"]
    with pytest.raises(ValueError, match="mã băm"):
        load_parts(DEVELOPMENT, "0" * 64, tmp_path)
    (tmp_path / "dev.json").write_bytes(b"[]")
    with pytest.raises(ValueError, match="thay đổi"):
        load_parts(DEVELOPMENT, digest(payload), tmp_path)


def score(old, new):
    return {"old_dev": {"macro_f1": old}, "dev": {"macro_f1": new},
            "mean_macro_f1": (old + new) / 2}


def test_guard_on_old_validation_precedes_ranking_then_ties_keep_v2():
    results = {"v2": score(.95, .50), "uniform": score(.92, .99), "balanced": score(.95, .50)}
    assert adapt.select(results) == "v2"
    results["balanced"] = score(.94, .60)
    assert adapt.select(results) == "balanced"


def test_linear_fingerprint_changes_with_parameters():
    rows = [row("màu xanh", 0, "a"), row("hoa tím", 1, "b"), row("cỏ xanh", 0, "c")]
    model = adapt.fit_linear(rows, "balanced")
    before = adapt.fingerprint(model)
    assert adapt.fingerprint(adapt.fit_linear(rows, "balanced")) == before
    assert len(adapt.linear(model, rows)) == len(rows)
    model.named_steps["classifier"].coef_[0, 0] += 1
    assert adapt.fingerprint(model) != before
    with pytest.raises(ValueError, match="đặc trưng"):
        adapt.linear(model, [row("qzzxx", 0, "d")])


def test_confirmation_checks_lock_before_access_and_refuses_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(adapt, "load_parts", lambda *args: pytest.fail("Không được mở dữ liệu"))
    path = tmp_path / "selection.json"
    path.write_bytes(b"{}")
    with pytest.raises(ValueError, match="mã băm"):
        adapt.confirm("0" * 64, tmp_path)
    payload = encode({"cutoff": .5, "seed": 42, "max_old_drop": .02, "linear": {
        "selected": "balanced",
        "scores": {k: score(.9, .9) for k in ("v2", "uniform", "balanced")}}})
    path.write_bytes(payload)
    with pytest.raises(ValueError, match="validation"):
        adapt.confirm(digest(payload), tmp_path)
    (tmp_path / "confirmation.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="đã xác nhận"):
        adapt.confirm(digest(payload), tmp_path)


def test_paired_resampling_holds_identical_predictions_fixed():
    rows = [row("fixture", i % 2, str(i)) for i in range(60)]
    labels = [r["label"] for r in rows]
    comparison = adapt.compare(rows, labels, labels)
    assert comparison["macro_f1_delta"] == 0
    assert comparison["delta_ci95"] == [0., 0.]


def test_linear_zero_vector_kept_in_full_metrics_but_not_in_matched_api_subset():
    train = [row("hoa tím", 1, "x"), row("cỏ xanh", 0, "y"), row("cây xanh", 0, "z")]
    oov = row("qzzxx", 1, "outside")
    ref = adapt.fit_linear(train, "uniform")
    new = adapt.fit_linear(train + [oov], "uniform")
    rows = [row("hoa tím" if i % 2 else "cỏ xanh", i % 2, str(i)) for i in range(60)] + [oov]
    comparison = adapt.compare_linear(rows, ref, new)
    assert comparison["zero_vectors"] == {"v2": 1, "selected": 0}
    assert comparison["v2"]["matrix"] == [[30, 0], [1, 30]]
    assert comparison["common_support"]["rows"] == 60
    assert comparison["common_support"]["positives"] == 30
    for key in ("selected", "v2"):
        assert comparison["common_support"][key]["matrix"] == [[30, 0], [0, 30]]


def test_wrong_linear_weights_stop_before_confirmation(tmp_path, monkeypatch):
    train = [row("hoa tím", 1, "x"), row("cỏ xanh", 0, "y")]
    model = adapt.fit_linear(train, "uniform")
    lock = {"manifest_sha256": "0" * 64, "linear": {"selected": "v2", "model_digest": "0" * 64}}
    monkeypatch.setattr(adapt, "read_selection", lambda *args: lock)
    monkeypatch.setattr(adapt, "reference_linear", lambda: model)
    monkeypatch.setattr(adapt, "load_parts", lambda *args: pytest.fail("Không được mở dữ liệu"))
    with pytest.raises(ValueError, match="tuyến tính"):
        adapt.confirm("0" * 64, tmp_path)
