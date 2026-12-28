import json
import os
import subprocess
from pathlib import Path
from threading import Lock, Timer

from app.message_model import MODEL_VERSION, LOW_BOUNDARY, HIGH_BOUNDARY, checked_text
from app.phobert_worker import VERSION as PHOBERT

RELEASES = json.loads(Path(__file__).with_name("releases_v1.json").read_text("utf8"))
ROOT = Path(__file__).resolve().parents[2] / "artifacts"


def risk_settings(version):
    # Chọn trên validation của vs-public-sms-v1. Xem docs/RECHECK.json.
    return {
        MODEL_VERSION: ("baseline-v1", (LOW_BOUNDARY, HIGH_BOUNDARY)),
        PHOBERT: ("phobert-v1", (0.0089, 0.69)),
    }[version]


class PhoBERT:
    def __init__(self):
        self.lock = Lock()
        self.process = None
        self.python = os.getenv("VIETSHIELD_PHOBERT_PYTHON")

    def configured(self):
        return bool(self.python and Path(self.python).is_file() and all(
            (ROOT / name).is_file() for name in RELEASES[PHOBERT]["files"]
        ))

    def stop(self):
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
                        [self.python, "-P", str(Path(__file__).with_name("phobert_worker.py")), str(ROOT)],
                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    )
                    if self.read() != b"ready":
                        raise RuntimeError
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
        score = self.run(checked_text(text))
        return ("scam" if score > 0.5 else "legitimate"), score, []


def resolve_model(state, version):
    if version == MODEL_VERSION:
        return state.message_model
    if version == PHOBERT:
        return state.phobert
    return None
