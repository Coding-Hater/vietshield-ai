"""Xuất metadata công khai. Chỉ dùng cho lần huấn luyện nội bộ đã kiểm tra."""
import hashlib
import json
from pathlib import Path

from .experiment_data import check_baseline, read_experiment_release

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def build_v2():
    data = "vs-public-sms-v2"
    manifest, _ = read_experiment_release(ROOT / "data/releases" / data)
    artifacts = ROOT / "artifacts"
    previous = json.loads((ROOT / "backend/app/releases_v1.json").read_text("utf8"))
    output = {}
    for old, reference in previous.items():
        kind = old.rsplit("-", 1)[1]
        key = f"{data}-{kind}"
        report = json.loads((artifacts / key / f"{kind}_metrics.json").read_text("utf8"))
        if kind == "baseline":
            check_baseline(manifest, report)
            configuration = report["configuration"]
        else:
            configuration = dict(report["training"], best_epoch=report["best_epoch"])
        if report["dataset_reference"] != data or report["dataset_sha256"] != manifest["dataset_sha256"]:
            raise ValueError("Báo cáo khác bản dữ liệu.")
        metrics = report["test"]["classification_report"]
        files = {}
        for relative, previous_hash in reference["files"].items():
            name = relative.replace(old + "/", key + "/")
            value = digest(artifacts / name)
            if name.startswith("vncorenlp/") and previous_hash != value:
                raise ValueError("Bộ tách từ đã thay đổi.")
            files[name] = value
        output[key] = {
            "name": reference["name"], "dataset": data, "dataset_sha256": manifest["dataset_sha256"],
            "seed": configuration.get("seed", report.get("seed")), "configuration": configuration,
            "accuracy": report["test"]["accuracy"], "macro_f1": metrics["macro avg"]["f1-score"],
            "test_size": int(metrics["macro avg"]["support"]), "positive": metrics["scam"],
            "files": files,
        }
    return output


if __name__ == "__main__":
    print(json.dumps(build_v2(), indent=2))
