import json
import os
import subprocess
from pathlib import Path
from threading import Lock, Timer

from app.message_model import BASELINE_V2, BILINGUAL, MODEL_VERSION, LOW_BOUNDARY, HIGH_BOUNDARY, checked_text
from app.phobert_worker import VERSION as PHOBERT, VERSION_V2 as PHOBERT_V2

RELEASES = {}
for snapshot in ("releases_v1.json", "releases_v2.json", "releases_v4.json"):
    RELEASES.update(json.loads(Path(__file__).with_name(snapshot).read_text("utf8")))
ROOT = Path(__file__).resolve().parents[2] / "artifacts"


def risk_settings(version, language="vi"):
    if language == "en":
        if version != BILINGUAL:
            raise ValueError("English requires v4")
        return "v4-en-uci-val-v1", (0.39, 0.75)
    # Chọn riêng trên validation mỗi phiên bản. Xem docs/RECHECK*.json.
    return {
        MODEL_VERSION: ("baseline-v1", (LOW_BOUNDARY, HIGH_BOUNDARY)),
        PHOBERT: ("phobert-v1", (0.0089, 0.69)),
        BASELINE_V2: ("baseline-v2", (0.40, 0.64)),
        # Tiếng Việt vẫn kế thừa chính sách v2.
        BILINGUAL: ("bilingual-v4-inherited", (LOW_BOUNDARY, HIGH_BOUNDARY)),
        PHOBERT_V2: ("phobert-v2", (0.01, 0.83)),
    }[version]


class PhoBERT:
    def __init__(self, version=PHOBERT):
        if version not in (PHOBERT, PHOBERT_V2):
            raise ValueError("Unknown PhoBERT version")
        self.version = version
        self.lock = Lock()
        self.process = None
        self.python = os.getenv("VIETSHIELD_PHOBERT_PYTHON")
        self._initialized = False

    def ready(self):
        process = self.process
        return self._initialized and process is not None and process.poll() is None

    def configured(self):
        return bool(self.python and Path(self.python).is_file() and all(
            (ROOT / name).is_file() for name in RELEASES[self.version]["files"]
        ))

    def stop(self):
        self._initialized = False
        if self.process:
            self.process.kill()
            self.process.wait()
            self.process.stdin.close()
            self.process.stdout.close()
            self.process = None

    def read(self):
        timer = Timer(120, self.process.kill)
        timer.start()
        try:
            for line in self.process.stdout:
                if line.startswith(b"VS:"):
                    return line[3:].strip()
            raise RuntimeError
        finally:
            timer.cancel()

    def run(self, text=None):
        with self.lock:
            try:
                if not self.process or self.process.poll() is not None:
                    self.stop()
                    if not self.configured():
                        raise RuntimeError
                    self.process = subprocess.Popen(
                        [self.python, "-P", str(Path(__file__).with_name("phobert_worker.py")),
                         str(ROOT), self.version],
                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    )
                    if self.read() != b"ready":
                        raise RuntimeError
                    self._initialized = True
                if text is None:
                    return
                self.process.stdin.write(json.dumps(text).encode("ascii") + b"\n")
                self.process.stdin.flush()
                score = float(self.read())
                if not 0 <= score <= 1:
                    raise ValueError
                return score
            except (OSError, RuntimeError, ValueError):
                self.stop()
                raise RuntimeError("PhoBERT chưa sẵn sàng") from None

    def predict(self, text):
        score = self.run(checked_text(text, legacy=self.version == PHOBERT))
        return ("scam" if score > 0.5 else "legitimate"), score, []


def resolve_model(state, version):
    return state.models.get(version)
