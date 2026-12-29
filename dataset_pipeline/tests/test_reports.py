"""Kiểm tra đồng bộ danh mục, các số liệu công bố và ngưỡng đang phục vụ."""
import json
from pathlib import Path

import pytest

from dataset_pipeline.recheck import ROOT
from dataset_pipeline.snapshot import build_v2
from app.registry import RELEASES, risk_settings


@pytest.mark.parametrize("version,filename", [("v1", "RECHECK.json"), ("v2", "RECHECK_V2.json")])
def test_published_policy_and_metrics(version, filename):
    audit = json.loads((ROOT / "docs" / filename).read_text("utf8"))
    assert sum(audit["paired_correctness"]) == 454
    for kind in ("baseline", "phobert"):
        name = f"vs-public-sms-{version}-{kind}"
        item = RELEASES[name]
        assert item["dataset_sha256"] == audit["dataset_sha256"]
        assert item["seed"] == audit["seed"]
        report = audit[name]
        assert item["accuracy"] == pytest.approx(report["test"]["accuracy"])
        assert item["macro_f1"] == pytest.approx(report["test"]["macro_f1"])
        assert sum(map(sum, report["confusion_matrix"])) == item["test_size"]
        validation = report["validation"]
        assert risk_settings(name) == (f"{kind}-{version}", (validation["low"], validation["high"]))
        counts = [validation[region] for region in ("below", "middle", "above")]
        assert list(map(sum, zip(*counts))) == [452, 132]
        n, positive = validation["middle_predicted_legitimate"]
        assert 0 <= positive <= n <= validation["middle"][0]
        assert positive <= validation["middle"][1]


def test_v2_snapshot_matches_local_training_outputs():
    if not (ROOT / "artifacts/vs-public-sms-v2-phobert/phobert_metrics.json").exists():
        pytest.skip("Cần báo cáo và các trọng số v2 đã huấn luyện cục bộ")
    snapshot = Path(ROOT, "backend/app/releases_v2.json")
    assert build_v2() == json.loads(snapshot.read_text("utf8"))
