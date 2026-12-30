"""Đối chiếu các chỉ số bằng số đếm thực, không cần SMS hoặc trọng số."""
import pytest

from dataset_pipeline import transfer as t
from dataset_pipeline.multiseed import DOCS, public_json
from dataset_pipeline.v4_test_once import LOCK


def test_source_exclusion():
    parts = {k: [k] for k in (*t.DEVELOPMENT, "confirmation", "test")}
    assert t.training(parts, ["en"], "without_original") == ["train", "en"]
    assert t.training(parts, ["en"], "without_spam") == ["old_train", "en"]
    assert t.training(parts, ["en"], "joint") == ["old_train", "train", "en"]
    with pytest.raises(ValueError):
        t.training(parts, [], "test")


@pytest.mark.parametrize("stage,variants", t.ROUNDS.items())
def test_transfer_report(stage, variants):
    result = public_json(DOCS / f"TRANSFER_R{stage}.json")
    source = public_json(DOCS / "BILINGUAL.json")
    assert result["v4_lock"] == t.digest(t.encode(public_json(LOCK)))
    assert result["seed"] == 42 and result["cutoff"] == .5
    assert result["sources"]["hashes"] == t.HASHES
    scores = result["validation"]
    assert set(scores) == set(variants)
    assert scores["v4"] == public_json(DOCS / "TRANSFER_R1.json")["validation"]["v4"]
    for key in t.JOINT:
        assert scores["v4"][key]["matrix"] == source["validation"]["word_lr"][key]["matrix"]
    assert t.choose(scores) == result["candidate"]
    for variant in scores.values():
        assert set(variant) == set(t.CROSS + t.JOINT)
        for key, row in variant.items():
            (tn, fp), (fn, tp) = row["matrix"]
            dev = dict(zip(t.CROSS, t.JOINT[:2], strict=True)).get(key, key)
            prior = scores["v4"][dev]["matrix"]
            assert [tn + fp, fn + tp] == list(map(sum, prior))
            assert row["macro_f1"] == pytest.approx(tn/(2*tn+fp+fn) + tp/(2*tp+fp+fn))
            assert row["positive_recall"] == pytest.approx(tp/(tp+fn))
            for name, n in (("positive", tp+fn), ("negative", tn+fp), ("fp", fp), ("fn", fn)):
                assert sum(bucket.get(name, 0) for bucket in row["errors"].values()) == n
