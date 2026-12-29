"""Đo đường xử lý SMS trong FastAPI trên validation v2, không gửi dữ liệu ra mạng."""
import json
import math
import os
import platform
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

from fastapi.testclient import TestClient

from app.main import app
from app.message_model import BASELINE_V2
from app.registry import RELEASES

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dataset_pipeline.experiment_data import read_experiment_release


def measure(client, texts, clients):
    def issue(text):
        start = perf_counter()
        response = client.post("/api/v1/messages/analyze", json={"text": text})
        elapsed = perf_counter() - start
        if response.is_success:
            body = response.json()
            if body["model_version"] != BASELINE_V2 or body["history"] != "off":
                raise RuntimeError("Sai phiên bản hoặc có lưu lịch sử.")
        return response.status_code, elapsed * 1000

    with ThreadPoolExecutor(max_workers=clients) as pool:
        start = perf_counter()
        observations = list(pool.map(issue, texts))
        duration = perf_counter() - start
    times = sorted(t for status, t in observations if status == 200)
    if not times:
        raise RuntimeError("Không có lần phân tích thành công.")
    return {
        "clients": clients,
        "status": dict(Counter(code for code, _ in observations)),
        "success_per_second": round(len(times) / duration, 2),
        "p50_ms": round(times[math.ceil(.50 * len(times)) - 1], 2),
        "p95_ms": round(times[math.ceil(.95 * len(times)) - 1], 2),
    }


def run():
    manifest, partitions = read_experiment_release(ROOT / "data/releases/vs-public-sms-v2")
    if manifest["dataset_sha256"] != RELEASES[BASELINE_V2]["dataset_sha256"]:
        raise ValueError("Sai dữ liệu tham chiếu.")
    texts = [row["text"] for row in partitions["validation"]]
    with TestClient(app) as client:
        state = client.get("/api/v1/ready/sms").json()
        if state["model_version"] != BASELINE_V2 or state["source"] != "artifact":
            raise RuntimeError("Cần baseline v2 đã xác minh.")
        measure(client, texts[:5], 1)
        return {
            "environment": "FastAPI TestClient, in-process, history off",
            "os": platform.system(), "python": platform.python_version(),
            "model": BASELINE_V2, "dataset_sha256": manifest["dataset_sha256"],
            "split": "validation", "size": len(texts),
            "runs": [measure(client, texts, n) for n in (1, 8)]
        }


if __name__ == "__main__":
    os.environ.pop("POSTGRES_PASSWORD", None)
    os.environ.pop("VIETSHIELD_DEMO_SOURCE", None)
    print(json.dumps(run(), indent=2))
