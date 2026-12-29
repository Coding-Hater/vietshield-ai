"""Dựng lại bản chia đã khóa và chỉ fit train, không nạp pickle bên ngoài."""
from pathlib import Path
from tempfile import TemporaryDirectory

from . import public_sms, public_sms_v2
from .baseline import load_release, make_baseline


def fit_baseline(source: Path, reference: dict):
    with TemporaryDirectory() as directory:
        parent = Path(directory) / "vs-public-sms-v1"
        release = Path(directory) / "vs-public-sms-v2"
        public_sms.prepare(source, parent)
        public_sms_v2.prepare(source, parent, release)
        manifest, partitions = load_release(release)
        if manifest["dataset_sha256"] != reference["dataset_sha256"]:
            raise ValueError("Bản chia demo khác bản nghiên cứu.")
        model = make_baseline(reference["configuration"]["C"], reference["seed"])
        return model.fit(*partitions["train"])
